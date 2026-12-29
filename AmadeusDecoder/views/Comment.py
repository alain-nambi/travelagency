import ast
from datetime import datetime, timezone
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.utils import timezone as tz
from django.urls import reverse

from django.contrib.auth.decorators import login_required
from AmadeusDecoder.models.invoice.InvoicePassenger import PassengerInvoice
from AmadeusDecoder.models.invoice.TicketPassengerSegment import TicketPassengerSegment
from AmadeusDecoder.models.pnr.Passenger import Passenger

from AmadeusDecoder.models.pnr.Pnr import Pnr
from AmadeusDecoder.models.pnrelements.PnrAirSegments import PnrAirSegments 
from AmadeusDecoder.models.utilities.Comments import Anomalie, Comment, Response, NotFetched
from AmadeusDecoder.models.user.Users import User, UserCopying, Office
from AmadeusDecoder.utilities.SendMail import Sending
from AmadeusDecoder.models.invoice.Ticket import Ticket

from datetime import date, timedelta

from django.db.models import Q
from django.core.serializers import serialize
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from dateutil.relativedelta import relativedelta

import json

@login_required(login_url='index')
def comment(request):
    if request.method == 'POST':
        comment_value = request.POST.get('comment')
        pnr_id = request.POST.get('pnr_id')
        pnr_element = Pnr.objects.get(pk=int(pnr_id))
        user_element = User.objects.get(pk=int(request.user.id))
        comment = Comment(pnr_id=pnr_element, user_id=user_element, comment=comment_value)
        comment.save()

        today = date.today()

        subject = "Anomalies sur la récupération des PNR reportées le " + str(today)

        message = """
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>Anomalies des PNR</title>
                    </head>
                    <body>
                        <p style="padding-bottom: 1%; padding-top: 1%; border-top-left-radius: 5px; border-top-right-radius: 5px;">
                            Bonjour,
                        </p>
                        <p>
                            Anomalie : {} </br>
                            PNR concerné : {} </br>
                            Reporté par {} </br>
                        </p>
                        <p> Cordialement, </p>
                    </body>
                    </html>
                """.format(comment_value, pnr_element.number, user_element.username)

    Sending.send_email(
        "anomalie.issoufali.pnr@gmail.com",
        [
            "dev@alita.re",
        ],
         subject,
         message
    )

    return JsonResponse({'comment': 'Data successfully sent to database'})

@login_required(login_url='index')
def comment_list(request):
    maximum_timezone = "2020-01-01 01:00:00.000000+03:00"
    
    context = {}
    # comments = Comment.objects.filter(Q(creation_date__gt=maximum_timezone)).order_by('-creation_date')
    # récupérer les paramètres de tri
    sort = request.GET.get('sort', 'creation_date')
    direction = request.GET.get('direction', 'desc')

    # définir le champ de tri autorisé
    allowed_sorts = {
        'pnr': 'pnr_id__number',
        'comment': 'comment',
        'date': 'creation_date',
        'user': 'user_id__username',
        'state': 'state'
    }

    sort_field = allowed_sorts.get(sort, 'creation_date')

    if direction == 'desc':
        sort_field = '-' + sort_field

    comments = Comment.objects.filter(
        Q(creation_date__gt=maximum_timezone)
    ).order_by(sort_field)


    context['comments'] = comments
    comments_count = comments.count()
    
    object_list = context['comments']
    row_num = request.GET.get('paginate_by', 50) or 50
    page_num = request.GET.get('page', 1)
    paginator = Paginator(object_list, row_num)
    try:
        page_obj = paginator.page(page_num)
    except PageNotAnInteger: 
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    context = {'page_obj': page_obj, 'row_num': row_num, 'pnr_count' : comments_count}

    pnr_not_invoiced = get_ticket_created_today_not_invoiced(request)
    context['pnr_not_invoiced'] = pnr_not_invoiced
    context['notif_number'] = len(pnr_not_invoiced)

    return render(request, 'comment-list.html', context)


