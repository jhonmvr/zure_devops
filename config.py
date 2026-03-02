"""
Configuración y utilidades para la aplicación
"""
import os
from dotenv import load_dotenv
from datetime import datetime, time
import pytz

# Cargar variables de entorno
load_dotenv()

class Config:
    """Configuración de la aplicación"""
    
    # Azure DevOps
    AZURE_DEVOPS_ORG_URL = os.getenv('AZURE_DEVOPS_ORG_URL', '')
    AZURE_DEVOPS_PAT = os.getenv('AZURE_DEVOPS_PAT', '')
    # Soporte para múltiples proyectos (separados por comas)
    AZURE_DEVOPS_PROJECTS = os.getenv('AZURE_DEVOPS_PROJECTS', '')
    # Mantener compatibilidad con configuración antigua de un solo proyecto
    AZURE_DEVOPS_PROJECT = os.getenv('AZURE_DEVOPS_PROJECT', '')
    
    # Microsoft Teams
    TEAMS_WEBHOOK_URL = os.getenv('TEAMS_WEBHOOK_URL', '')
    
    # Horarios de trabajo (nuevo formato - con valores por defecto)
    WORK_START = os.getenv('WORK_START', '09:00')  # Formato HH:MM, ej: "09:00"
    WORK_END = os.getenv('WORK_END', '18:00')  # Formato HH:MM, ej: "18:00"
    WORK_HOURS_PER_DAY_STR = os.getenv('WORK_HOURS_PER_DAY', '8')
    WORK_HOURS_PER_DAY = float(WORK_HOURS_PER_DAY_STR) if WORK_HOURS_PER_DAY_STR else 8.0  # Horas esperadas por día
    WORK_DAYS = os.getenv('WORK_DAYS', 'Mon,Tue,Wed,Thu,Fri')  # Días laborables en formato abreviado
    TIMEZONE = os.getenv('TIMEZONE', '')  # Zona horaria, ej: "America/Mexico_City"
    
    # Horarios de trabajo (formato antiguo - mantener compatibilidad)
    WORK_START_HOUR = int(os.getenv('WORK_START_HOUR', '9'))
    WORK_START_MINUTE = int(os.getenv('WORK_START_MINUTE', '0'))
    WORK_END_HOUR = int(os.getenv('WORK_END_HOUR', '18'))
    WORK_END_MINUTE = int(os.getenv('WORK_END_MINUTE', '0'))
    WORK_TIMEZONE = os.getenv('WORK_TIMEZONE', 'America/Mexico_City')
    
    # Notificaciones
    NOTIFICATION_BEFORE_START_MINUTES = int(os.getenv('NOTIFICATION_BEFORE_START_MINUTES', '15'))
    NOTIFICATION_BEFORE_END_MINUTES = int(os.getenv('NOTIFICATION_BEFORE_END_MINUTES', '30'))
    
    # Horas mínimas de trabajo (mantener compatibilidad)
    MIN_WORK_HOURS_PER_DAY = float(os.getenv('MIN_WORK_HOURS_PER_DAY', '8'))
    
    @classmethod
    def get_work_start_time(cls):
        """Obtiene la hora de inicio de trabajo"""
        return time(cls.WORK_START_HOUR, cls.WORK_START_MINUTE)
    
    @classmethod
    def get_work_end_time(cls):
        """Obtiene la hora de fin de trabajo"""
        return time(cls.WORK_END_HOUR, cls.WORK_END_MINUTE)
    
    @classmethod
    def get_timezone(cls):
        """Obtiene la zona horaria configurada"""
        tz = cls.TIMEZONE or cls.WORK_TIMEZONE
        if not tz:
            raise ValueError("TIMEZONE o WORK_TIMEZONE debe estar configurado")
        return pytz.timezone(tz)
    
    @classmethod
    def parse_time_string(cls, time_str: str) -> time:
        """Parsea una cadena de tiempo en formato HH:MM a objeto time"""
        if not time_str:
            raise ValueError("La cadena de tiempo no puede estar vacía")
        try:
            parts = time_str.split(':')
            if len(parts) != 2:
                raise ValueError(f"Formato inválido: {time_str}. Debe ser HH:MM")
            hour = int(parts[0])
            minute = int(parts[1])
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                raise ValueError(f"Valores de hora/minuto inválidos: {time_str}")
            return time(hour, minute)
        except ValueError as e:
            raise ValueError(f"Error al parsear tiempo '{time_str}': {e}")
    
    @classmethod
    def get_work_start_time(cls):
        """Obtiene la hora de inicio de trabajo (compatibilidad con formato nuevo y antiguo)"""
        if cls.WORK_START:
            return cls.parse_time_string(cls.WORK_START)
        return time(cls.WORK_START_HOUR, cls.WORK_START_MINUTE)
    
    @classmethod
    def get_work_end_time(cls):
        """Obtiene la hora de fin de trabajo (compatibilidad con formato nuevo y antiguo)"""
        if cls.WORK_END:
            return cls.parse_time_string(cls.WORK_END)
        return time(cls.WORK_END_HOUR, cls.WORK_END_MINUTE)
    
    @classmethod
    def get_work_start_datetime(cls, target_date: datetime) -> datetime:
        """Retorna datetime con hora de inicio para una fecha específica"""
        tz = cls.get_timezone()
        start_time = cls.get_work_start_time()
        # Si target_date no tiene timezone, usar la configurada
        if target_date.tzinfo is None:
            dt = tz.localize(datetime.combine(target_date.date(), start_time))
        else:
            # Convertir a la timezone configurada
            dt = target_date.replace(hour=start_time.hour, minute=start_time.minute, second=0, microsecond=0)
            dt = dt.astimezone(tz)
        return dt
    
    @classmethod
    def get_work_end_datetime(cls, target_date: datetime) -> datetime:
        """Retorna datetime con hora de fin para una fecha específica"""
        tz = cls.get_timezone()
        end_time = cls.get_work_end_time()
        # Si target_date no tiene timezone, usar la configurada
        if target_date.tzinfo is None:
            dt = tz.localize(datetime.combine(target_date.date(), end_time))
        else:
            # Convertir a la timezone configurada
            dt = target_date.replace(hour=end_time.hour, minute=end_time.minute, second=0, microsecond=0)
            dt = dt.astimezone(tz)
        return dt
    
    @classmethod
    def get_work_days_list(cls) -> list:
        """Obtiene la lista de días laborables desde WORK_DAYS"""
        if not cls.WORK_DAYS:
            return []
        # Mapeo de abreviaciones a números (0=Lunes, 6=Domingo)
        day_map = {
            'Mon': 0, 'Tue': 1, 'Wed': 2, 'Thu': 3, 'Fri': 4, 'Sat': 5, 'Sun': 6,
            'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3, 'Friday': 4, 'Saturday': 5, 'Sunday': 6
        }
        days = [d.strip() for d in cls.WORK_DAYS.split(',')]
        work_days = []
        for day in days:
            if day in day_map:
                work_days.append(day_map[day])
            else:
                raise ValueError(f"Día inválido en WORK_DAYS: {day}. Use abreviaciones como Mon,Tue,Wed,Thu,Fri")
        return work_days
    
    @classmethod
    def is_work_day(cls, target_date: datetime) -> bool:
        """Verifica si la fecha es un día laboral según WORK_DAYS"""
        work_days = cls.get_work_days_list()
        if not work_days:
            # Si no hay días configurados, asumir todos los días excepto sábado y domingo
            weekday = target_date.weekday()
            return weekday < 5  # 0-4 = Lunes a Viernes
        weekday = target_date.weekday()
        return weekday in work_days
    
    @classmethod
    def get_expected_hours_for_date(cls, target_date: datetime) -> float:
        """Calcula horas esperadas según día de semana"""
        if not cls.is_work_day(target_date):
            return 0.0
        # Usar WORK_HOURS_PER_DAY si está configurado, sino calcular desde WORK_START y WORK_END
        if cls.WORK_HOURS_PER_DAY:
            return float(cls.WORK_HOURS_PER_DAY)
        # Calcular diferencia entre WORK_START y WORK_END
        start_time = cls.get_work_start_time()
        end_time = cls.get_work_end_time()
        start_dt = datetime.combine(target_date.date(), start_time)
        end_dt = datetime.combine(target_date.date(), end_time)
        if end_dt < start_dt:
            # Si termina al día siguiente, agregar un día
            end_dt = end_dt.replace(day=end_dt.day + 1)
        diff = end_dt - start_dt
        return diff.total_seconds() / 3600.0
    
    @classmethod
    def get_projects_list(cls):
        """Obtiene la lista de proyectos desde la configuración"""
        # Si hay AZURE_DEVOPS_PROJECTS configurado, usarlo
        if cls.AZURE_DEVOPS_PROJECTS:
            # Soporta lista separada por comas o por líneas
            projects = [p.strip() for p in cls.AZURE_DEVOPS_PROJECTS.replace('\n', ',').split(',')]
            return [p for p in projects if p]  # Eliminar vacíos
        # Compatibilidad con configuración antigua de un solo proyecto
        elif cls.AZURE_DEVOPS_PROJECT:
            return [cls.AZURE_DEVOPS_PROJECT]
        else:
            return []
    
    @classmethod
    def validate(cls):
        """Valida que la configuración esté completa"""
        errors = []
        if not cls.AZURE_DEVOPS_ORG_URL or 'your-organization' in cls.AZURE_DEVOPS_ORG_URL:
            errors.append("AZURE_DEVOPS_ORG_URL no está configurado correctamente (debe ser la URL real de tu organización)")
            errors.append("  >> Actualiza en .env: AZURE_DEVOPS_ORG_URL=https://dev.azure.com/tu-organizacion")
            errors.append("  >> O si usas Visual Studio: AZURE_DEVOPS_ORG_URL=https://tu-organizacion.visualstudio.com")
        if not cls.AZURE_DEVOPS_PAT or cls.AZURE_DEVOPS_PAT == 'your-personal-access-token':
            errors.append("AZURE_DEVOPS_PAT no está configurado correctamente (debe ser tu token real)")
            errors.append("  >> Actualiza en .env: AZURE_DEVOPS_PAT=tu-token-real-aqui")
            errors.append("  >> Crea un token en: Azure DevOps > User Settings > Personal Access Tokens")
        
        # Los proyectos son opcionales - si no están configurados, se obtendrán automáticamente
        # No validamos proyectos aquí
        
        if not cls.TEAMS_WEBHOOK_URL:
            errors.append("TEAMS_WEBHOOK_URL no está configurado")
        
        # Validar variables de horario (validar formato, pero tienen valores por defecto)
        try:
            cls.parse_time_string(cls.WORK_START)
        except ValueError as e:
            errors.append(f"WORK_START inválido: {e}")
        
        try:
            cls.parse_time_string(cls.WORK_END)
        except ValueError as e:
            errors.append(f"WORK_END inválido: {e}")
        
        if cls.WORK_HOURS_PER_DAY <= 0:
            errors.append("WORK_HOURS_PER_DAY debe ser mayor a 0")
        
        if cls.WORK_DAYS:
            try:
                cls.get_work_days_list()
            except ValueError as e:
                errors.append(f"WORK_DAYS inválido: {e}")
        
        if not cls.TIMEZONE and not cls.WORK_TIMEZONE:
            errors.append("TIMEZONE o WORK_TIMEZONE debe estar configurado")
        
        if errors:
            raise ValueError("Errores de configuración:\n" + "\n".join(f"- {e}" for e in errors))
        
        return True
