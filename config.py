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
    AZURE_DEVOPS_PROJECT = os.getenv('AZURE_DEVOPS_PROJECT', '')
    
    # Microsoft Teams
    TEAMS_WEBHOOK_URL = os.getenv('TEAMS_WEBHOOK_URL', '')
    
    # Horarios de trabajo
    WORK_START_HOUR = int(os.getenv('WORK_START_HOUR', '9'))
    WORK_START_MINUTE = int(os.getenv('WORK_START_MINUTE', '0'))
    WORK_END_HOUR = int(os.getenv('WORK_END_HOUR', '18'))
    WORK_END_MINUTE = int(os.getenv('WORK_END_MINUTE', '0'))
    WORK_TIMEZONE = os.getenv('WORK_TIMEZONE', 'America/Mexico_City')
    
    # Notificaciones
    NOTIFICATION_BEFORE_START_MINUTES = int(os.getenv('NOTIFICATION_BEFORE_START_MINUTES', '15'))
    NOTIFICATION_BEFORE_END_MINUTES = int(os.getenv('NOTIFICATION_BEFORE_END_MINUTES', '30'))
    
    # Horas mínimas de trabajo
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
        return pytz.timezone(cls.WORK_TIMEZONE)
    
    @classmethod
    def validate(cls):
        """Valida que la configuración esté completa"""
        errors = []
        if not cls.AZURE_DEVOPS_ORG_URL:
            errors.append("AZURE_DEVOPS_ORG_URL no está configurado")
        if not cls.AZURE_DEVOPS_PAT:
            errors.append("AZURE_DEVOPS_PAT no está configurado")
        if not cls.AZURE_DEVOPS_PROJECT:
            errors.append("AZURE_DEVOPS_PROJECT no está configurado")
        if not cls.TEAMS_WEBHOOK_URL:
            errors.append("TEAMS_WEBHOOK_URL no está configurado")
        
        if errors:
            raise ValueError("Errores de configuración:\n" + "\n".join(f"- {e}" for e in errors))
        
        return True
