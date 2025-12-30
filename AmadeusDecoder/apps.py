from django.apps import AppConfig
from threading import Timer, Thread,Event
import time, os
import datetime
from datetime import datetime, timedelta, timezone
from django.apps.registry import apps

from time import sleep

# import AmadeusDecoder.utilities.configuration_data as configs

class RepeatTimer(Timer):  
    daemon=True 
    def run(self):
        while not self.finished.wait(self.interval):
            self.function(*self.args, **self.kwargs)


'Function that call mail notification of direction'
def start_pnr_daily_report_schedule():
    from AmadeusDecoder.utilities.DailyPnrChecker import get_daily_pnr, notify_direction
    pnrs = get_daily_pnr() 
    today = datetime.now()
    if today.strftime('%H') == '19' and today.strftime('%M') == '15':
        notify_direction(pnrs)


def pnr_unissued_opc_checking():
    from AmadeusDecoder.utilities.PnrUnissuedOpcChecking import get_opc_as_datetime, notify_user
    print("OPC checking...")
    opcs = get_opc_as_datetime()
    tdate = datetime.now() + timedelta(1)
    strtdate = tdate.strftime('%Y-%m-%d %H:%M')
    
    for opc in opcs :
        opc_date = opc.doc_date.strftime('%Y-%m-%d %H:%M')
        if strtdate  ==  opc_date :
            notify_user(opc)

def tjq_mail_alert():
    from AmadeusDecoder.utilities.TjqMailAlert import alert_tjq
    
    tdate = datetime.now()
    checkdate = tdate.strftime('%Y-%m-%d %H:%M')
    mididate = tdate.strftime('%Y-%m-%d 13:50')
    enddate = tdate.strftime('%Y-%m-%d 19:30')
    
    if checkdate  ==  mididate or checkdate  == enddate :
        alert_tjq()

def process_data_control() :
    from AmadeusDecoder.utilities.ProcessDataControl import control_data_gp_odoo
    print("Process control data running...")
    tdate = datetime.now()
    checkdate = tdate.strftime('%Y-%m-%d %H:%M')
    mididate = tdate.strftime('%Y-%m-%d 15:47')
    if checkdate  ==  mididate :
        control_data_gp_odoo()

    

# 'Function checking call every second that will whech in ftp if there are new csv of products'
# def running_product_synhcro():
#     from AmadeusDecoder.utilities.FtpConnection import download_file
#     product_dir = '/export/products'
#     download_file(product_dir)


def checking_pnr_missing():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    now = datetime.now(timezone.utc).replace(microsecond=0)
    # dt = '2022-12-28 09:26:51.000'
    # date_test = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S.%f').replace(tzinfo=timezone.utc)
    MailNotification.pnr_missing_notification(now)


def checking_passenger_segment_missing():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    now = datetime.now(timezone.utc).replace(microsecond=0)
    # dt = '2022-12-28 09:26:51.000'
    # date_test = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S.%f').replace(tzinfo=timezone.utc)
    MailNotification.passenger_segment_missing_notification(now)

def get_all_missing_document():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    MailNotification.all_passenger_segment_missing_notification()
    MailNotification.all_pnr_missing_notification()
    
def checking_pnr_not_uploaded_in_pnr_management():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    now = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=3)
    
    print("âš™ï¸�  PNR update checking...")
    MailNotification.pnr_upload_notification(now)
    
def checking_pnr_not_sent_to_odoo():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    now = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=3)
    
    # ==================== PNR not sent to Odoo checking ====================
    MailNotification.pnr_not_sent_to_odoo(now)

# ================= PNR remontes par Mme Ioly ======= 29/04/25 =============
def check_pnr_remonte():
    from AmadeusDecoder.utilities.MailNotificationParser import MailNotification
    try:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        MailNotification.pnr_remonte(now)

    except Exception as e:
       print("Erreur lors de l'exécution de pnr_remonte : ", e)
    
def load_config(configs):
    print('Loading configurations ...')
    # assign current company to local variable 'session_variable'
    import AmadeusDecoder.utilities.session_variables as session_variables
    from AmadeusDecoder.utilities.ConfigReader import ConfigReader
    # session_variables.current_company = ConfigReader.get_company()
    
    apps.get_models()
    # load company info
    ConfigReader.load_company_info()
    ConfigReader.load_email_source()
    ConfigReader.load_emd_parser_tool_data()
    ConfigReader.load_tst_parser_tool_data()
    ConfigReader.load_zenith_parser_tool_data()
    ConfigReader.load_zenith_parser_receipt_tool_data()
    ConfigReader.load_ticket_parser_tool_data()
    ConfigReader.load_fee_request_tool_data()
    ConfigReader.load_report_email_data()
    ConfigReader.load_pnr_parser_tool_data()
    
    # assign current company to local variable 'session_variable'
    session_variables.current_company = configs.COMPANY_NAME
    print('Configurations loaded ...')

class AmadeusdecoderConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'AmadeusDecoder'

    def ready(self):
        import AmadeusDecoder.models.utilities.signals
        pass
        # run_once = os.environ.get('CMDLINERUNNER_RUN_ONCE') 
        # if run_once is not None:
        #     return 
        # os.environ['CMDLINERUNNER_RUN_ONCE'] = 'True'
        
        # import AmadeusDecoder.utilities.configuration_data as configs
        
        # load_configs = Thread(target=load_config)
        # load_configs.start()
        
        
        # email_thread_once = Thread(target=fetch_email)
        # email_thread_once.start()

        # now = datetime.now()
        # repeat_timer_for_pnr_upload_notification = 0
        
        # # Delete all files in attachments every 1 minutes 
        # task_schedule = RepeatTimer(1 * 60, delete_all_files_in_attachments_dir)
        # task_schedule.start()
        
        # def pnr_upload_repeat_timer(repeat_timer_for_pnr_upload_notification):
        #     print("📢 Mail notification for pnr not updated in pnr management...")
        #     timer_update_check = RepeatTimer(repeat_timer_for_pnr_upload_notification, checking_pnr_not_uploaded_in_pnr_management)
        #     timer_update_check.start()
    
        # if now.weekday() in [0, 1, 2, 3, 4]: # [Lundi, Mardi, Mercredi, Jeudi, Vendredi]            
        #     repeat_timer_for_pnr_upload_notification = 10 * 60
        #     pnr_upload_repeat_timer(repeat_timer_for_pnr_upload_notification)
        # if now.weekday() in [5]: # [Samedi]            
        #     repeat_timer_for_pnr_upload_notification = 60 * 60
        #     pnr_upload_repeat_timer(repeat_timer_for_pnr_upload_notification)
        # if now.weekday() in [6]: # [Dimanche]
        #     repeat_timer_for_pnr_upload_notification = 60 * 180
        #     pnr_upload_repeat_timer(repeat_timer_for_pnr_upload_notification)
        
        # # print("==================== Mail notification for pnr not sent to Odoo ====================")
        # timer_update_check = RepeatTimer(1, checking_pnr_not_sent_to_odoo)
        # timer_update_check.start()
        
        # timer_pnr_remonte = RepeatTimer(1, check_pnr_remonte)
        # timer_pnr_remonte.start()
        
        # print('Mail notification is starting....')
        # timer_pnr_misssing = RepeatTimer(1, checking_pnr_missing)
        # timer_pnr_misssing.start()
        # timer_passenger_segment_missing = RepeatTimer(1, checking_passenger_segment_missing)
        # timer_passenger_segment_missing.start()

        # print('Daily Pnr created starting')
        # timer_schedule = RepeatTimer(60, start_pnr_daily_report_schedule)
        # timer_schedule.start()

        # print('Pnr unissued OPC checking is running...')
        # timer = RepeatTimer(60, pnr_unissued_opc_checking)  
        # timer.start()
        
        # print("📢 ==================== Mail notification for pnr with fee decrease request ====================")
        # timer_update_check = RepeatTimer(1, checking_pnr_with_fee_decrease_request)
        # timer_update_check.start()
        
        # print('Product synchronisation is starting')
        # timer_synchro = RepeatTimer(5, running_product_synhcro)
        # timer_synchro.start()

        # from AmadeusDecoder.utilities.FtpConnection import download_file
        # dest_dir = '/export/products'
        
        # send daily pnr fee update report
        # daily_thread_once = RepeatTimer(3600, send_fee_update_list)
        # daily_thread_once.start()
        

    
def test_function():
    print('Running')

class TestThread(Timer):
    def run(self):
        while not self.finished.wait(self.interval):  
            self.function(*self.args,**self.kwargs)  
            print(' ')

class StackConfig(AppConfig):
    name = 'EmailFetcher'

    def ready(self):
        test_thread = TestThread(1, test_function, [])
        # test_thread.start()