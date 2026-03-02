"""
Servicio de seguimiento para Project Managers
Identifica colaboradores con tareas pendientes/atrasadas, jornada incompleta o horas no registradas
"""
import logging
import pandas as pd
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Optional
from azure_devops_client import AzureDevOpsClient
from config import Config

logger = logging.getLogger(__name__)


class PMTracker:
    """Tracker de seguimiento para Project Managers"""
    
    def __init__(self):
        """Inicializa el tracker con cliente Azure DevOps"""
        logger.info("Inicializando PMTracker - creando AzureDevOpsClient...")
        try:
            self.client = AzureDevOpsClient()
            logger.info("AzureDevOpsClient creado exitosamente")
        except Exception as e:
            logger.error(f"Error al crear AzureDevOpsClient: {e}", exc_info=True)
            raise
    
    def get_collaborator_status(self, collaborator: Dict, target_date: datetime) -> Dict:
        """Obtiene el estado completo de un colaborador para una fecha específica
        
        Args:
            collaborator: Dict con información del colaborador (de get_all_collaborators)
            target_date: Fecha objetivo para el análisis
        
        Returns:
            Dict con:
                - nombre: Nombre del colaborador
                - email: Email del colaborador
                - pending_tasks: Lista de tareas pendientes
                - overdue_tasks: Lista de tareas atrasadas
                - expected_hours: Horas esperadas según horario
                - logged_hours: Horas registradas
                - missing_hours: Horas faltantes (expected - logged)
                - status: 'ok', 'warning', 'critical'
        """
        user_email = collaborator.get('user_email', '')
        user_name = collaborator.get('user_name', '')
        projects_str = collaborator.get('projects', '')
        projects_list = [p.strip() for p in projects_str.split(',') if p.strip()]
        
        if not user_email:
            return {
                'nombre': user_name,
                'email': user_email,
                'pending_tasks': [],
                'overdue_tasks': [],
                'expected_hours': 0.0,
                'logged_hours': 0.0,
                'missing_hours': 0.0,
                'status': 'ok'
            }
        
        # Calcular horas esperadas
        expected_hours = Config.get_expected_hours_for_date(target_date)
        
        # Obtener tareas pendientes y atrasadas de todos los proyectos
        all_pending_tasks = []
        all_overdue_tasks = []
        total_logged_hours = 0.0
        
        for project_name in projects_list:
            try:
                logger.debug(f"Procesando proyecto '{project_name}' para usuario '{user_email}'")
                project_client = AzureDevOpsClient(project_name=project_name)
                
                # Obtener tareas con fechas objetivo
                logger.debug(f"Obteniendo tareas con fechas objetivo para '{user_email}' en proyecto '{project_name}'")
                tasks = project_client.get_user_work_items_with_due_dates(user_email, project_name)
                logger.debug(f"Se encontraron {len(tasks)} tareas para '{user_email}' en proyecto '{project_name}'")
                
                for task in tasks:
                    all_pending_tasks.append(task)
                    
                    # Verificar si está atrasada
                    target_date_task = task.get('target_date')
                    if target_date_task:
                        # Si target_date es datetime, comparar fechas
                        if isinstance(target_date_task, datetime):
                            task_date = target_date_task.date()
                            target_date_only = target_date.date()
                            if task_date < target_date_only:
                                all_overdue_tasks.append(task)
                        elif isinstance(target_date_task, date):
                            if target_date_task < target_date.date():
                                all_overdue_tasks.append(task)
                
                # Obtener horas registradas
                logger.debug(f"Obteniendo horas registradas para '{user_email}' en proyecto '{project_name}'")
                logged_hours = project_client.get_user_logged_hours(user_email, target_date, project_name)
                logger.debug(f"Horas registradas para '{user_email}' en proyecto '{project_name}': {logged_hours}")
                total_logged_hours += logged_hours
                
            except Exception as e:
                logger.warning(f"Error procesando proyecto {project_name} para {user_email}: {e}", exc_info=True)
                print(f"Error procesando proyecto {project_name} para {user_email}: {e}")
                continue
        
        # Calcular horas faltantes
        missing_hours = max(0.0, expected_hours - total_logged_hours)
        
        # Determinar status
        status = 'ok'
        if missing_hours > 0 or len(all_overdue_tasks) > 0:
            status = 'critical'
        elif len(all_pending_tasks) > 0:
            status = 'warning'
        
        return {
            'nombre': user_name,
            'email': user_email,
            'pending_tasks': all_pending_tasks,
            'overdue_tasks': all_overdue_tasks,
            'expected_hours': expected_hours,
            'logged_hours': total_logged_hours,
            'missing_hours': missing_hours,
            'status': status
        }
    
    def generate_pm_summary(self, target_date: datetime) -> List[Dict]:
        """Genera resumen de seguimiento para todos los colaboradores
        
        Args:
            target_date: Fecha objetivo para el análisis
        
        Returns:
            Lista de dicts con resumen por colaborador (solo quienes tienen problemas)
        """
        collaborators = self.client.get_all_collaborators()
        alerts = []
        
        for collaborator in collaborators:
            status = self.get_collaborator_status(collaborator, target_date)
            
            # Solo incluir en alertas si hay problemas
            if status['status'] != 'ok':
                alerts.append(status)
        
        return alerts
    
    def generate_message(self, collaborator_status: Dict, target_date: datetime) -> str:
        """Genera mensaje personalizado tipo WhatsApp/Teams para un colaborador
        
        Args:
            collaborator_status: Dict con estado del colaborador (de get_collaborator_status)
            target_date: Fecha objetivo
        
        Returns:
            Mensaje formateado listo para enviar
        """
        nombre = collaborator_status.get('nombre', '')
        pending_count = len(collaborator_status.get('pending_tasks', []))
        overdue_count = len(collaborator_status.get('overdue_tasks', []))
        missing_hours = collaborator_status.get('missing_hours', 0.0)
        logged_hours = collaborator_status.get('logged_hours', 0.0)
        expected_hours = collaborator_status.get('expected_hours', 0.0)
        
        # Obtener hora de fin de trabajo
        work_end = Config.get_work_end_datetime(target_date)
        work_end_str = work_end.strftime('%H:%M')
        
        # Si todo está OK
        if collaborator_status.get('status') == 'ok':
            return f"Hola {nombre},\n\nTodo al día. Gracias."
        
        # Construir mensaje con problemas
        message_parts = [f"Hola {nombre},\n"]
        
        # Línea de tareas
        if overdue_count > 0:
            message_parts.append(f"Tienes {pending_count} tareas pendientes ({overdue_count} atrasadas).")
        elif pending_count > 0:
            message_parts.append(f"Tienes {pending_count} tareas pendientes.")
        
        # Línea de horas
        if missing_hours > 0:
            message_parts.append(f"Faltan {missing_hours:.1f} horas de registro (registradas: {logged_hours:.1f}h / esperadas: {expected_hours:.1f}h).")
        
        # Cierre con solicitud
        message_parts.append(f"\nPorfa actualiza antes de {work_end_str}.")
        
        return "\n".join(message_parts)
    
    def generate_pm_report(self, target_date: Optional[datetime] = None) -> Dict:
        """Ejecuta análisis completo y genera reporte PM
        
        Args:
            target_date: Fecha objetivo (default: hoy)
        
        Returns:
            Dict con:
                - summary: Lista de alertas (solo quienes tienen problemas)
                - messages: Dict email -> mensaje personalizado
                - report_data: Datos completos de todos los colaboradores
        """
        if target_date is None:
            tz = Config.get_timezone()
            target_date = datetime.now(tz)
        elif target_date.tzinfo is None:
            tz = Config.get_timezone()
            target_date = tz.localize(target_date)
        
        # Obtener todos los colaboradores
        logger.info("Obteniendo lista de colaboradores...")
        try:
            collaborators = self.client.get_all_collaborators()
            logger.info(f"Se obtuvieron {len(collaborators)} colaboradores")
        except Exception as e:
            logger.error(f"Error al obtener colaboradores: {e}", exc_info=True)
            raise
        
        # Generar estado para cada colaborador
        report_data = []
        messages = {}
        
        logger.info(f"Procesando estado de {len(collaborators)} colaboradores...")
        for idx, collaborator in enumerate(collaborators, 1):
            logger.info(f"Procesando colaborador {idx}/{len(collaborators)}: {collaborator.get('user_email', 'N/A')}")
            status = self.get_collaborator_status(collaborator, target_date)
            report_data.append(status)
            
            # Generar mensaje para todos (incluyendo los que están OK)
            message = self.generate_message(status, target_date)
            messages[status['email']] = message
        
        # Filtrar solo alertas (quienes tienen problemas)
        summary = [s for s in report_data if s['status'] != 'ok']
        
        return {
            'summary': summary,
            'messages': messages,
            'report_data': report_data,
            'target_date': target_date
        }
    
    def save_report_to_excel(self, report_data: Dict, output_file: Optional[str] = None) -> Optional[str]:
        """Guarda reporte completo en Excel
        
        Args:
            report_data: Dict con datos del reporte (de generate_pm_report)
            output_file: Ruta opcional del archivo. Si no se especifica, se genera automáticamente
        
        Returns:
            Ruta del archivo Excel generado, o None si hay error
        """
        try:
            reports_dir = Path('reports')
            reports_dir.mkdir(exist_ok=True)
            
            # Preparar datos para Excel
            excel_data = []
            for data in report_data.get('report_data', []):
                excel_data.append({
                    'Nombre': data.get('nombre', ''),
                    'Email': data.get('email', ''),
                    'Tareas Pendientes': len(data.get('pending_tasks', [])),
                    'Tareas Atrasadas': len(data.get('overdue_tasks', [])),
                    'Horas Esperadas': data.get('expected_hours', 0),
                    'Horas Registradas': data.get('logged_hours', 0),
                    'Horas Faltantes': data.get('missing_hours', 0),
                    'Estado': data.get('status', ''),
                })
            
            df = pd.DataFrame(excel_data)
            
            if output_file:
                filepath = Path(output_file)
            else:
                target_date = report_data.get('target_date', datetime.now())
                if isinstance(target_date, datetime):
                    date_str = target_date.strftime('%Y%m%d')
                else:
                    date_str = datetime.now().strftime('%Y%m%d')
                filepath = reports_dir / f'pm_seguimiento_{date_str}.xlsx'
            
            df.to_excel(filepath, index=False, engine='openpyxl')
            logger.info(f"Reporte Excel guardado en: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Error al guardar reporte Excel: {e}", exc_info=True)
            return None