@login_required(login_url='index')
def comment_detail(request, comment_id):
    context = {}
    comments = Comment.objects.get(pk=comment_id)
    context['comments'] = comments

    if request.method == 'POST':
        if 'comment-response' in request.POST:
            comment_response = request.POST.get('comment-response')
            user_id = User.objects.get(pk=int(request.user.id))
            pnr_id = Pnr.objects.get(pk=int(comments.pnr_id.id))
            response = Response(pnr_id=pnr_id, user_id=user_id, response=comment_response)
            response.save()

            subject = "Réponse sur l'anomalie du PNR: " + pnr_id.number

            message = """
                        <!DOCTYPE html>
                        <html>
                        <head>
                            <title>Anomalies des PNR</title>
                        </head>
                        <body>
                            <p style="padding-bottom: 1%; padding-top: 1%; border-top-left-radius: 5px; border-top-right-radius: 5px;">
                                Bonjour,
                            </p>
                            <p>
                                Anomalie : {} </br>
                                PNR concerné : {} </br>
                                Reporté par {} </br>
                                Réponse : {} 
                            </p>
                            <p> Cordialement, </p>
                        </body>
                        </html>
                    """.format(comments.comment, comments.pnr_id.number, comments.user_id.username, comment_response)

            Sending.send_email(
                "anomalie.issoufali.pnr@gmail.com",
                [   
                    comments.user_id.email,
                    "dev@alita.re",
                ],
                subject,
                message
            )
            return redirect('comment-list')
    context['responses'] = Response.objects.filter(pnr_id=int(comments.pnr_id.id))

    return render(request, 'comment-detail.html', context)


@login_required(login_url='index')
def update_comment_state(request):
    context = {}
    if request.method == 'POST':
        if 'comment_id' in request.POST:
            comment_id = request.POST.get('comment_id')
            comment = Comment.objects.filter(pk=int(comment_id))
            comment.update(state=True)

    context['comment'] = list(comment.values())
    return JsonResponse(context)

@login_required(login_url='index')
def get_pnr_not_fetched(request):
    if request.method == 'POST':
        if 'pnrNumber' in request.POST:
            pnr_number = request.POST.get('pnrNumber')
            context = request.POST.get('context')
            
            user_follower = request.user.id
            if pnr_number != '' and pnr_number != None and not NotFetched.objects.filter(pnr_number=pnr_number).exists():
                follower = User.objects.get(pk=int(user_follower))
                pnr_not_fetched = NotFetched(pnr_number=pnr_number, follower=follower, context=context)
                pnr_not_fetched.save()

                pnr = NotFetched.objects.get(pnr_number=pnr_number)
                subject = "{date}".format(date=pnr.date_creation.strftime('%d-%m-%Y'))

                message = """
                            <!DOCTYPE html>
                            <html>
                            <head>
                                <title>PNR non remonté dans Gestion PNR</title>
                            </head>
                            <body>
                                <p style="padding-bottom: 1%; padding-top: 1%; border-top-left-radius: 5px; border-top-right-radius: 5px;">
                                    Bonjour,
                                </p>
                                <p>
                                    Ce PNR n'est pas remonté dans Gestion PNR </br>
                                    PNR concerné : {} </br>
                                    Contexte : {} </br>
                                    Reporté par {} </br> 
                                </p>
                                <p> Cordialement, </p>
                            </body>
                            </html>
                        """.format(pnr.pnr_number,pnr.context, pnr.follower.username)

            Sending.send_email_pnr_not_fetched(
                "anomalie.issoufali.pnr@gmail.com",
                [
                    "maphie@alita.re",
                ],
                subject,
                message
            )
    return JsonResponse({})

# ----------------- anomalie: réponse automatique -----------------

