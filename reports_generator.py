"""
Generador de reportes de Azure DevOps
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
from azure_devops_client import AzureDevOpsClient
from config import Config

class ReportsGenerator:
    """Generador de reportes"""
    
    def __init__(self):
        self.client = AzureDevOpsClient()
        self.reports_dir = Path('reports')
        self.reports_dir.mkdir(exist_ok=True)
    
    def generate_projects_report(self) -> str:
        """Genera un reporte de proyectos"""
        projects = self.client.get_projects()
        
        data = []
        for project in projects:
            data.append({
                'ID': project.get('id', ''),
                'Nombre': project.get('name', ''),
                'Descripción': project.get('description', ''),
                'Estado': project.get('state', ''),
                'URL': project.get('url', ''),
            })
        
        df = pd.DataFrame(data)
        filename = self.reports_dir / f'proyectos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_team_members_report(self) -> str:
        """Genera un reporte de miembros del equipo (incluye todos los colaboradores)"""
        # Usar get_all_collaborators para incluir a todos (equipos + work items)
        collaborators = self.client.get_all_collaborators()
        
        data = []
        for collab in collaborators:
            data.append({
                'ID': collab.get('user_id', ''),
                'Nombre': collab.get('user_name', ''),
                'Email': collab.get('user_email', ''),
                'Proyectos': collab.get('projects', ''),
                'Equipos': collab.get('teams', ''),
                'Fuente': collab.get('source', ''),
                'Work Items': collab.get('work_items_count', 0),
                'Descriptor': collab.get('identity', {}).get('descriptor', ''),
            })
        
        df = pd.DataFrame(data)
        filename = self.reports_dir / f'miembros_equipo_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_work_items_report(self, work_item_types: Optional[List[str]] = None) -> str:
        """Genera un reporte de elementos de trabajo"""
        work_items = self.client.get_work_items(work_item_types=work_item_types)
        
        data = []
        for wi in work_items:
            fields = wi.get('fields', {})
            assigned_to = fields.get('System.AssignedTo', {})
            assigned_to_name = assigned_to.get('displayName', '') if isinstance(assigned_to, dict) else str(assigned_to)
            
            data.append({
                'ID': wi.get('id', ''),
                'Título': fields.get('System.Title', ''),
                'Tipo': fields.get('System.WorkItemType', ''),
                'Estado': fields.get('System.State', ''),
                'Asignado a': assigned_to_name,
                'Fecha Creación': fields.get('System.CreatedDate', ''),
                'Fecha Modificación': fields.get('System.ChangedDate', ''),
                'URL': f"{Config.AZURE_DEVOPS_ORG_URL}/{self.client.project}/_workitems/edit/{wi.get('id', '')}",
            })
        
        df = pd.DataFrame(data)
        filename = self.reports_dir / f'elementos_trabajo_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_user_tasks_report(self, user_email: str) -> str:
        """Genera un reporte de tareas de un usuario específico"""
        work_items = self.client.get_user_work_items(user_email)
        
        data = []
        for wi in work_items:
            fields = wi.get('fields', {})
            time_data = self.client.get_work_item_time_tracking(wi.get('id'))
            
            data.append({
                'ID': wi.get('id', ''),
                'Título': fields.get('System.Title', ''),
                'Tipo': fields.get('System.WorkItemType', ''),
                'Estado': fields.get('System.State', ''),
                'Horas Completadas': time_data.get('completed_work', 0),
                'Estimación Original': time_data.get('original_estimate', 0),
                'Trabajo Restante': time_data.get('remaining_work', 0),
                'Fecha Creación': fields.get('System.CreatedDate', ''),
                'Fecha Modificación': fields.get('System.ChangedDate', ''),
            })
        
        df = pd.DataFrame(data)
        safe_email = user_email.replace('@', '_at_').replace('.', '_')
        filename = self.reports_dir / f'tareas_{safe_email}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_daily_summary_report(self, date: Optional[datetime] = None) -> str:
        """Genera un reporte resumen diario"""
        if not date:
            date = datetime.now()
        
        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = date.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Obtener todos los colaboradores (equipos + work items)
        collaborators = self.client.get_all_collaborators()
        
        summary_data = []
        for collab in collaborators:
            user_email = collab.get('user_email', '')
            user_name = collab.get('user_name', '')
            projects_str = collab.get('projects', '')
            projects_list = [p.strip() for p in projects_str.split(',') if p.strip()]
            
            if not user_email:
                continue
            
            # Obtener actividades del usuario en todos sus proyectos
            total_activities = 0
            total_pending_tasks = 0
            
            for project_name in projects_list:
                project_client = AzureDevOpsClient(project_name=project_name)
                try:
                    activities = project_client.get_user_activities(user_email, start_date, end_date)
                    total_activities += len(activities)
                    pending_tasks = project_client.get_pending_tasks(user_email)
                    total_pending_tasks += len(pending_tasks)
                except Exception:
                    pass
            
            # Calcular horas trabajadas (simplificado - basado en cambios de estado)
            work_hours = total_activities * 0.5  # Estimación: 0.5 horas por actividad
            
            summary_data.append({
                'Usuario': user_name,
                'Email': user_email,
                'Proyectos': projects_str,
                'Tareas Pendientes': total_pending_tasks,
                'Actividades Hoy': total_activities,
                'Horas Estimadas': round(work_hours, 2),
                'Cumple Horas Mínimas': 'Sí' if work_hours >= Config.MIN_WORK_HOURS_PER_DAY else 'No',
            })
        
        df = pd.DataFrame(summary_data)
        filename = self.reports_dir / f'resumen_diario_{date.strftime("%Y%m%d")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_collaborators_report(self) -> str:
        """Genera un reporte completo de todos los colaboradores (equipos + work items)"""
        all_collaborators = self.client.get_all_collaborators()
        
        data = []
        for collab in all_collaborators:
            data.append({
                'ID Usuario': collab.get('user_id', ''),
                'Nombre': collab.get('user_name', ''),
                'Email': collab.get('user_email', ''),
                'Proyectos': collab.get('projects', ''),
                'Equipos': collab.get('teams', ''),
                'Fuente': collab.get('source', ''),
                'Work Items Asignados': collab.get('work_items_count', 0),
                'Descriptor': collab.get('identity', {}).get('descriptor', ''),
            })
        
        df = pd.DataFrame(data)
        filename = self.reports_dir / f'colaboradores_completo_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_all_projects_report(self) -> str:
        """Genera un reporte de todos los proyectos de la organización"""
        all_projects = self.client.get_projects()
        
        # Incluir todos los proyectos de la organización
        projects_data = []
        for project in all_projects:
            projects_data.append({
                'ID': project.get('id', ''),
                'Nombre': project.get('name', ''),
                'Descripción': project.get('description', ''),
                'Estado': project.get('state', ''),
                'URL': project.get('url', ''),
                'Visibilidad': project.get('visibility', ''),
                'Monitoreado': 'Sí' if project.get('name') in self.client.projects else 'No',
            })
        
        df = pd.DataFrame(projects_data)
        filename = self.reports_dir / f'todos_proyectos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_cross_project_summary(self) -> str:
        """Genera un resumen consolidado de todos los proyectos de la organización"""
        summary_data = []
        
        # Usar todos los proyectos que el cliente tiene cargados (automáticos o configurados)
        for project_name in self.client.projects:
            project_client = AzureDevOpsClient(project_name=project_name)
            
            try:
                # Obtener datos del proyecto
                pending_tasks = project_client.get_pending_tasks()
                members = project_client.get_team_members()
                
                # Contar tipos de work items
                work_items = project_client.get_work_items()
                work_items_by_type = {}
                for wi in work_items:
                    wi_type = wi.get('fields', {}).get('System.WorkItemType', 'Unknown')
                    work_items_by_type[wi_type] = work_items_by_type.get(wi_type, 0) + 1
                
                summary_data.append({
                    'Proyecto': project_name,
                    'ID Proyecto': project_client.get_project_id(project_name) or 'N/A',
                    'Miembros': len(members),
                    'Tareas Pendientes': len(pending_tasks),
                    'Total Work Items': len(work_items),
                    'User Stories': work_items_by_type.get('User Story', 0),
                    'Tasks': work_items_by_type.get('Task', 0),
                    'Bugs': work_items_by_type.get('Bug', 0),
                    'Features': work_items_by_type.get('Feature', 0),
                })
            except Exception as e:
                print(f"Error procesando proyecto {project_name}: {e}")
                summary_data.append({
                    'Proyecto': project_name,
                    'ID Proyecto': 'Error',
                    'Miembros': 0,
                    'Tareas Pendientes': 0,
                    'Total Work Items': 0,
                    'User Stories': 0,
                    'Tasks': 0,
                    'Bugs': 0,
                    'Features': 0,
                })
        
        df = pd.DataFrame(summary_data)
        filename = self.reports_dir / f'resumen_multi_proyecto_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        
        return str(filename)
    
    def generate_all_reports(self):
        """Genera todos los reportes disponibles"""
        reports = {}
        
        try:
            reports['proyectos'] = self.generate_projects_report()
        except Exception as e:
            print(f"Error generando reporte de proyectos: {e}")
        
        try:
            reports['todos_proyectos'] = self.generate_all_projects_report()
        except Exception as e:
            print(f"Error generando reporte de todos los proyectos: {e}")
        
        try:
            reports['colaboradores'] = self.generate_collaborators_report()
        except Exception as e:
            print(f"Error generando reporte de colaboradores: {e}")
        
        try:
            reports['miembros'] = self.generate_team_members_report()
        except Exception as e:
            print(f"Error generando reporte de miembros: {e}")
        
        try:
            reports['resumen_multi_proyecto'] = self.generate_cross_project_summary()
        except Exception as e:
            print(f"Error generando resumen multi-proyecto: {e}")
        
        try:
            reports['elementos_trabajo'] = self.generate_work_items_report()
        except Exception as e:
            print(f"Error generando reporte de elementos de trabajo: {e}")
        
        try:
            reports['resumen_diario'] = self.generate_daily_summary_report()
        except Exception as e:
            print(f"Error generando reporte resumen diario: {e}")
        
        return reports
