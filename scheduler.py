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
        
        return {
            'morning': notification_before_start.strftime('%H:%M'),
            'evening': notification_before_end.strftime('%H:%M'),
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
        
        print(f"📅 Notificaciones programadas:")
        print(f"   - Matutina: {times['morning']}")
        print(f"   - Vespertina: {times['evening']}")
    
    def _send_morning_notification(self):
        """Envía notificación matutina"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Enviando notificación matutina...")
        self.notifier.send_morning_notification()
    
    def _send_evening_notification(self):
        """Envía notificación vespertina"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Enviando notificación vespertina...")
        self.notifier.send_evening_notification()
    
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
