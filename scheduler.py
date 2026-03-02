"""
Programador de notificaciones
"""
import schedule
import time
from datetime import datetime, timedelta
from config import Config
from teams_notifier import TeamsNotifier
import threading

class NotificationScheduler:
    """Programador de notificaciones"""
    
    def __init__(self):
        self.notifier = TeamsNotifier()
        self.running = False
        self.thread = None
    
    def _calculate_notification_times(self):
        """Calcula los horarios de notificación basados en la configuración"""
        tz = Config.get_timezone()
        now = datetime.now(tz)
        
        # Hora de inicio de trabajo
        work_start = now.replace(
            hour=Config.WORK_START_HOUR,
            minute=Config.WORK_START_MINUTE,
            second=0,
            microsecond=0
        )
        
        # Hora de fin de trabajo
        work_end = now.replace(
            hour=Config.WORK_END_HOUR,
            minute=Config.WORK_END_MINUTE,
            second=0,
            microsecond=0
        )
        
        # Hora de notificación antes de inicio
        notification_before_start = work_start - timedelta(
            minutes=Config.NOTIFICATION_BEFORE_START_MINUTES
        )
        
        # Hora de notificación antes de fin
        notification_before_end = work_end - timedelta(
            minutes=Config.NOTIFICATION_BEFORE_END_MINUTES
        )
        
        # Hora de reporte PM (30 minutos antes del fin de jornada)
        pm_report_time = work_end - timedelta(minutes=30)
        
        return {
            'morning': notification_before_start.strftime('%H:%M'),
            'evening': notification_before_end.strftime('%H:%M'),
            'pm_report': pm_report_time.strftime('%H:%M'),
        }
    
    def setup_schedule(self):
        """Configura el horario de notificaciones"""
        times = self._calculate_notification_times()
        
        # Notificación matutina (antes de iniciar jornada)
        schedule.every().day.at(times['morning']).do(
            self._send_morning_notification
        )
        
        # Notificación vespertina (antes de finalizar jornada)
        schedule.every().day.at(times['evening']).do(
            self._send_evening_notification
        )
        
        # Reporte PM (30 minutos antes del fin de jornada, solo días laborables)
        schedule.every().day.at(times['pm_report']).do(
            self._send_pm_report_notification
        )
        
        print(f"📅 Notificaciones programadas:")
        print(f"   - Matutina: {times['morning']}")
        print(f"   - Vespertina: {times['evening']}")
        print(f"   - Reporte PM: {times['pm_report']} (solo días laborables)")
    
    def _send_morning_notification(self):
        """Envía notificación matutina"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Enviando notificación matutina...")
        self.notifier.send_morning_notification()
    
    def _send_evening_notification(self):
        """Envía notificación vespertina"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Enviando notificación vespertina...")
        self.notifier.send_evening_notification()
    
    def _send_pm_report_notification(self):
        """Envía reporte PM (solo en días laborables)"""
        tz = Config.get_timezone()
        now = datetime.now(tz)
        
        # Verificar si es día laborable
        if not Config.is_work_day(now):
            print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] Saltando reporte PM (no es día laborable)")
            return
        
        print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] Enviando reporte PM...")
        self.notifier.send_pm_report_notification(now)
    
    def _run_scheduler(self):
        """Ejecuta el scheduler en un hilo separado"""
        while self.running:
            schedule.run_pending()
            time.sleep(60)  # Verificar cada minuto
    
    def start(self):
        """Inicia el scheduler"""
        if self.running:
            print("⚠️ El scheduler ya está en ejecución")
            return
        
        self.setup_schedule()
        self.running = True
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        print("✅ Scheduler iniciado. Presiona Ctrl+C para detener.")
    
    def stop(self):
        """Detiene el scheduler"""
        self.running = False
        schedule.clear()
        print("🛑 Scheduler detenido")
    
    def run_forever(self):
        """Ejecuta el scheduler indefinidamente"""
        self.start()
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Deteniendo scheduler...")
            self.stop()
