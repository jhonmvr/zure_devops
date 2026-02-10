"""
Integración con Microsoft Teams para enviar notificaciones
"""
import requests
import json
from typing import List, Dict, Optional
from datetime import datetime
from config import Config
from azure_devops_client import AzureDevOpsClient

class TeamsNotifier:
    """Notificador de Microsoft Teams"""
    
    def __init__(self):
        self.webhook_url = Config.TEAMS_WEBHOOK_URL
        self.client = AzureDevOpsClient()
    
    def send_message(self, title: str, message: str, color: str = "0078D4") -> bool:
        """Envía un mensaje a Teams"""
        if not self.webhook_url:
            print("TEAMS_WEBHOOK_URL no está configurado")
            return False
        
        payload = {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "themeColor": color,
            "summary": title,
            "sections": [{
                "activityTitle": title,
                "text": message,
                "markdown": True
            }]
        }
        
        try:
            response = requests.post(self.webhook_url, json=payload)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error enviando mensaje a Teams: {e}")
            return False
    
    def send_pending_tasks_notification(self, user_email: Optional[str] = None) -> bool:
        """Envía notificación de tareas pendientes"""
        pending_tasks = self.client.get_pending_tasks(user_email)
        
        if not pending_tasks:
            message = "✅ **¡Excelente!** No tienes tareas pendientes."
            return self.send_message("📋 Estado de Tareas", message, "28A745")
        
        # Agrupar por usuario si no se especifica uno
        if user_email:
            tasks_text = "\n".join([
                f"- **{task['fields'].get('System.Title', 'Sin título')}** "
                f"({task['fields'].get('System.State', 'N/A')}) - "
                f"[Ver tarea]({Config.AZURE_DEVOPS_ORG_URL}/{Config.AZURE_DEVOPS_PROJECT}/_workitems/edit/{task.get('id', '')})"
                for task in pending_tasks[:10]  # Limitar a 10 tareas
            ])
            
            if len(pending_tasks) > 10:
                tasks_text += f"\n\n... y {len(pending_tasks) - 10} tareas más"
            
            message = f"⚠️ Tienes **{len(pending_tasks)}** tareas pendientes:\n\n{tasks_text}"
            return self.send_message("📋 Tareas Pendientes", message, "FF6B00")
        else:
            # Notificación general para todos
            message = f"⚠️ Hay **{len(pending_tasks)}** tareas pendientes en el proyecto."
            return self.send_message("📋 Tareas Pendientes del Proyecto", message, "FF6B00")
    
    def send_work_hours_notification(self, user_email: str) -> bool:
        """Envía notificación sobre horas de trabajo"""
        today = datetime.now()
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        activities = self.client.get_user_activities(user_email, start_date, end_date)
        work_hours = len(activities) * 0.5  # Estimación
        
        if work_hours < Config.MIN_WORK_HOURS_PER_DAY:
            hours_needed = Config.MIN_WORK_HOURS_PER_DAY - work_hours
            message = (
                f"⏰ **Recordatorio de Horas de Trabajo**\n\n"
                f"Has registrado **{work_hours:.1f} horas** hoy.\n"
                f"Te faltan **{hours_needed:.1f} horas** para cumplir el mínimo diario "
                f"({Config.MIN_WORK_HOURS_PER_DAY} horas).\n\n"
                f"Actividades registradas: {len(activities)}"
            )
            return self.send_message("⏰ Horas de Trabajo", message, "DC3545")
        else:
            message = (
                f"✅ **Horas de Trabajo Completadas**\n\n"
                f"Has registrado **{work_hours:.1f} horas** hoy.\n"
                f"¡Buen trabajo! 🎉"
            )
            return self.send_message("⏰ Horas de Trabajo", message, "28A745")
    
    def send_morning_notification(self) -> bool:
        """Envía notificación de inicio de jornada"""
        pending_tasks = self.client.get_pending_tasks()
        
        message = (
            f"🌅 **¡Buenos días!**\n\n"
            f"Es hora de comenzar tu jornada laboral.\n\n"
        )
        
        if pending_tasks:
            message += (
                f"📋 Tienes **{len(pending_tasks)}** tareas pendientes.\n"
                f"¡Que tengas un día productivo! 💪"
            )
        else:
            message += "✅ No tienes tareas pendientes. ¡Excelente! 🎉"
        
        return self.send_message("🌅 Inicio de Jornada", message, "0078D4")
    
    def send_evening_notification(self) -> bool:
        """Envía notificación de fin de jornada"""
        pending_tasks = self.client.get_pending_tasks()
        
        message = (
            f"🌆 **Fin de Jornada**\n\n"
            f"Es hora de finalizar tu jornada laboral.\n\n"
        )
        
        if pending_tasks:
            message += (
                f"⚠️ Recuerda que tienes **{len(pending_tasks)}** tareas pendientes.\n"
                f"Considera actualizar el estado de tus tareas antes de terminar."
            )
        else:
            message += "✅ No tienes tareas pendientes. ¡Buen trabajo! 🎉"
        
        # Verificar horas de trabajo para todos los usuarios
        members = self.client.get_team_members()
        users_with_low_hours = []
        
        today = datetime.now()
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        for member in members:
            identity = member.get('identity', {})
            user_email = identity.get('uniqueName', '')
            user_name = identity.get('displayName', '')
            
            if user_email:
                activities = self.client.get_user_activities(user_email, start_date, end_date)
                work_hours = len(activities) * 0.5
                
                if work_hours < Config.MIN_WORK_HOURS_PER_DAY:
                    users_with_low_hours.append({
                        'name': user_name,
                        'hours': work_hours
                    })
        
        if users_with_low_hours:
            message += "\n\n⚠️ **Usuarios con horas incompletas:**\n"
            for user in users_with_low_hours:
                message += f"- {user['name']}: {user['hours']:.1f} horas\n"
        
        return self.send_message("🌆 Fin de Jornada", message, "FF6B00")
    
    def send_daily_summary(self) -> bool:
        """Envía un resumen diario"""
        today = datetime.now()
        pending_tasks = self.client.get_pending_tasks()
        members = self.client.get_team_members()
        
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        summary_parts = [
            f"📊 **Resumen del Día - {today.strftime('%d/%m/%Y')}**\n\n",
            f"📋 Tareas pendientes en el proyecto: **{len(pending_tasks)}**\n",
            f"👥 Miembros del equipo: **{len(members)}**\n\n",
            "**Estado por Usuario:**\n"
        ]
        
        for member in members[:10]:  # Limitar a 10 usuarios
            identity = member.get('identity', {})
            user_email = identity.get('uniqueName', '')
            user_name = identity.get('displayName', '')
            
            if user_email:
                user_tasks = self.client.get_pending_tasks(user_email)
                activities = self.client.get_user_activities(user_email, start_date, end_date)
                work_hours = len(activities) * 0.5
                
                status_icon = "✅" if work_hours >= Config.MIN_WORK_HOURS_PER_DAY else "⚠️"
                summary_parts.append(
                    f"{status_icon} **{user_name}**: {len(user_tasks)} tareas pendientes, "
                    f"{work_hours:.1f}h trabajadas\n"
                )
        
        message = "".join(summary_parts)
        return self.send_message("📊 Resumen Diario", message, "0078D4")
