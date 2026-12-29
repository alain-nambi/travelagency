"""
Import Excel -> mise à jour de t_ticket à partir du numéro de ticket.

  Colonne Excel "Nbillet"   -> numéro de ticket (t_ticket.number)
  Colonne Excel "Compagnie" -> filtre : seules les lignes "ALTEA" sont traitées
  Colonne Excel "Office"    -> recherche dans t_office (par code OU par nom)
                               -> issuing_agency_id   = t_office.id
                               -> issuing_agency_name = t_office.name
  Colonne Excel "Agent"     -> recherche dans t_user (colonne gds_id)
                               -> emitter_id          = t_user.id

Seuls les tickets non facturés (is_invoiced = False) sont modifiés.

Dépendance : openpyxl  (pip install openpyxl)
"""
import logging
import unicodedata

from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from openpyxl import load_workbook

from AmadeusDecoder.models.invoice.Ticket import Ticket
from AmadeusDecoder.models.user.Users import Office, User

logger = logging.getLogger(__name__)

# Colonnes du fichier Excel (casse, accents, espaces et ponctuation sont ignorés)
COL_TICKET = "Nbillet"
COL_AGENT = "Agent"
COL_OFFICE = "Office"
COL_COMPAGNIE = "Compagnie"

# Seule compagnie traitée
COMPAGNIE_AUTORISEE = "ALTEA"

# Modèle Ticket
TICKET_FIELD = "number"
INVOICED_FIELD = "is_invoiced"

# Modèle Office (t_office)
OFFICE_CODE_FIELD = "code"
OFFICE_NAME_FIELD = "name"

# Modèle User (t_user)
USER_GDS_FIELD = "gds_id"


class ImportErreur(Exception):
    pass


# ---------------------------------------------------------------- Autorisation

def peut_importer_excel(user):
    """Autorisé si l'utilisateur est administrateur, ou si son ID figure dans la liste."""
    if not (user and user.is_authenticated):
        return False
    return bool(
        getattr(user, "is_admin", False)
        or user.id in getattr(settings, "IMPORT_EXCEL_USER_IDS", [])
    )


# ------------------------------------------------------------------- Utilitaires