@login_required(login_url='index')
def get_unshowed_tickets(request):
    context = {}
    if request.method == 'POST':
        pnr_id = request.POST.get('pnr_id')
        emitters = User.objects.filter(is_active=True).exclude(role_id= 1).order_by('username')
        emitter_list = [
            {'id':user.id, 'username': user.username} for user in emitters
        ]
        tickets_query = Ticket.objects.filter(pnr_id= pnr_id).exclude( (Q(ticket_status=1) & ~Q(state=2)) | Q(ticket_type='TST') | Q(is_invoiced=True))
        tickets= []
        for ticket in tickets_query:
            emitter_id = ticket.emitter.id if ticket.emitter else None
            emitter_name = ticket.emitter.username if ticket.emitter else None
            ticket_data = {
                'ticket_id': ticket.id,
                'pnr_id': ticket.pnr_id,
                'number': ticket.number,
                'transport_cost': ticket.transport_cost,
                'taxe': ticket.tax,
                'total': ticket.total,

                # Émetteur
                'emitter_id': emitter_id,
                'emitter_name': emitter_name,

                # Agence
                'issuing_agency_id': ticket.issuing_agency_id,
                'issuing_agency_name': (
                    ticket.issuing_agency.name
                    if ticket.issuing_agency else None
                )
            }
            tickets.append(ticket_data)
        context['tickets'] = tickets
        context['emitters'] = emitter_list
        context['status'] = 200
    return JsonResponse(context)


@login_required(login_url='index')
def verif_ticket(request):
    if request.method == 'POST':
        ticket_number = request.POST.get('ticket_number')
        pnr_id = request.POST.get('pnr_id')
        ticket = Ticket.objects.filter(number=ticket_number).first()
        
        response = {'verif': 'False'}
        
        if ticket is not None:
            if int(ticket.pnr_id) == int(pnr_id):
                if ticket.is_no_adc:
                    response['verif'] = 'is_no_adc'
                elif ticket.state !=2 and ticket.ticket_status == 1:
                    response['verif'] = 'True'
                elif ticket.state !=2 and ticket.ticket_status != 1:
                    response['verif'] = 'Exist'
                elif ticket.state ==2 and ticket.ticket_status == 1:
                    response['verif'] = 'Tarification'
            else:
                response['verif'] = {
                    'exist': True,
                    'pnr': ticket.pnr.number,
                }
        else:
            response['verif'] = 'False'

        return JsonResponse(response)
    else:
        return JsonResponse({'error': 'Invalid request'})

# get by pnr
@login_required(login_url='index')
def getPassengersAndSegmets(request):
    context = {}

    if request.method == 'POST':
        pnr_id = request.POST.get('pnr_id')
        pnr = Pnr.objects.get(pk=pnr_id)
        
        passengers = pnr.passengers.filter(passenger__passenger_status=1).order_by('id')
        passengers_data = []
        
        for passenger in passengers:
            passenger_data = {
                'passenger_id': passenger.passenger.id,
                'passenger_name': passenger.passenger.name,
                'passenger_surname': passenger.passenger.surname,
            }
            passengers_data.append(passenger_data)
            
        pnr = Pnr.objects.get(pk=pnr_id)
        air_segments = pnr.segments.filter(segment_type='Flight', air_segment_status=1).all().order_by('segmentorder')
        segments_data = []

        for air_segment in air_segments:
            segment_data = {
                'segment_id' : air_segment.id,
                'segment' : air_segment.segmentorder,
                'vol' : air_segment.servicecarrier.iata,
                'vol_number' : air_segment.flightno
            }
            segments_data.append(segment_data)
            
        emitters = User.objects.filter(is_active=True).exclude(role_id= 1)
        emitter_list = [
            {'id':user.id, 'username': user.username} for user in emitters
        ]

        agencies = Office.objects.filter(company_id=1).order_by('name')

        agency_list = [
            {
                'id': agency.id,
                'name': agency.name,
                'code': agency.code
            }
            for agency in agencies
        ]

        context['passengers'] = passengers_data
        context['segments'] = segments_data
        context['emitters'] = emitter_list
        context['agencies'] = agency_list

    return JsonResponse({'context': context})

@login_required(login_url='index')
def getPassengerAndSegmentById(request):
    if request.method == 'POST':
        passenger_id = request.POST.get('passenger_id')
        segment_id = request.POST.get('segment_id')
        
        try:
            passenger = Passenger.objects.get(pk=passenger_id)
            passenger_dict = {
                'id': passenger.id,
                'name': passenger.name,
                'surname': passenger.surname,
            }
            print(segment_id)
            segment = PnrAirSegments.objects.get(id=segment_id)
            segment_dict = {
                'segmentorder': segment.segmentorder,
                'vol': segment.servicecarrier.iata,
                'vol_number': segment.flightno,
            }
            
            return JsonResponse({'passenger': passenger_dict, 'segment': segment_dict})
        except Passenger.DoesNotExist:
            return JsonResponse({'error': 'Passenger not found'}, status=404)

