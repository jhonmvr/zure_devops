"""
Cliente para interactuar con Azure DevOps API
"""
import logging
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import Config

logger = logging.getLogger(__name__)

class AzureDevOpsClient:
    """Cliente para Azure DevOps REST API - Multi-proyecto"""
    
    def __init__(self, project_name: Optional[str] = None):
        import urllib.parse
        
        logger.info(f"Inicializando AzureDevOpsClient con project_name={project_name}")
        org_url = Config.AZURE_DEVOPS_ORG_URL.rstrip('/')
        self.pat = Config.AZURE_DEVOPS_PAT
        
        logger.debug(f"Org URL configurada: {org_url}")
        
        # Extraer org_url primero
        if '/_apis/' not in org_url:
            parts = org_url.split('/')
            if len(parts) > 3:
                self.org_url = '/'.join(parts[:3])
            else:
                self.org_url = org_url
        else:
            self.org_url = org_url
        
        logger.debug(f"Org URL procesada: {self.org_url}")
        
        # Preparar headers básicos para obtener proyectos si es necesario
        temp_headers = {
            'Authorization': f'Basic {self._encode_pat_temp()}',
            'Content-Type': 'application/json'
        }
        
        # Si se especifica un proyecto, usarlo; si no, obtener todos los proyectos de la organización
        if project_name:
            self.projects = [project_name]
            self.project = project_name  # Mantener compatibilidad
        else:
            configured_projects = Config.get_projects_list()
            if configured_projects:
                # Usar proyectos configurados
                logger.info(f"Usando proyectos configurados: {configured_projects}")
                self.projects = configured_projects
            else:
                # Obtener todos los proyectos de la organización automáticamente
                logger.info("No hay proyectos configurados, obteniendo automáticamente de la organización...")
                try:
                    projects_url = f"{self.org_url}/_apis/projects?api-version=7.1"
                    logger.debug(f"Solicitando proyectos desde: {projects_url}")
                    projects_response = requests.get(projects_url, headers=temp_headers, timeout=30)
                    projects_response.raise_for_status()
                    all_projects_data = projects_response.json().get('value', [])
                    logger.info(f"Se encontraron {len(all_projects_data)} proyectos en total")
                    # Filtrar solo proyectos activos
                    self.projects = [p.get('name') for p in all_projects_data if p.get('state') == 'wellFormed']
                    if not self.projects:
                        # Si no hay proyectos activos, usar todos
                        self.projects = [p.get('name') for p in all_projects_data if p.get('name')]
                    logger.info(f"Proyectos seleccionados: {self.projects}")
                except Exception as e:
                    logger.error(f"Error al obtener proyectos automáticamente: {e}", exc_info=True)
                    print(f"Advertencia: No se pudieron obtener proyectos automáticamente: {e}")
                    self.projects = []
            
            # Para compatibilidad, usar el primer proyecto si hay solo uno
            self.project = self.projects[0] if self.projects else None
        
        # Asegurarse de que todos los proyectos estén completamente decodificados
        decoded_projects = []
        for project in self.projects:
            for _ in range(5):
                decoded = urllib.parse.unquote(project)
                if decoded == project:
                    break
                project = decoded
            decoded_projects.append(project)
        self.projects = decoded_projects
        self.project = self.projects[0] if self.projects else None
        
        if not self.projects:
            error_msg = "No se pudo determinar ningún proyecto.\n"
            error_msg += "Posibles causas:\n"
            error_msg += "1. AZURE_DEVOPS_ORG_URL no está configurado correctamente (debe ser la URL real de tu organización)\n"
            error_msg += "2. AZURE_DEVOPS_PAT no es válido o no tiene permisos suficientes\n"
            error_msg += "3. No hay proyectos disponibles en la organización\n"
            error_msg += "4. No tienes acceso a la organización\n\n"
            error_msg += "Solución: Configura AZURE_DEVOPS_PROJECTS en .env con los nombres de tus proyectos separados por comas."
            raise ValueError(error_msg)
        
        self.base_url = f"{self.org_url}/{self.project}" if self.project else self.org_url
        self.headers = {
            'Authorization': f'Basic {self._encode_pat()}',
            'Content-Type': 'application/json'
        }
        
        # Cache de IDs de proyectos
        self._project_ids_cache = {}
        self._load_project_ids()
    
    def _encode_pat_temp(self) -> str:
        """Codifica el PAT en base64 (método temporal para inicialización)"""
        import base64
        pat_bytes = f':{self.pat}'.encode('ascii')
        return base64.b64encode(pat_bytes).decode('ascii')
    
    def _load_project_ids(self):
        """Carga los IDs de todos los proyectos"""
        try:
            all_projects = self.get_projects()
            for proj in all_projects:
                proj_name = proj.get('name')
                if proj_name in self.projects:
                    self._project_ids_cache[proj_name] = proj.get('id')
        except Exception:
            pass
    
    def get_project_id(self, project_name: Optional[str] = None) -> Optional[str]:
        """Obtiene el ID de un proyecto por su nombre"""
        if project_name:
            return self._project_ids_cache.get(project_name)
        # Si no se especifica, devolver el ID del primer proyecto (compatibilidad)
        if self.project:
            return self._project_ids_cache.get(self.project)
        return None
    
    @property
    def project_id(self):
        """Propiedad para compatibilidad con código existente"""
        return self.get_project_id()
    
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
        import json
        import os
        
        # Usar el ID del proyecto si está disponible, de lo contrario usar el nombre codificado
        if self.project_id:
            project_identifier = self.project_id
        else:
            # Codificar el nombre del proyecto para la URL
            project_encoded = urllib.parse.quote(self.project, safe='')
            project_identifier = project_encoded
        
        if team_name:
            # Obtener miembros de un equipo específico
            team_encoded = urllib.parse.quote(team_name, safe='')
            url = f"{self.org_url}/_apis/projects/{project_identifier}/teams/{team_encoded}/members?api-version=7.1"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json().get('value', [])
        else:
            # Obtener todos los equipos del proyecto y luego sus miembros
            teams_url = f"{self.org_url}/_apis/projects/{project_identifier}/teams?api-version=7.1"
            teams_response = requests.get(teams_url, headers=self.headers)
            teams_response.raise_for_status()
            teams = teams_response.json().get('value', [])
            
            all_members = []
            seen_user_ids = set()
            
            for team in teams:
                team_id = team.get('id')
                if team_id:
                    members_url = f"{self.org_url}/_apis/projects/{project_identifier}/teams/{team_id}/members?api-version=7.1"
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
    
    def get_all_team_members(self) -> List[Dict]:
        """Obtiene todos los miembros de todos los equipos de todos los proyectos"""
        logger.info(f"Obteniendo miembros de equipos para {len(self.projects)} proyectos...")
        all_members = []
        seen_user_ids = set()
        
        for project_name in self.projects:
            logger.debug(f"Procesando proyecto '{project_name}' para obtener equipos...")
            project_id = self.get_project_id(project_name)
            if not project_id:
                # Intentar obtener el ID si no está en cache
                logger.debug(f"Project ID no encontrado en cache para '{project_name}', buscando...")
                try:
                    all_projects = self.get_projects()
                    for proj in all_projects:
                        if proj.get('name') == project_name:
                            project_id = proj.get('id')
                            self._project_ids_cache[project_name] = project_id
                            logger.debug(f"Project ID encontrado para '{project_name}': {project_id}")
                            break
                except Exception as e:
                    logger.warning(f"Error al obtener project ID para '{project_name}': {e}")
                    continue
            
            if not project_id:
                logger.warning(f"No se pudo obtener project ID para '{project_name}', saltando...")
                continue
            
            # Obtener todos los equipos del proyecto
            teams_url = f"{self.org_url}/_apis/projects/{project_id}/teams?api-version=7.1"
            logger.debug(f"Obteniendo equipos desde: {teams_url}")
            teams_response = requests.get(teams_url, headers=self.headers, timeout=30)
            
            if teams_response.status_code != 200:
                logger.warning(f"Error al obtener equipos para proyecto '{project_name}': status={teams_response.status_code}")
                continue
            
            teams = teams_response.json().get('value', [])
            logger.info(f"Proyecto '{project_name}': Se encontraron {len(teams)} equipos")
            
            # Obtener miembros de cada equipo
            for team in teams:
                team_id = team.get('id')
                team_name = team.get('name', '')
                if team_id:
                    members_url = f"{self.org_url}/_apis/projects/{project_id}/teams/{team_id}/members?api-version=7.1"
                    logger.debug(f"Obteniendo miembros del equipo '{team_name}' (ID: {team_id})...")
                    members_response = requests.get(members_url, headers=self.headers, timeout=30)
                    
                    if members_response.status_code == 200:
                        members = members_response.json().get('value', [])
                        logger.debug(f"Equipo '{team_name}': Se encontraron {len(members)} miembros")
                        for member in members:
                            identity = member.get('identity', {})
                            user_id = identity.get('id', '')
                            
                            # Evitar duplicados y agregar información del proyecto
                            if user_id and user_id not in seen_user_ids:
                                seen_user_ids.add(user_id)
                                # Agregar información del proyecto y equipo al miembro
                                member['project_name'] = project_name
                                member['project_id'] = project_id
                                member['team_name'] = team_name
                                member['team_id'] = team_id
                                all_members.append(member)
                    else:
                        logger.warning(f"Error al obtener miembros del equipo '{team_name}': status={members_response.status_code}")
        
        logger.info(f"Total de miembros de equipos encontrados: {len(all_members)}")
        return all_members
    
    def get_all_collaborators(self) -> List[Dict]:
        """Obtiene TODOS los colaboradores: miembros de equipos + personas que tienen work items asignados"""
        logger.info("Iniciando obtención de colaboradores...")
        all_collaborators = {}
        seen_user_ids = set()
        
        # 1. Obtener miembros de equipos
        logger.info("Paso 1: Obteniendo miembros de equipos...")
        try:
            team_members = self.get_all_team_members()
            logger.info(f"Se encontraron {len(team_members)} miembros de equipos")
        except Exception as e:
            logger.error(f"Error al obtener miembros de equipos: {e}", exc_info=True)
            raise
        for member in team_members:
            identity = member.get('identity', {})
            user_id = identity.get('id', '')
            user_email = identity.get('uniqueName', '')
            project_name = member.get('project_name', '')
            team_name = member.get('team_name', '')
            
            if user_id:
                if user_id not in all_collaborators:
                    seen_user_ids.add(user_id)
                    all_collaborators[user_id] = {
                        'identity': identity,
                        'user_id': user_id,
                        'user_email': user_email,
                        'user_name': identity.get('displayName', ''),
                        'projects': set([project_name]) if project_name else set(),
                        'teams': set([team_name]) if team_name else set(),
                        'source': 'team_member',
                        'work_items_count': 0
                    }
                else:
                    # Agregar proyecto y equipo adicionales
                    if project_name:
                        all_collaborators[user_id]['projects'].add(project_name)
                    if team_name:
                        all_collaborators[user_id]['teams'].add(team_name)
        
        # 2. Obtener personas que tienen work items asignados en todos los proyectos
        logger.info(f"Paso 2: Obteniendo colaboradores de work items en {len(self.projects)} proyectos...")
        for project_name in self.projects:
            try:
                logger.info(f"Procesando proyecto '{project_name}' para obtener work items...")
                project_client = AzureDevOpsClient(project_name=project_name)
                # Obtener todos los work items del proyecto (no solo activos)
                wiql_query = """
                SELECT [System.Id], [System.AssignedTo]
                FROM WorkItems
                WHERE [System.TeamProject] = @project
                AND [System.AssignedTo] <> ''
                """
                
                # Ejecutar query WIQL
                base_url = f"{self.org_url}/{project_name}"
                wiql_url = f"{base_url}/_apis/wit/wiql?api-version=7.1"
                logger.debug(f"Ejecutando query WIQL en: {wiql_url}")
                wiql_response = requests.post(
                    wiql_url,
                    headers=self.headers,
                    json={'query': wiql_query},
                    timeout=30
                )
                logger.debug(f"Respuesta WIQL para proyecto '{project_name}': status={wiql_response.status_code}")
                
                if wiql_response.status_code == 200:
                    work_item_refs = wiql_response.json().get('workItems', [])
                    logger.info(f"Proyecto '{project_name}': Se encontraron {len(work_item_refs)} work items")
                    
                    if work_item_refs:
                        # Procesar work items en lotes de 200 (límite de la API)
                        user_work_items = {}
                        batch_size = 200
                        total_batches = (len(work_item_refs) + batch_size - 1) // batch_size
                        logger.info(f"Procesando {total_batches} lote(s) de work items para proyecto '{project_name}'...")
                        
                        for i in range(0, len(work_item_refs), batch_size):
                            batch_num = (i // batch_size) + 1
                            logger.debug(f"Procesando lote {batch_num}/{total_batches} para proyecto '{project_name}' (items {i} a {min(i+batch_size, len(work_item_refs))})")
                            batch = work_item_refs[i:i + batch_size]
                            work_item_ids = [wi['id'] for wi in batch]
                            ids_str = ','.join(map(str, work_item_ids))
                            
                            endpoint = f"wit/workitems?ids={ids_str}&api-version=7.1&$expand=all"
                            work_items_url = f"{base_url}/_apis/{endpoint}"
                            logger.debug(f"Obteniendo detalles de work items desde: {work_items_url[:100]}...")
                            work_items_response = requests.get(work_items_url, headers=self.headers, timeout=30)
                            logger.debug(f"Respuesta work items lote {batch_num}: status={work_items_response.status_code}")
                            
                            if work_items_response.status_code == 200:
                                work_items = work_items_response.json().get('value', [])
                                
                                # Contar work items por usuario
                                for wi in work_items:
                                    assigned_to = wi.get('fields', {}).get('System.AssignedTo', {})
                                    if isinstance(assigned_to, dict):
                                        user_id = assigned_to.get('id', '')
                                        
                                        if user_id:
                                            if user_id not in user_work_items:
                                                user_work_items[user_id] = {
                                                    'identity': assigned_to,
                                                    'count': 0,
                                                    'projects': set()
                                                }
                                            user_work_items[user_id]['count'] += 1
                                            user_work_items[user_id]['projects'].add(project_name)
                        
                        # Agregar o actualizar colaboradores
                        for user_id, data in user_work_items.items():
                            if user_id not in all_collaborators:
                                # Nuevo colaborador encontrado solo por work items
                                all_collaborators[user_id] = {
                                    'identity': data['identity'],
                                    'user_id': user_id,
                                    'user_email': data['identity'].get('uniqueName', ''),
                                    'user_name': data['identity'].get('displayName', ''),
                                    'projects': data['projects'],
                                    'teams': set(),
                                    'source': 'work_item',
                                    'work_items_count': data['count']
                                }
                                seen_user_ids.add(user_id)
                            else:
                                # Actualizar colaborador existente
                                all_collaborators[user_id]['projects'].add(project_name)
                                all_collaborators[user_id]['work_items_count'] += data['count']
                                if all_collaborators[user_id]['source'] == 'team_member':
                                    all_collaborators[user_id]['source'] = 'both'
            except Exception as e:
                logger.warning(f"Error procesando proyecto {project_name} para colaboradores: {e}", exc_info=True)
                print(f"Error procesando proyecto {project_name} para colaboradores: {e}")
                continue
        
        # Convertir a lista
        logger.info(f"Total de colaboradores únicos encontrados: {len(all_collaborators)}")
        result = []
        for user_id, data in all_collaborators.items():
            result.append({
                'identity': data['identity'],
                'user_id': user_id,
                'user_email': data['user_email'],
                'user_name': data['user_name'],
                'projects': ', '.join(sorted(data['projects'])) if isinstance(data['projects'], set) else ', '.join(data['projects']),
                'teams': ', '.join(sorted(data['teams'])) if isinstance(data['teams'], set) and data['teams'] else (', '.join(data['teams']) if data['teams'] else 'N/A'),
                'source': data['source'],
                'work_items_count': data['work_items_count']
            })
        
        logger.info(f"Retornando {len(result)} colaboradores")
        return result
    
    def get_organization_identities(self, filter_value: str = '') -> List[Dict]:
        """Obtiene todas las identidades/usuarios de la organización usando Identities API"""
        # Nota: Requiere permisos de lectura de identidades
        url = f"{self.org_url}/_apis/identities?api-version=7.1"
        
        params = {
            'api-version': '7.1',
            'filterValue': filter_value,
            'queryMembership': 'None'  # None = todos, Direct = solo miembros directos
        }
        
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        
        return response.json().get('value', [])
    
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
    
    def get_user_work_items_with_due_dates(self, user_email: str, project_name: Optional[str] = None) -> List[Dict]:
        """Obtiene work items asignados al usuario con fechas objetivo (due dates)
        
        Args:
            user_email: Email del usuario
            project_name: Nombre del proyecto (opcional, si no se especifica usa self.project)
        
        Returns:
            Lista de dicts con: id, título, estado, fecha objetivo, proyecto, work_item_type
        """
        # Si se especifica un proyecto, crear cliente temporal para ese proyecto
        if project_name:
            temp_client = AzureDevOpsClient(project_name=project_name)
            base_url = f"{temp_client.org_url}/{project_name}"
            headers = temp_client.headers
        else:
            base_url = self.base_url
            headers = self.headers
        
        # Query WIQL para obtener work items asignados al usuario con estados "To Do" o "In Progress"
        wiql_query = f"""
        SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo], 
               [System.WorkItemType], [Microsoft.VSTS.Scheduling.TargetDate]
        FROM WorkItems
        WHERE [System.TeamProject] = @project
        AND [System.AssignedTo] = '{user_email}'
        AND [System.State] IN ('To Do', 'In Progress', 'New', 'Active')
        ORDER BY [Microsoft.VSTS.Scheduling.TargetDate] ASC
        """
        
        # Ejecutar query WIQL
        wiql_url = f"{base_url}/_apis/wit/wiql?api-version=7.1"
        wiql_response = requests.post(
            wiql_url,
            headers=headers,
            json={'query': wiql_query}
        )
        
        if wiql_response.status_code != 200:
            return []
        
        work_item_refs = wiql_response.json().get('workItems', [])
        
        if not work_item_refs:
            return []
        
        # Obtener detalles de los elementos de trabajo
        work_item_ids = [wi['id'] for wi in work_item_refs[:200]]  # Límite de 200
        ids_str = ','.join(map(str, work_item_ids))
        
        endpoint = f"wit/workitems?ids={ids_str}&api-version=7.1&$expand=all"
        work_items_url = f"{base_url}/_apis/{endpoint}"
        work_items_response = requests.get(work_items_url, headers=headers)
        
        if work_items_response.status_code != 200:
            return []
        
        work_items = work_items_response.json().get('value', [])
        
        # Procesar resultados
        result = []
        for wi in work_items:
            fields = wi.get('fields', {})
            
            # Obtener fecha objetivo (puede estar en diferentes campos)
            target_date = None
            target_date_str = fields.get('Microsoft.VSTS.Scheduling.TargetDate') or \
                            fields.get('System.TargetDate') or \
                            fields.get('Microsoft.VSTS.Common.TargetDate')
            
            if target_date_str:
                try:
                    from datetime import datetime
                    # Parsear fecha objetivo
                    if isinstance(target_date_str, str):
                        # Normalizar formato
                        date_str = target_date_str.replace('Z', '+00:00')
                        if '.' in date_str:
                            # Normalizar milisegundos
                            import re
                            date_str = re.sub(r'\.(\d{1,2})([+-]|Z|$)', 
                                            lambda m: f'.{m.group(1).ljust(3, "0")}{m.group(2) if m.group(2) != "Z" else "+00:00"}', 
                                            date_str)
                        target_date = datetime.fromisoformat(date_str)
                    else:
                        target_date = target_date_str
                except (ValueError, AttributeError):
                    target_date = None
            
            # Determinar org_url y project para la URL
            if project_name:
                org_url = temp_client.org_url
                project_for_url = project_name
            else:
                org_url = self.org_url
                project_for_url = self.project
            
            result.append({
                'id': wi.get('id'),
                'title': fields.get('System.Title', ''),
                'state': fields.get('System.State', ''),
                'target_date': target_date,
                'project': project_name or self.project,
                'work_item_type': fields.get('System.WorkItemType', ''),
                'url': f"{org_url}/{project_for_url}/_workitems/edit/{wi.get('id', '')}"
            })
        
        return result
    
    def get_user_logged_hours(self, user_email: str, target_date: datetime, project_name: Optional[str] = None) -> float:
        """Obtiene las horas registradas por un usuario en una fecha específica
        
        Args:
            user_email: Email del usuario
            target_date: Fecha objetivo
            project_name: Nombre del proyecto (opcional, si no se especifica usa self.project)
        
        Returns:
            Total de horas registradas (suma de CompletedWork de work items del día)
        """
        from datetime import timezone
        import pytz
        from config import Config
        
        # Si se especifica un proyecto, crear cliente temporal para ese proyecto
        if project_name:
            temp_client = AzureDevOpsClient(project_name=project_name)
            base_url = f"{temp_client.org_url}/{project_name}"
            headers = temp_client.headers
        else:
            base_url = self.base_url
            headers = self.headers
        
        # Configurar rango de fechas para el día completo
        tz = Config.get_timezone()
        if target_date.tzinfo is None:
            target_date = tz.localize(target_date)
        else:
            target_date = target_date.astimezone(tz)
        
        start_date = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Obtener work items del usuario que fueron modificados en ese día
        wiql_query = f"""
        SELECT [System.Id], [System.Title], [System.AssignedTo], 
               [System.ChangedDate], [Microsoft.VSTS.Scheduling.CompletedWork]
        FROM WorkItems
        WHERE [System.TeamProject] = @project
        AND [System.AssignedTo] = '{user_email}'
        AND [System.ChangedDate] >= '{start_date.isoformat()}'
        AND [System.ChangedDate] <= '{end_date.isoformat()}'
        """
        
        # Ejecutar query WIQL
        wiql_url = f"{base_url}/_apis/wit/wiql?api-version=7.1"
        wiql_response = requests.post(
            wiql_url,
            headers=headers,
            json={'query': wiql_query}
        )
        
        if wiql_response.status_code != 200:
            # Si falla, usar método alternativo: obtener todas las actividades del usuario
            if project_name:
                temp_client = AzureDevOpsClient(project_name=project_name)
            else:
                temp_client = self
            activities = temp_client.get_user_activities(user_email, start_date, end_date)
            # Estimar horas: 0.5 horas por actividad
            return len(activities) * 0.5
        
        work_item_refs = wiql_response.json().get('workItems', [])
        
        if not work_item_refs:
            # Si no hay work items modificados, usar método alternativo
            if project_name:
                temp_client = AzureDevOpsClient(project_name=project_name)
            else:
                temp_client = self
            activities = temp_client.get_user_activities(user_email, start_date, end_date)
            return len(activities) * 0.5
        
        # Obtener detalles de los work items para obtener CompletedWork
        work_item_ids = [wi['id'] for wi in work_item_refs[:200]]
        ids_str = ','.join(map(str, work_item_ids))
        
        endpoint = f"wit/workitems?ids={ids_str}&api-version=7.1&$expand=all"
        work_items_url = f"{base_url}/_apis/{endpoint}"
        work_items_response = requests.get(work_items_url, headers=headers)
        
        if work_items_response.status_code != 200:
            # Fallback a método alternativo
            if project_name:
                temp_client = AzureDevOpsClient(project_name=project_name)
            else:
                temp_client = self
            activities = temp_client.get_user_activities(user_email, start_date, end_date)
            return len(activities) * 0.5
        
        work_items = work_items_response.json().get('value', [])
        
        # Sumar CompletedWork de todos los work items
        total_hours = 0.0
        for wi in work_items:
            fields = wi.get('fields', {})
            completed_work = fields.get('Microsoft.VSTS.Scheduling.CompletedWork', 0)
            if completed_work:
                # CompletedWork puede estar en horas o en formato de tiempo
                if isinstance(completed_work, (int, float)):
                    total_hours += float(completed_work)
                elif isinstance(completed_work, str):
                    # Intentar parsear formato de tiempo (ej: "2.5h", "2h 30m")
                    try:
                        # Si es solo un número, asumir horas
                        total_hours += float(completed_work)
                    except ValueError:
                        # Si no se puede parsear, ignorar
                        pass
        
        # Si no hay horas registradas en CompletedWork, usar método alternativo
        if total_hours == 0.0:
            if project_name:
                temp_client = AzureDevOpsClient(project_name=project_name)
            else:
                temp_client = self
            activities = temp_client.get_user_activities(user_email, start_date, end_date)
            return len(activities) * 0.5
        
        return total_hours
    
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
        from datetime import timezone
        import pytz
        
        # Asegurar que start_date y end_date tengan zona horaria
        # Si son naive, usar UTC como zona horaria por defecto
        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)
        
        # Obtener elementos de trabajo asignados al usuario
        work_items = self.get_user_work_items(user_email)
        
        activities = []
        for wi in work_items:
            fields = wi.get('fields', {})
            changed_date_str = fields.get('System.ChangedDate', '')
            if changed_date_str:
                # Parsear la fecha - Azure DevOps puede devolver diferentes formatos
                try:
                    # Normalizar el formato: reemplazar Z con +00:00 y arreglar milisegundos
                    date_str = changed_date_str.replace('Z', '+00:00')
                    # Si tiene milisegundos con menos de 3 dígitos, normalizarlos
                    import re
                    # Buscar patrón de milisegundos: .XX o .XXX antes de + o Z
                    date_str = re.sub(r'\.(\d{1,2})([+-]|Z|$)', lambda m: f'.{m.group(1).ljust(3, "0")}{m.group(2) if m.group(2) != "Z" else "+00:00"}', date_str)
                    changed_date = datetime.fromisoformat(date_str)
                except ValueError:
                    # Si falla, intentar con dateutil.parser como respaldo
                    try:
                        from dateutil import parser
                        changed_date = parser.parse(changed_date_str)
                    except ImportError:
                        # Si no hay dateutil, usar un formato más simple
                        # Remover milisegundos completamente si causan problemas
                        date_str = re.sub(r'\.\d+', '', changed_date_str.replace('Z', '+00:00'))
                        changed_date = datetime.fromisoformat(date_str)
                
                # Si changed_date no tiene zona horaria, asumir UTC
                if changed_date.tzinfo is None:
                    changed_date = changed_date.replace(tzinfo=timezone.utc)
                
                if start_date <= changed_date <= end_date:
                    activities.append({
                        'work_item_id': wi.get('id'),
                        'title': fields.get('System.Title', ''),
                        'state': fields.get('System.State', ''),
                        'changed_date': changed_date,
                        'work_item_type': fields.get('System.WorkItemType', ''),
                    })
        
        return activities
