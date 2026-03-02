"""
Integración con Microsoft Teams para enviar notificaciones
"""
import requests
import json
from typing import List, Dict, Optional
from datetime import datetime
from config import Config
from azure_devops_client import AzureDevOpsClient
from pm_tracker import PMTracker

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
        from datetime import timezone
        tz = Config.get_timezone()
        today = datetime.now(tz)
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
        """Envía notificación de inicio de jornada consolidada de todos los proyectos"""
        # Obtener tareas pendientes de todos los proyectos
        all_pending_tasks = {}
        total_tasks = 0
        
        for project_name in self.client.projects:
            project_client = AzureDevOpsClient(project_name=project_name)
            try:
                pending = project_client.get_pending_tasks()
                if pending:
                    all_pending_tasks[project_name] = len(pending)
                    total_tasks += len(pending)
            except Exception:
                pass
        
        message = f"🌅 **¡Buenos días!**\n\nEs hora de comenzar tu jornada laboral.\n\n"
        
        if total_tasks > 0:
            message += f"📋 **Resumen de tareas pendientes por proyecto:**\n\n"
            for project_name, task_count in all_pending_tasks.items():
                message += f"• **{project_name}**: {task_count} tareas pendientes\n"
            message += f"\n**Total**: {total_tasks} tareas pendientes en todos los proyectos."
        else:
            message += "✅ No hay tareas pendientes en ningún proyecto. ¡Excelente! 🎉"
        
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
        
        # Verificar horas de trabajo para todos los colaboradores de todos los proyectos
        all_members = self.client.get_all_collaborators()
        users_with_low_hours = []
        
        from datetime import timezone
        tz = Config.get_timezone()
        today = datetime.now(tz)
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Agrupar por usuario para evitar duplicados
        seen_users = {}
        for collab in all_members:
            user_email = collab.get('user_email', '')
            user_name = collab.get('user_name', '')
            projects_str = collab.get('projects', '')
            projects_list = [p.strip() for p in projects_str.split(',') if p.strip()]
            
            if user_email and user_email not in seen_users:
                # Obtener actividades del usuario (puede estar en múltiples proyectos)
                total_activities = 0
                for proj_name in projects_list:
                    project_client = AzureDevOpsClient(project_name=proj_name)
                    try:
                        activities = project_client.get_user_activities(user_email, start_date, end_date)
                        total_activities += len(activities)
                    except Exception:
                        pass
                
                work_hours = total_activities * 0.5
                seen_users[user_email] = {
                    'name': user_name,
                    'hours': work_hours,
                    'projects': projects_list
                }
        
        # Verificar horas mínimas
        for user_email, user_data in seen_users.items():
            if user_data['hours'] < Config.MIN_WORK_HOURS_PER_DAY:
                users_with_low_hours.append({
                    'name': user_data['name'],
                    'hours': user_data['hours'],
                    'projects': ', '.join(user_data['projects'])
                })
        
        if users_with_low_hours:
            message += "\n\n⚠️ **Usuarios con horas incompletas:**\n"
            for user in users_with_low_hours:
                projects_info = f" ({user.get('projects', '')})" if user.get('projects') else ""
                message += f"- {user['name']}: {user['hours']:.1f} horas{projects_info}\n"
        
        return self.send_message("🌆 Fin de Jornada", message, "FF6B00")
    
    def send_daily_summary(self) -> bool:
        """Envía un resumen diario consolidado de todos los proyectos"""
        from datetime import timezone
        tz = Config.get_timezone()
        today = datetime.now(tz)
        all_members = self.client.get_all_team_members()
        
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Contar tareas totales por proyecto
        total_pending_by_project = {}
        for project_name in self.client.projects:
            project_client = AzureDevOpsClient(project_name=project_name)
            try:
                pending = project_client.get_pending_tasks()
                total_pending_by_project[project_name] = len(pending)
            except Exception:
                total_pending_by_project[project_name] = 0
        
        total_pending = sum(total_pending_by_project.values())
        
        summary_parts = [
            f"📊 **Resumen del Día - {today.strftime('%d/%m/%Y')}**\n\n",
            f"📋 Tareas pendientes totales: **{total_pending}**\n",
            f"👥 Colaboradores únicos: **{len(all_members)}**\n",
            f"📁 Proyectos monitoreados: **{len(self.client.projects)}**\n\n",
            "**Tareas por Proyecto:**\n"
        ]
        
        for project_name, task_count in total_pending_by_project.items():
            summary_parts.append(f"• **{project_name}**: {task_count} tareas pendientes\n")
        
        summary_parts.append("\n**Estado por Usuario (Top 10):**\n")
        
        # Agrupar usuarios únicos
        seen_users = {}
        for collab in all_members:
            user_email = collab.get('user_email', '')
            user_name = collab.get('user_name', '')
            projects_str = collab.get('projects', '')
            projects_list = [p.strip() for p in projects_str.split(',') if p.strip()]
            
            if user_email and user_email not in seen_users:
                # Contar tareas y actividades del usuario en todos sus proyectos
                total_user_tasks = 0
                total_activities = 0
                
                for proj_name in projects_list:
                    project_client = AzureDevOpsClient(project_name=proj_name)
                    try:
                        user_tasks = project_client.get_pending_tasks(user_email)
                        total_user_tasks += len(user_tasks)
                        activities = project_client.get_user_activities(user_email, start_date, end_date)
                        total_activities += len(activities)
                    except Exception:
                        pass
                
                work_hours = total_activities * 0.5
                seen_users[user_email] = {
                    'name': user_name,
                    'tasks': total_user_tasks,
                    'hours': work_hours
                }
        
        # Ordenar por horas trabajadas y tomar top 10
        sorted_users = sorted(seen_users.items(), key=lambda x: x[1]['hours'], reverse=True)[:10]
        
        for user_email, user_data in sorted_users:
            status_icon = "✅" if user_data['hours'] >= Config.MIN_WORK_HOURS_PER_DAY else "⚠️"
            summary_parts.append(
                f"{status_icon} **{user_data['name']}**: {user_data['tasks']} tareas pendientes, "
                f"{user_data['hours']:.1f}h trabajadas\n"
            )
        
        message = "".join(summary_parts)
        return self.send_message("📊 Resumen Diario", message, "0078D4")
    
    def send_pm_report_notification(self, target_date: Optional[datetime] = None) -> bool:
        """Genera y envía reporte PM por Teams con resumen y archivo Excel
        
        Args:
            target_date: Fecha objetivo para el reporte (default: hoy)
        
        Returns:
            True si se envió correctamente, False en caso contrario
        """
        try:
            from datetime import timedelta
            
            # Configurar fecha
            if target_date is None:
                tz = Config.get_timezone()
                target_date = datetime.now(tz)
            elif target_date.tzinfo is None:
                tz = Config.get_timezone()
                target_date = tz.localize(target_date)
            
            # Formatear fecha para el título
            date_str = target_date.strftime('%d de %B %Y')
            # Convertir mes a español
            meses = {
                'January': 'Enero', 'February': 'Febrero', 'March': 'Marzo',
                'April': 'Abril', 'May': 'Mayo', 'June': 'Junio',
                'July': 'Julio', 'August': 'Agosto', 'September': 'Septiembre',
                'October': 'Octubre', 'November': 'Noviembre', 'December': 'Diciembre'
            }
            for eng, esp in meses.items():
                date_str = date_str.replace(eng, esp)
            
            # Obtener todos los colaboradores
            collaborators = self.client.get_all_collaborators()
            
            # Configurar rango de fechas para el día
            start_date = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            # Procesar cada colaborador para obtener tareas y horas
            resources_with_tasks = []
            resources_without_tasks = []
            total_completed_work = 0.0
            
            for collab in collaborators:
                user_email = collab.get('user_email', '')
                user_name = collab.get('user_name', '')
                projects_str = collab.get('projects', '')
                projects_list = [p.strip() for p in projects_str.split(',') if p.strip()]
                
                if not user_email or not user_name:
                    continue
                
                # Obtener tareas y horas por proyecto
                total_tasks = 0
                total_cw_hours = 0.0
                user_projects = []
                
                for project_name in projects_list:
                    try:
                        project_client = AzureDevOpsClient(project_name=project_name)
                        
                        # Obtener work items asignados al usuario
                        wiql_query = f"""
                        SELECT [System.Id], [System.AssignedTo]
                        FROM WorkItems
                        WHERE [System.TeamProject] = @project
                        AND [System.AssignedTo] = '{user_email}'
                        """
                        
                        base_url = f"{project_client.org_url}/{project_name}"
                        wiql_url = f"{base_url}/_apis/wit/wiql?api-version=7.1"
                        wiql_response = requests.post(
                            wiql_url,
                            headers=project_client.headers,
                            json={'query': wiql_query},
                            timeout=30
                        )
                        
                        if wiql_response.status_code == 200:
                            work_item_refs = wiql_response.json().get('workItems', [])
                            
                            if work_item_refs:
                                # Obtener detalles para calcular CompletedWork
                                work_item_ids = [wi['id'] for wi in work_item_refs[:200]]
                                ids_str = ','.join(map(str, work_item_ids))
                                
                                endpoint = f"wit/workitems?ids={ids_str}&api-version=7.1&$expand=all"
                                work_items_url = f"{base_url}/_apis/{endpoint}"
                                work_items_response = requests.get(work_items_url, headers=project_client.headers, timeout=30)
                                
                                if work_items_response.status_code == 200:
                                    work_items = work_items_response.json().get('value', [])
                                    
                                    for wi in work_items:
                                        fields = wi.get('fields', {})
                                        completed_work = fields.get('Microsoft.VSTS.Scheduling.CompletedWork', 0)
                                        if completed_work:
                                            total_cw_hours += float(completed_work)
                                    
                                    total_tasks += len(work_items)
                                    if project_name not in user_projects:
                                        user_projects.append(project_name)
                    except Exception as e:
                        # Si falla, intentar obtener horas con el método alternativo
                        try:
                            logged_hours = project_client.get_user_logged_hours(user_email, target_date, project_name)
                            if logged_hours > 0:
                                total_cw_hours += logged_hours
                                # Estimar tareas basado en horas
                                if total_tasks == 0:
                                    total_tasks = max(1, int(logged_hours / 2))
                                if project_name not in user_projects:
                                    user_projects.append(project_name)
                        except:
                            pass
                
                # Clasificar recurso
                if total_tasks > 0 or total_cw_hours > 0:
                    resources_with_tasks.append({
                        'nombre': user_name,
                        'proyecto': ', '.join(user_projects) if user_projects else 'N/A',
                        'tareas': total_tasks,
                        'cw_hours': total_cw_hours
                    })
                    total_completed_work += total_cw_hours
                else:
                    resources_without_tasks.append(user_name)
            
            # Generar Excel usando PMTracker
            tracker = PMTracker()
            report = tracker.generate_pm_report(target_date)
            excel_path = tracker.save_report_to_excel(report)
            
            # Construir mensaje con el nuevo formato
            message_parts = [
                f"**Reporte de Tareas Actualizadas - {date_str}**\n\n",
                f"**Resumen General**\n",
                f"• Total de Recursos: **{len(collaborators)}**\n",
                f"• Recursos con Tareas: **{len(resources_with_tasks)}**\n",
                f"• Recursos sin Tareas: **{len(resources_without_tasks)}**\n",
                f"• Completed Work Total: **{total_completed_work:.1f} horas**\n\n"
            ]
            
            # Recursos CON Tareas Registradas
            if resources_with_tasks:
                message_parts.append("**Recursos CON Tareas Registradas**\n\n")
                message_parts.append("| Recurso | Proyecto | Tareas | CW (h) |\n")
                message_parts.append("|---------|----------|--------|--------|\n")
                
                # Ordenar por horas descendente
                sorted_resources = sorted(resources_with_tasks, key=lambda x: x['cw_hours'], reverse=True)
                
                for resource in sorted_resources:
                    nombre = resource['nombre']
                    proyecto = resource['proyecto']
                    tareas = resource['tareas']
                    cw_hours = resource['cw_hours']
                    
                    # Truncar si es muy largo
                    if len(nombre) > 40:
                        nombre = nombre[:37] + "..."
                    if len(proyecto) > 40:
                        proyecto = proyecto[:37] + "..."
                    
                    message_parts.append(f"| {nombre} | {proyecto} | {tareas} | {cw_hours:.1f} |\n")
            
            # Recursos SIN Tareas Registradas
            if resources_without_tasks:
                message_parts.append(f"\n**Recursos SIN Tareas Registradas (0.0h)**\n\n")
                for nombre in sorted(resources_without_tasks):
                    message_parts.append(f"• {nombre}\n")
            
            # Información del archivo Excel
            if excel_path:
                message_parts.append(f"\n\nEl reporte detallado con todas las tareas por recurso está en `{excel_path}`")
            
            message = "".join(message_parts)
            
            return self.send_message(f"📊 Reporte de Tareas Actualizadas - {date_str}", message, "0078D4")
            
        except Exception as e:
            print(f"Error generando/enviando reporte PM: {e}")
            import traceback
            traceback.print_exc()
            return False