# enregistrement de l'anomalie billet non remonté
@login_required(login_url='index')
def save_ticket_anomalie(request):
    if request.method == 'POST':
        if "listNewTicketAnomalyInfo" in request.POST:
            new_tickets = json.loads(request.POST.get("listNewTicketAnomalyInfo"))

            ticket_number = new_tickets[0]['ticket_number']
            
            # check number ticket length
            if len(ticket_number) > 17:
                return JsonResponse({'error':'ticket number > 17 '})
        
            # get all data
            isticket = new_tickets[0]['isticket']
            montant_hors_taxe = new_tickets[0]['montant_hors_taxe']
            taxe = new_tickets[0]['taxe']
            pnr_id = new_tickets[0]['pnr_id']
            passenger_id = new_tickets[0]['passenger_id']
            segments = []
            ticket_type = new_tickets[0]['ticket_type']
            issuing_date = new_tickets[0]['issuing_date']
            emitter_id = new_tickets[0]['emitter_id']
            print("ÉMETTEUR REÇU PAR DJANGO :", emitter_id, flush=True)
            issuing_agency_id = new_tickets[0].get('issuing_agency_id')
        
            for segment in new_tickets[0]['segment']:
                segments.append(segment.get('value'))

            pnr = Pnr.objects.filter(id=pnr_id).first()
                
            user_id = new_tickets[0]['user_id']

            if isticket == '0':
                info = {"ticket_number": ticket_number, "montant": montant_hors_taxe, "taxe": taxe, "passenger_id":passenger_id, "segment": segments, "ticket_status":1, 'ticket_type':ticket_type, "issuing_date":issuing_date, "emitter_id":emitter_id,'fee': str(new_tickets[0]['fee']).capitalize(),'isticket':0, "issuing_agency_id": issuing_agency_id} # ticket_status : 0 ticket existant , 1 ticket non existant
            else:
                info = {"ticket_number": ticket_number, "montant": montant_hors_taxe, "taxe": taxe, "passenger_id":passenger_id, "segment": segments, "ticket_status":1, 'ticket_type':ticket_type, "issuing_date":issuing_date, "emitter_id":emitter_id,'fee': str(new_tickets[0]['fee']).capitalize(), 'isticket':1, "issuing_agency_id": issuing_agency_id} # ticket_status : 0 ticket existant , 1 ticket non existant
        else:
            ticket_number = request.POST.get('ticket_number')
            montant_hors_taxe = request.POST.get('montant_hors_taxe')
            taxe = request.POST.get('taxe')
            pnr_id = request.POST.get('pnr_id')
            user_id = request.POST.get('user_id')
            emitter_id = request.POST.get('emitter_id')
            
            pnr = Pnr.objects.filter(id=pnr_id).first()
            
            info = {"ticket_number": ticket_number, "montant": montant_hors_taxe, "taxe": taxe, "ticket_status":0,'isticket':0, "emitter_id":emitter_id} # ticket_status : 0 ticket existant , 1 ticket non existant
            
        if montant_hors_taxe == "" or taxe == "":
            return JsonResponse(
                {
                    'error': f'Veuillez remplir toutes les champs nécessaires pour le billet [{ticket_number}]',
                    'status': 'error'
                }
            )
        
        user = User.objects.filter(id= user_id).first()

        anomalie = Anomalie(pnr=pnr, categorie='Billet non remonté', infos=info, issuing_user = user, creation_date=datetime.now())
        anomalie.save()   
        anomalie_id = anomalie.id
        response_data = {'status':'ok','anomalie_id':anomalie_id}

        # if user.role.id in [1, 2]:
        #     response_data['accept'] = True
        # else:
        #     response_data['accept'] = False
        
        # Accepter les demandes pour les billets archivés pour toutes les utilisateurs
        response_data['accept'] = True
        
        return JsonResponse(response_data,safe=False)


