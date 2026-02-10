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
        """Genera un reporte de miembros del equipo"""
        members = self.client.get_team_members()
        
        data = []
        seen_users = set()
        for member in members:
            identity = member.get('identity', {})
            user_id = identity.get('id', '')
            
            if user_id and user_id not in seen_users:
                seen_users.add(user_id)
                data.append({
                    'ID': user_id,
                    'Nombre': identity.get('displayName', ''),
                    'Email': identity.get('uniqueName', ''),
                    'Tipo': identity.get('descriptor', ''),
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
                'URL': f"{Config.AZURE_DEVOPS_ORG_URL}/{Config.AZURE_DEVOPS_PROJECT}/_workitems/edit/{wi.get('id', '')}",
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
        
        # Obtener todos los miembros del equipo
        members = self.client.get_team_members()
        
        summary_data = []
        for member in members:
            identity = member.get('identity', {})
            user_email = identity.get('uniqueName', '')
            user_name = identity.get('displayName', '')
            
            if not user_email:
                continue
            
            # Obtener actividades del usuario
            activities = self.client.get_user_activities(user_email, start_date, end_date)
            
            # Obtener tareas pendientes
            pending_tasks = self.client.get_pending_tasks(user_email)
            
            # Calcular horas trabajadas (simplificado - basado en cambios de estado)
            work_hours = len(activities) * 0.5  # Estimación: 0.5 horas por actividad
            
            summary_data.append({
                'Usuario': user_name,
                'Email': user_email,
                'Tareas Pendientes': len(pending_tasks),
                'Actividades Hoy': len(activities),
                'Horas Estimadas': round(work_hours, 2),
                'Cumple Horas Mínimas': 'Sí' if work_hours >= Config.MIN_WORK_HOURS_PER_DAY else 'No',
            })
        
        df = pd.DataFrame(summary_data)
        filename = self.reports_dir / f'resumen_diario_{date.strftime("%Y%m%d")}.xlsx'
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
            reports['miembros'] = self.generate_team_members_report()
        except Exception as e:
            print(f"Error generando reporte de miembros: {e}")
        
        try:
            reports['elementos_trabajo'] = self.generate_work_items_report()
        except Exception as e:
            print(f"Error generando reporte de elementos de trabajo: {e}")
        
        try:
            reports['resumen_diario'] = self.generate_daily_summary_report()
        except Exception as e:
            print(f"Error generando reporte resumen diario: {e}")
        
        return reports
