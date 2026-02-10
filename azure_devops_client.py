"""
Cliente para interactuar con Azure DevOps API
"""
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import Config

class AzureDevOpsClient:
    """Cliente para Azure DevOps REST API"""
    
    def __init__(self):
        import urllib.parse
        
        org_url = Config.AZURE_DEVOPS_ORG_URL.rstrip('/')
        self.pat = Config.AZURE_DEVOPS_PAT
        self.project = Config.AZURE_DEVOPS_PROJECT
        
        # Si la URL incluye el proyecto, extraerlo
        # Formato esperado: https://org.visualstudio.com/ProjectName o https://dev.azure.com/org/ProjectName
        if '/_apis/' not in org_url:
            parts = org_url.split('/')
            # Detectar si tiene proyecto en la URL (más de 3 partes después de https://)
            if len(parts) > 3:
                # URL tiene formato: https://org.visualstudio.com/ProjectName
                self.org_url = '/'.join(parts[:3])  # https://org.visualstudio.com o https://dev.azure.com
                if not self.project:
                    # Extraer el proyecto de la URL y decodificarlo
                    project_from_url = '/'.join(parts[3:])
                    self.project = urllib.parse.unquote(project_from_url)
            else:
                self.org_url = org_url
        else:
            self.org_url = org_url
        
        # Validar que tenemos proyecto
        if not self.project:
            raise ValueError(
                "No se pudo determinar el proyecto. "
                "Configura AZURE_DEVOPS_PROJECT en .env o incluye el proyecto en AZURE_DEVOPS_ORG_URL"
            )
        
        self.base_url = f"{self.org_url}/{self.project}" if self.project else self.org_url
        self.headers = {
            'Authorization': f'Basic {self._encode_pat()}',
            'Content-Type': 'application/json'
        }
    
    def _encode_pat(self) -> str:
        """Codifica el PAT en base64"""
        import base64
        pat_bytes = f':{self.pat}'.encode('ascii')
        return base64.b64encode(pat_bytes).decode('ascii')
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Realiza una petición a la API de Azure DevOps"""
        url = f"{self.base_url}/_apis/{endpoint}"
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()
    
    def get_projects(self) -> List[Dict]:
        """Obtiene la lista de proyectos"""
        url = f"{self.org_url}/_apis/projects?api-version=7.1"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json().get('value', [])
    
    def get_team_members(self, team_name: Optional[str] = None) -> List[Dict]:
        """Obtiene los miembros del equipo"""
        import urllib.parse
        
        # Codificar el nombre del proyecto para la URL
        project_encoded = urllib.parse.quote(self.project, safe='')
        
        if team_name:
            # Obtener miembros de un equipo específico
            team_encoded = urllib.parse.quote(team_name, safe='')
            url = f"{self.org_url}/_apis/projects/{project_encoded}/teams/{team_encoded}/members?api-version=7.1"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json().get('value', [])
        else:
            # Obtener todos los equipos del proyecto y luego sus miembros
            teams_url = f"{self.org_url}/_apis/projects/{project_encoded}/teams?api-version=7.1"
            teams_response = requests.get(teams_url, headers=self.headers)
            teams_response.raise_for_status()
            teams = teams_response.json().get('value', [])
            
            all_members = []
            seen_user_ids = set()
            
            for team in teams:
                team_id = team.get('id')
                if team_id:
                    members_url = f"{self.org_url}/_apis/projects/{project_encoded}/teams/{team_id}/members?api-version=7.1"
                    members_response = requests.get(members_url, headers=self.headers)
                    if members_response.status_code == 200:
                        members = members_response.json().get('value', [])
                        for member in members:
                            identity = member.get('identity', {})
                            user_id = identity.get('id', '')
                            # Evitar duplicados
                            if user_id and user_id not in seen_user_ids:
                                seen_user_ids.add(user_id)
                                all_members.append(member)
            
            return all_members
    
    def get_work_items(self, wiql_query: Optional[str] = None, 
                      work_item_types: Optional[List[str]] = None) -> List[Dict]:
        """Obtiene elementos de trabajo (historias, tareas, bugs, etc.)"""
        if not wiql_query:
            # Query por defecto: obtener todos los elementos activos
            work_item_types = work_item_types or ['User Story', 'Task', 'Bug', 'Feature']
            types_str = "', '".join(work_item_types)
            wiql_query = f"""
            SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo], 
                   [System.WorkItemType], [System.CreatedDate], [System.ChangedDate]
            FROM WorkItems
            WHERE [System.TeamProject] = @project
            AND [System.WorkItemType] IN ('{types_str}')
            AND [System.State] <> 'Closed'
            ORDER BY [System.ChangedDate] DESC
            """
        
        # Ejecutar query WIQL
        wiql_url = f"{self.base_url}/_apis/wit/wiql?api-version=7.1"
        wiql_response = requests.post(
            wiql_url,
            headers=self.headers,
            json={'query': wiql_query}
        )
        wiql_response.raise_for_status()
        work_item_refs = wiql_response.json().get('workItems', [])
        
        if not work_item_refs:
            return []
        
        # Obtener detalles de los elementos de trabajo
        work_item_ids = [wi['id'] for wi in work_item_refs[:200]]  # Límite de 200
        ids_str = ','.join(map(str, work_item_ids))
        
        endpoint = f"wit/workitems?ids={ids_str}&api-version=7.1&$expand=all"
        work_items = self._make_request(endpoint)
        
        return work_items.get('value', [])
    
    def get_user_work_items(self, user_email: str, state: Optional[str] = None) -> List[Dict]:
        """Obtiene los elementos de trabajo asignados a un usuario"""
        state_filter = f"AND [System.State] = '{state}'" if state else ""
        wiql_query = f"""
        SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo], 
               [System.WorkItemType], [System.CreatedDate], [System.ChangedDate]
        FROM WorkItems
        WHERE [System.TeamProject] = @project
        AND [System.AssignedTo] = '{user_email}'
        {state_filter}
        ORDER BY [System.ChangedDate] DESC
        """
        return self.get_work_items(wiql_query)
    
    def get_pending_tasks(self, user_email: Optional[str] = None) -> List[Dict]:
        """Obtiene tareas pendientes (no cerradas)"""
        if user_email:
            return self.get_user_work_items(user_email, state=None)
        else:
            wiql_query = """
            SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo], 
                   [System.WorkItemType], [System.CreatedDate], [System.ChangedDate]
            FROM WorkItems
            WHERE [System.TeamProject] = @project
            AND [System.State] IN ('New', 'Active', 'To Do', 'In Progress')
            ORDER BY [System.ChangedDate] DESC
            """
            return self.get_work_items(wiql_query)
    
    def get_work_item_time_tracking(self, work_item_id: int, 
                                   start_date: Optional[datetime] = None,
                                   end_date: Optional[datetime] = None) -> Dict:
        """Obtiene el tiempo registrado en un elemento de trabajo"""
        # Nota: Azure DevOps no tiene una API directa para tiempo registrado
        # Esto requeriría usar extensiones o APIs personalizadas
        # Por ahora, retornamos información básica
        endpoint = f"wit/workitems/{work_item_id}?api-version=7.1&$expand=all"
        work_item = self._make_request(endpoint)
        
        # Intentar obtener campos de tiempo si existen
        fields = work_item.get('fields', {})
        time_data = {
            'work_item_id': work_item_id,
            'title': fields.get('System.Title', ''),
            'completed_work': fields.get('Microsoft.VSTS.Scheduling.CompletedWork', 0),
            'original_estimate': fields.get('Microsoft.VSTS.Scheduling.OriginalEstimate', 0),
            'remaining_work': fields.get('Microsoft.VSTS.Scheduling.RemainingWork', 0),
        }
        
        return time_data
    
    def get_user_activities(self, user_email: str, 
                           start_date: datetime, 
                           end_date: datetime) -> List[Dict]:
        """Obtiene las actividades de un usuario en un rango de fechas"""
        # Obtener elementos de trabajo asignados al usuario
        work_items = self.get_user_work_items(user_email)
        
        activities = []
        for wi in work_items:
            fields = wi.get('fields', {})
            changed_date_str = fields.get('System.ChangedDate', '')
            if changed_date_str:
                changed_date = datetime.fromisoformat(changed_date_str.replace('Z', '+00:00'))
                if start_date <= changed_date <= end_date:
                    activities.append({
                        'work_item_id': wi.get('id'),
                        'title': fields.get('System.Title', ''),
                        'state': fields.get('System.State', ''),
                        'changed_date': changed_date,
                        'work_item_type': fields.get('System.WorkItemType', ''),
                    })
        
        return activities