@login_required(login_url='index')
def get_all_anomalies(request):
    anomalies = Anomalie.objects.exclude(status=3)
    context = {}
    context['anomalies'] = anomalies
    object_list = context['anomalies']
    row_num = request.GET.get('paginate_by', 20) or 20
    page_num = request.GET.get('page', 1)
    paginator = Paginator(object_list, row_num)
    try:
        page_obj = paginator.page(page_num)
    except PageNotAnInteger: 
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
        
    context = {'page_obj': page_obj, 'row_num': row_num}

    pnr_not_invoiced = get_ticket_created_today_not_invoiced(request)
    context['pnr_not_invoiced'] = pnr_not_invoiced
    context['notif_number'] = len(pnr_not_invoiced)
    
    return render(request,'anomalies-list.html',context)

@login_required(login_url='index')
def anomaly_details(request, pnr_id):
    context={}
    anomalie = Anomalie.objects.filter(pnr_id=pnr_id).exclude(status=3)
    context['anomalies'] = anomalie
    context['pnr_id'] = pnr_id
    return render(request, 'anomalie-details.html', context)

# updating or saving ticket from anomalie 'Billet non remonté'
@login_required(login_url='index')
def update_ticket(request):
    if request.method == 'POST':
        anomalie_id = request.POST.get('anomalie_id')

        anomalie = Anomalie.objects.get(pk=anomalie_id)
        issuing_user = anomalie.issuing_user
        ticket = Ticket.objects.filter(number=anomalie.infos.get('ticket_number')).first()
        pnr = Pnr.objects.get(pk=anomalie.pnr_id)
        emitter_id = anomalie.infos.get('emitter_id')
        emitter = User.objects.get(pk=emitter_id)
        print("ÉMETTEUR UTILISÉ POUR LE BILLET :", emitter_id, emitter.username, flush=True)
        issuing_agency_id = anomalie.infos.get('issuing_agency_id')
        
        if ticket is not None:
            # update the existing ticket
            ticket.transport_cost = anomalie.infos.get('montant')
            ticket.tax = anomalie.infos.get('taxe')
            ticket.total = float(anomalie.infos.get('montant')) + float(anomalie.infos.get('taxe'))
            # set is_no_adc if total = 0
            if ticket.total == 0:
                ticket.is_no_adc = True
            ticket.ticket_status = 1
            ticket.state = 0
            ticket.emitter = emitter
            ticket.issuing_date = anomalie.infos.get('issuing_date')
            if issuing_agency_id:
                ticket.issuing_agency_id = issuing_agency_id


            ticket.save()
           
        else:
            # Create a new ticket
            print('****************************** CREATE TICKET ****************************')
            ticket = Ticket()
            ticket.transport_cost=anomalie.infos.get('montant')
            ticket.number=anomalie.infos.get('ticket_number')
            ticket.tax=anomalie.infos.get('taxe')
            ticket.total = float(anomalie.infos.get('montant')) + float(anomalie.infos.get('taxe'))
            # set is_no_adc if total = 0
            if ticket.total == 0:
                ticket.is_no_adc = True
            ticket.ticket_status=1
            ticket.pnr_id=anomalie.pnr_id
            ticket.passenger_id=anomalie.infos.get('passenger_id')
            ticket.ticket_type=anomalie.infos.get('ticket_type')
            ticket.is_subjected_to_fees=anomalie.infos.get('fee')

            ticket.emitter = emitter
            ticket.issuing_date=anomalie.infos.get('issuing_date')

            print('************************IS TICKET : ', anomalie.infos.get('isticket'))
            ticket.is_refund = anomalie.infos.get('isticket') == '1'
            print(ticket.is_refund)
            if issuing_agency_id:
                ticket.issuing_agency_id = issuing_agency_id


            ticket.save()
            
            # get the corresponding segment
            segment_id = ast.literal_eval(anomalie.infos.get('segment'))
            if segment_id != "":
                if isinstance(segment_id, list):
                    for element in segment_id:
                        segment = PnrAirSegments.objects.get(pk=element)
                        ticket_passenger = TicketPassengerSegment(ticket=ticket,segment=segment)
                        ticket_passenger.save()
                elif isinstance(segment_id, int):
                    segment = PnrAirSegments.objects.get(pk=segment_id)
                    ticket_passenger = TicketPassengerSegment(ticket=ticket,segment=segment)
                    ticket_passenger.save()

        last_user_copying= UserCopying.objects.filter(document=pnr.number).last()
        
        if last_user_copying is not None:
            user_copying = User.objects.get(pk=last_user_copying.user_id.id)
            new_user_copying = UserCopying(document=pnr.number,user_id=user_copying)
            new_user_copying.save()

        ticket.refresh_from_db()

        print(
            "ÉMETTEUR FINAL ENREGISTRÉ :",
            ticket.emitter_id,
            ticket.emitter.username if ticket.emitter else None,
            flush=True
        )
        
        anomalie.status = 1
        anomalie.response_date = datetime.now()
        anomalie.save()
   
        return JsonResponse('ok', safe=False)

