
document.addEventListener('DOMContentLoaded', function () {
  const IMPORT_URL = document.getElementById('modalImportExcel').dataset.importUrl;
  const form = document.getElementById('formImportExcel');
  const btn = document.getElementById('buttonImportExcel');
  if (!btn) return;
  const spinner = document.getElementById('importExcelSpinner');
  const result = document.getElementById('importExcelResult');

  const esc = s => String(s).replace(/[&<>"']/g, c => (
    {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]
  ));

  function showError(message) {
    result.innerHTML = '<div class="alert alert-danger mb-0">' + esc(message) + '</div>';
  }

  function showReport(r) {
    let html = '<div class="alert ' + (r.simulation ? 'alert-info' : 'alert-success') + ' mb-2">'
      + '<strong>' + (r.simulation ? "Simulation : rien n'a été modifié." : 'Import terminé.') + '</strong>'
      + '<ul class="mb-0 pl-3">'
      + '<li>Lignes lues : ' + r.nb_lignes + '</li>'
      + '<li>Tickets distincts : ' + r.nb_tickets_fichier + '</li>'
      + '<li>Tickets ' + (r.simulation ? 'qui seraient modifiés' : 'modifiés') + ' : ' + r.nb_tickets_modifies + '</li>'
      + '<li>Tickets introuvables en base : ' + r.nb_introuvables + '</li>'
      + '<li>Tickets avec valeurs différentes dans le fichier : ' + r.nb_conflits + '</li>'
      + '</ul></div>';

    if (r.codes_inconnus.length) {
      html += '<div class="alert alert-warning mb-2"><strong>Codes absents de t_office :</strong> '
        + esc(r.codes_inconnus.join(', ')) + '</div>';
    }
    if (r.agents_inconnus.length) {
      html += '<div class="alert alert-warning mb-2"><strong>Agents sans gds_id dans t_user :</strong> '
        + esc(r.agents_inconnus.join(', ')) + '</div>';
    }
    if (r.introuvables.length) {
      html += '<p class="text-sm mb-1"><strong>PNR introuvables'
        + (r.nb_introuvables > 50 ? ' (50 premiers)' : '') + ' :</strong> '
        + esc(r.introuvables.join(', ')) + '</p>';
    }
    if (r.conflits.length) {
      html += '<p class="text-sm mb-1"><strong>PNR en conflit'
        + (r.nb_conflits > 50 ? ' (50 premiers)' : '') + ' (première ligne utilisée) :</strong> '
        + esc(r.conflits.join(', ')) + '</p>';
    }
    if (!r.simulation) {
      html += '<button type="button" class="btn btn-sm btn-outline-primary mt-2" onclick="location.reload()">'
        + '<i class="fa fa-refresh"></i> Actualiser le tableau</button>';
    }
    result.innerHTML = html;
  }

  btn.addEventListener('click', function () {
    const file = document.getElementById('importExcelFile').files[0];
    if (!file) {
      showError('Veuillez choisir un fichier Excel.');
      return;
    }
    if (!/\.(xlsx|xlsm)$/i.test(file.name)) {
      showError('Le fichier doit être au format .xlsx.');
      return;
    }

    const simulation = document.getElementById('importExcelSimulation').checked;
    if (!simulation && !confirm("Cette action va modifier les tickets en base. Continuer ?")) {
      return;
    }

    btn.disabled = true;
    spinner.classList.remove('d-none');
    result.innerHTML = '';

    fetch(IMPORT_URL, {
      method: 'POST',
      body: new FormData(form),
      credentials: 'same-origin',
    })
      .then(r => r.json().then(data => ({ok: r.ok, data})))
      .then(({ok, data}) => ok ? showReport(data) : showError(data.erreur || 'Erreur inconnue.'))
      .catch(() => showError("Erreur réseau, l'import n'a pas pu être effectué."))
      .finally(() => {
        btn.disabled = false;
        spinner.classList.add('d-none');
      });
  });
});