def _norm(texte):
    """Minuscules, sans accents, sans espaces ni ponctuation : 'N° billet' -> 'nbillet'."""
    t = unicodedata.normalize("NFKD", str(texte or ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return "".join(c for c in t.lower() if c.isalnum())


def _cle(texte):
    """Clé de comparaison (mêmes règles que _norm)."""
    return _norm(texte)


def _texte(valeur):
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur).strip()


def _chercher_index(entetes, nom):
    """Index de la colonne `nom` dans une ligne d'en-têtes, ou None."""
    cible = _norm(nom)
    normes = [_norm(e) for e in entetes]
    for i, e in enumerate(normes):          # d'abord une correspondance exacte
        if e == cible:
            return i
    for i, e in enumerate(normes):          # sinon un nom qui commence par la cible
        if e and e.startswith(cible):
            return i
    return None


# ------------------------------------------------------------ Lecture du fichier

def _ouvrir_donnees(wb):
    """
    Cherche, dans toutes les feuilles, la ligne d'en-têtes qui contient les 4 colonnes
    (dans les 30 premières lignes).
    Renvoie (lignes_suivantes, idx_ticket, idx_agent, idx_office, idx_compagnie).
    """
    colonnes = (COL_TICKET, COL_AGENT, COL_OFFICE, COL_COMPAGNIE)
    apercu = None
    for ws in wb.worksheets:
        lignes = ws.iter_rows(values_only=True)
        for n, entetes in enumerate(lignes):
            if n >= 30:
                break
            if apercu is None and any(entetes):
                apercu = [_texte(e) for e in entetes if _texte(e)]
            idx = [_chercher_index(entetes, c) for c in colonnes]
            if None not in idx:
                return (lignes, *idx)

    raise ImportErreur(
        f"Colonnes introuvables : {', '.join(colonnes)}. "
        f"Première ligne lue : {', '.join((apercu or [])[:15]) or '(vide)'}"
    )


def lire_fichier(fichier):
    """
    Renvoie ({numero_ticket: {"code": ..., "agent": ...}}, nb_lignes, {tickets en conflit},
    nb_lignes_ignorees). Seules les lignes de la compagnie autorisée sont conservées.
    """
    try:
        wb = load_workbook(fichier, read_only=True, data_only=True)
    except Exception as exc:
        raise ImportErreur(f"Impossible de lire le fichier Excel : {exc}")

    lignes, idx_ticket, idx_agent, idx_office, idx_compagnie = _ouvrir_donnees(wb)

    def cellule(ligne, i):
        return _texte(ligne[i]) if i < len(ligne) else ""

    par_ticket, conflits, nb_lignes, nb_ignorees = {}, set(), 0, 0
    for ligne in lignes:
        numero = cellule(ligne, idx_ticket)
        if not numero:
            continue
        nb_lignes += 1
        if _cle(cellule(ligne, idx_compagnie)) != _cle(COMPAGNIE_AUTORISEE):
            nb_ignorees += 1
            continue
        valeurs = {"code": cellule(ligne, idx_office), "agent": cellule(ligne, idx_agent)}
        if numero not in par_ticket:
            par_ticket[numero] = valeurs
        elif par_ticket[numero] != valeurs:
            conflits.add(numero)  # on garde la première occurrence
    wb.close()
    return par_ticket, nb_lignes, conflits, nb_ignorees


# ------------------------------------------------------------- Mise à jour en base

def charger_references():
    """Offices (par code OU par nom) et utilisateurs (par gds_id)."""
    offices = {}
    for pk, code, nom in Office.objects.values_list("pk", OFFICE_CODE_FIELD, OFFICE_NAME_FIELD):
        if nom and _cle(nom) not in offices:
            offices[_cle(nom)] = (pk, nom)
        if code:
            offices[_cle(code)] = (pk, nom)   # le code est prioritaire en cas de doublon
    users = {
        _cle(gds): pk
        for pk, gds in User.objects.values_list("pk", USER_GDS_FIELD)
        if gds
    }
    return offices, users


def appliquer(par_ticket, simulation=True):
    """
    Met à jour t_ticket, uniquement pour les tickets non facturés (is_invoiced = False).
    En simulation, rien n'est écrit : on compte seulement.
    """
    offices, users = charger_references()
    nb_modifies = 0
    tickets_introuvables = []
    tickets_factures = []
    codes_inconnus, agents_inconnus = set(), set()

    with transaction.atomic():
        for numero, ligne in par_ticket.items():
            valeurs = {}

            if ligne["code"]:
                office = offices.get(_cle(ligne["code"]))
                if office:
                    valeurs["issuing_agency_id"], valeurs["issuing_agency_name"] = office
                else:
                    codes_inconnus.add(ligne["code"])

            if ligne["agent"]:
                user_id = users.get(_cle(ligne["agent"]))
                if user_id is not None:
                    valeurs["emitter_id"] = user_id
                else:
                    agents_inconnus.add(ligne["agent"])

            if not valeurs:
                continue

            tous = Ticket.objects.filter(**{TICKET_FIELD: numero})
            if not tous.exists():
                tickets_introuvables.append(numero)
                continue

            # Seuls les tickets non facturés sont modifiables
            a_modifier = tous.filter(**{INVOICED_FIELD: False})
            n = a_modifier.count()
            if n == 0:
                tickets_factures.append(numero)
                continue

            if not simulation:
                a_modifier.update(**valeurs)
            nb_modifies += n

    return (
        nb_modifies,
        tickets_introuvables,
        tickets_factures,
        sorted(codes_inconnus),
        sorted(agents_inconnus),
    )


# ------------------------------------------------------------------- Formulaire / vue

class ImportTicketsForm(forms.Form):
    fichier = forms.FileField(label="Fichier Excel (.xlsx)")
    simulation = forms.BooleanField(
        label="Simulation (ne modifie rien, affiche seulement le résultat)",
        required=False,
        initial=True,
    )

    def clean_fichier(self):
        f = self.cleaned_data["fichier"]
        if not f.name.lower().endswith((".xlsx", ".xlsm")):
            raise forms.ValidationError("Le fichier doit être au format .xlsx.")
        return f


@require_POST
@login_required
def import_tickets_ajax(request):
    if not peut_importer_excel(request.user):
        return JsonResponse(
            {"erreur": "Vous n'êtes pas autorisé à effectuer cet import."}, status=403
        )

    form = ImportTicketsForm(request.POST, request.FILES)
    if not form.is_valid():
        erreurs = " ".join(e for errs in form.errors.values() for e in errs)
        return JsonResponse({"erreur": erreurs}, status=400)

    simulation = form.cleaned_data["simulation"]
    try:
        par_ticket, nb_lignes, conflits, nb_ignorees = lire_fichier(
            form.cleaned_data["fichier"]
        )
        nb_modifies, introuvables, factures, codes_inconnus, agents_inconnus = appliquer(
            par_ticket, simulation=simulation
        )
    except ImportErreur as exc:
        return JsonResponse({"erreur": str(exc)}, status=400)
    except Exception:
        logger.exception("Erreur pendant l'import des tickets")
        return JsonResponse(
            {"erreur": "Une erreur est survenue, aucune donnée n'a été modifiée."}, status=500
        )

    if not simulation:
        logger.info("Import tickets par %s : %s ticket(s) modifié(s)", request.user, nb_modifies)

    return JsonResponse({
        "simulation": simulation,
        "nb_lignes": nb_lignes,
        "nb_ignorees": nb_ignorees,
        "nb_tickets_fichier": len(par_ticket),
        "nb_tickets_modifies": nb_modifies,
        "nb_introuvables": len(introuvables),
        "introuvables": introuvables[:50],
        "nb_factures": len(factures),
        "factures": factures[:50],
        "codes_inconnus": codes_inconnus,
        "agents_inconnus": agents_inconnus,
        "nb_conflits": len(conflits),
        "conflits": sorted(conflits)[:50],
    })