@login_required(login_url='index')        
def refuse_anomaly(request):
    if request.method == 'POST':
        anomalie_id = request.POST.get('anomalie_id')
        anomalie = Anomalie.objects.get(pk=anomalie_id)
        anomalie.status = 2
        anomalie.response_date = datetime.now()
        anomalie.admin_id = request.user
        anomalie.save()
        return JsonResponse('ok',safe=False)
            
@login_required(login_url='index')        
def drop_anomaly(request):
    if request.method == 'POST':
        anomalie_id = request.POST.get('anomalie_id')
        anomalie = Anomalie.objects.get(pk=anomalie_id)
        anomalie.status = 3
        anomalie.admin_id = request.user
        anomalie.save()
        return JsonResponse('ok',safe=False)
    
@login_required(login_url='index')
def updateAnomaly(request):
    if request.method == 'POST':
        ticket = request.POST.get('ticket')
        montant = request.POST.get('montant')
        taxe = request.POST.get('taxe')
        anomaly_id = request.POST.get('anomaly_id')
        print('-------------------ANOMALY ----------------------------')
        print(montant)
        anomaly = Anomalie.objects.get(pk=anomaly_id)
        anomaly.infos['ticket_number'] = ticket
        anomaly.infos['montant'] = montant
        anomaly.infos['taxe'] = taxe
        
        anomaly.save()
        return JsonResponse('ok',safe=False)
        
# ------- Notification ---------------------------------
def get_ticket_created_today_not_invoiced(request):
    # get number of ticket not invoiced today
    today = datetime.now().date()

    start_date = datetime(today.year, today.month, today.day, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(today.year, today.month, today.day, 23, 59, 59, tzinfo=timezone.utc)
    
    print('REQUEST USER : ',request.user.id)
    current_user = User.objects.get(id= request.user.id)
    print('CURRENT USER : ',current_user)
    if current_user.role_id == 1:
        tickets = Ticket.objects.filter(pnr_id__system_creation_date__range=[start_date, end_date], is_invoiced= False, fare=0, ticket_status=1, state=0)
    else:
        tickets = Ticket.objects.filter(pnr__agent_id = current_user.id,pnr_id__system_creation_date__range=[start_date, end_date], is_invoiced= False, fare=0, ticket_status=1, state=0)
    
    print('PNRS : ',tickets)
    nbre_pnr = tickets.count()
    print('------------- NOTIF NUMBER----------------- : ',nbre_pnr)

    return tickets

@login_required(login_url="index")
def get_all_pnr_not_fetched(request):
    
    # Récupérer les paramètres du filtre
    pnr_number = request.GET.get('pnr_number','').strip()
    context_filter = request.GET.get('context','').strip()
    follower_id = request.GET.get('follower__id','').strip()
    status = request.GET.get('status','').strip()
    date_creation_str = request.GET.get('date_creation','').strip()
    
    # Construire la queryset de base
    pnr_not_fetched = NotFetched.objects.all()
    
    # Appliquer les filtres
    if pnr_number:
        pnr_not_fetched = pnr_not_fetched.filter(pnr_number__icontains=pnr_number)
    if context_filter:
        pnr_not_fetched = pnr_not_fetched.filter(context__icontains=context_filter)
    if follower_id:
        pnr_not_fetched = pnr_not_fetched.filter(follower=follower_id)
    if status:
        pnr_not_fetched = pnr_not_fetched.filter(status=status)
    if date_creation_str:
        try:
            filter_date = datetime.strptime(date_creation_str, "%Y-%m-%d").date()
            pnr_not_fetched = pnr_not_fetched.filter(date_creation__date= filter_date)
        except ValueError:
            pass  # ignorer les dates invalides
    
    pnr_not_fetched = pnr_not_fetched.order_by('-date_creation')
    
    # Récupérer les numéros de PNR pour faire un lookup massif
    pnr_numbers = pnr_not_fetched.values_list('pnr_number', flat=True)
    pnr_map = {p.number: p for p in Pnr.objects.filter(number__in=pnr_numbers)}

    # Construire une liste enrichie
    enriched_pnrs = []
    for nf in pnr_not_fetched:
        real_pnr = pnr_map.get(nf.pnr_number)
        if real_pnr:
            pnr_id = real_pnr.id
            details_url = reverse('pnr_details', args=[real_pnr.id])
        else:
            pnr_id = None
            details_url = ''
        
        # Ajouter les attributs dynamiques
        nf.pnr_id = pnr_id
        nf.details_url = details_url
        enriched_pnrs.append(nf)
    
    # Pagination manuelle (car on a une liste, pas une QuerySet)
    pnr_count = len(enriched_pnrs)
    row_num = int(request.GET.get('paginate_by', 23) or 23)
    paginator = Paginator(enriched_pnrs, row_num)
    page_num = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_num)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
        
    # Liste des agents
    agent_list = User.objects.filter(
        id__in=NotFetched.objects.values_list('follower', flat=True).distinct()
    ).order_by('username')
        
    # Contexte
    context = {
        'page_obj': page_obj,
        'row_num': row_num,
        'pnr_count': pnr_count,
        'agent_list': agent_list,
        'pnr_number': pnr_number,
        'context': context_filter,
        'follower_id': follower_id,
        'status': status,
        'date_creation': date_creation_str,
    }
    
    return render(request, 'pnr_not_fetched.html', context)
    
def get_updated_pnrs(request):
    last_timestamp = request.GET.get('since')
    if not last_timestamp:
        return JsonResponse({'updated_ids': []})
    
    try:
        # Nettoyer le format ISO
        if last_timestamp.endswith('Z'):
            last_timestamp = last_timestamp[:-1] + '+00:00'
        
        last_time = datetime.fromisoformat(last_timestamp)
        
        # Rendre timezone-aware si nécessaire
        if tz.is_naive(last_time):
            last_time = tz.make_aware(last_time, tz.utc)
        
        # Debug : log pour vérifier
        print(f"Checking updates since: {last_time}")
        
        # Récupérer id ET follower (qui est l'ID de l'utilisateur)
        updated_entries = NotFetched.objects.filter(
            status=0,
            updated_at__gt=last_time
        ).values_list('id', 'follower')  # retourne (id, follower_id)

        # Extraire les IDs (pour la mise à jour globale)
        updated_ids = [entry[0] for entry in updated_entries]

        # Vérifier si l'utilisateur connecté est concerné
        user_id = request.user.id if request.user.is_authenticated else None
        has_my_update = any(entry[1] == user_id for entry in updated_entries)

        return JsonResponse({
            'updated_ids': updated_ids,
            'has_my_update': has_my_update
        })
        
    except (ValueError, AttributeError) as e:
        print(f"Error parsing timestamp: {e}")
        return JsonResponse({'updated_ids': [], 'has_my_update': False})
        
    
@login_required(login_url='index')
def update_not_fetched_state(request):
    context = {}
    if request.method == 'POST':
        if 'not_fetched_id' in request.POST:
            not_fetched_id = request.POST.get('not_fetched_id')
            try:
                # Utiliser get et save au lieu de update pour déclencher auto_now
                not_fetched = NotFetched.objects.get(pk=int(not_fetched_id))
                not_fetched.status = 0
                not_fetched.save()  # Ceci mettra à jour updated_at automatiquement
                context['not_fetched'] = [not_fetched.__dict__]
            except NotFetched.DoesNotExist:
                context['error'] = 'PNR not found'
    return JsonResponse(context)

@login_required(login_url='index')
def get_my_pnr_history(request):
    """Récupère l'historique des PNR non remonté signalés par l'utilisateur connecté"""
    
    my_pnrs = NotFetched.objects.filter(
        follower=request.user
    ).order_by('-date_creation').values(
        'id',
        'pnr_number',
        'context',
        'status',
        'date_creation'
    )[:50]  # Limiter aux 50 derniers
    
    pnrs_data = []
    for item in my_pnrs:
        pnr_data = {
            'id': item['id'],
            'pnr_number': item['pnr_number'],
            'context': item['context'],
            'status': item['status'],
            'date_creation': item['date_creation'],
            'pnr_id': None,
            'details_url': None,
        }
        
        # Si remonté, on fournt le lien vers le PNR
        try:
            real_pnr = Pnr.objects.get(number=item['pnr_number'].upper())
            pnr_data['pnr_id'] = real_pnr.id
            pnr_data['details_url'] = reverse('pnr_details', args=[real_pnr.id])
        except Pnr.DoesNotExist:
            # Le PNR n'existe pas encore dans la table principale → pas de lien
            pnr_data['pnr_id'] = None
            pnr_data['details_url'] = None
            
        pnrs_data.append(pnr_data)
        
    return JsonResponse({'pnrs': pnrs_data})




@login_required(login_url='index')
def pnr_missing_list(request):
    # Accès réservé aux administrateurs
    if request.user.role_id != 1:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    today = tz.localdate()
    date_limit = today - relativedelta(months=12)

    # Date de référence : date GDS, sinon date système.
    pnrs = Pnr.objects.filter(
        Q(gds_creation_date__gte=date_limit, gds_creation_date__lte=today)
        | Q(
            gds_creation_date__isnull=True,
            system_creation_date__date__gte=date_limit,
            system_creation_date__date__lte=today,
        )
    ).filter(
        pnr_status=1,
        is_invoiced=False,
    ).order_by('-system_creation_date')

    missing_pnrs = []

    for pnr in pnrs.prefetch_related('passengers__passenger', 'tickets__passenger', 'others_fees'):
        passengers = [
            link.passenger
            for link in pnr.passengers.all()
            if link.passenger.passenger_status == 1
        ]


        active_tickets = [
            ticket for ticket in pnr.tickets.all()
            if ticket.ticket_status != 0
            and ticket.ticket_type not in ('TST', 'CREDIT_NOTE')
        ]

        active_other_fees = [
            other_fee for other_fee in pnr.others_fees.all()
            if other_fee.other_fee_status != 0
        ]

        missing = []
        if not passengers:
            missing.append('Passager absent')
        elif any(
            not (passenger.name or '').strip()
            and not (passenger.surname or '').strip()
            for passenger in passengers
        ):
            missing.append('Nom du passager absent')

        if not active_tickets and not active_other_fees:
            missing.append('Billet absent')


        if missing:
            missing_pnrs.append({
                'pnr': pnr,
                'passengers': passengers,
                'tickets': active_tickets,
                'missing': missing,
            })

    
    # Tri global avant la pagination
    sort_by = request.GET.get('sort', 'date')
    direction = request.GET.get('direction', 'desc')

    def get_pnr_date(item):
        pnr = item['pnr']
        if pnr.gds_creation_date:
            return pnr.gds_creation_date
        if pnr.system_creation_date:
            return pnr.system_creation_date.date()
        return date.min

    def get_passenger_names(item):
        return ' '.join(
            f"{(p.name or '').strip()} {(p.surname or '').strip()}"
            for p in item['passengers']
        ).casefold()

    def get_missing_info(item):
        return ' '.join(item['missing']).casefold()

    sort_functions = {
        'date': get_pnr_date,
        'passengers': get_passenger_names,
        'missing': get_missing_info,
    }

    if sort_by not in sort_functions:
        sort_by = 'date'

    if direction not in ('asc', 'desc'):
        direction = 'desc'

    missing_pnrs.sort(
        key=sort_functions[sort_by],
        reverse=(direction == 'desc'),
    )

    # Pagination après le tri
    paginator = Paginator(missing_pnrs, 50)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    return render(
        request,
        'pnr_missing_list.html',
        {
            'page_obj': page_obj,
            'total_missing': paginator.count,
            'date_limit': date_limit,
            'today': today,
            'current_sort': sort_by,
            'current_direction': direction,
        }
    )

