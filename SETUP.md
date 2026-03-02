# Guía de Configuración

## Pasos para Configurar el Bot

### 1. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 2. Configurar Azure DevOps

1. **Crear un Personal Access Token (PAT)**:
   - Ve a Azure DevOps → User Settings → Personal Access Tokens
   - Crea un nuevo token con los siguientes permisos:
     - **Work Items**: Read
     - **Projects and Teams**: Read
     - **Code**: Read (opcional, si necesitas información de código)

2. **Obtener la URL de tu organización**:
   - **Opción 1 (Recomendada)**: Solo la URL de la organización
     - Formato: `https://dev.azure.com/{tu-organizacion}` o `https://{tu-organizacion}.visualstudio.com`
     - Ejemplo: `https://dev.azure.com/mi-empresa` o `https://lagcloud.visualstudio.com`
   - **Opción 2**: URL completa con proyecto (el código extraerá automáticamente)
     - Formato: `https://dev.azure.com/{tu-organizacion}/{proyecto}` o `https://{tu-organizacion}.visualstudio.com/{proyecto}`
     - Ejemplo: `https://lagcloud.visualstudio.com/Control%20de%20Cambios%20y%20Errores`

3. **Configuración de proyectos (OPCIONAL)**:
   - **Opción A (Recomendada)**: Dejar `AZURE_DEVOPS_PROJECTS` vacío - el bot obtendrá automáticamente todos los proyectos de la organización
   - **Opción B**: Configurar proyectos específicos separados por comas: `AZURE_DEVOPS_PROJECTS=Proyecto1,Proyecto2,Proyecto3`
   - Si no configuras proyectos, el bot trabajará con TODOS los proyectos de la organización automáticamente

### 3. Configurar Microsoft Teams

1. **Crear un Webhook en Teams**:
   - Abre el canal de Teams donde quieres recibir las notificaciones
   - Ve a Configuración del canal → Conectores
   - Busca "Incoming Webhook" y configúralo
   - Copia la URL del webhook generada

### 4. Configurar Variables de Entorno

1. Copia el archivo `env.example.txt` a `.env`:
   ```bash
   cp env.example.txt .env
   ```

2. Edita el archivo `.env` con tus valores:
   ```env
   # Azure DevOps Configuration
   AZURE_DEVOPS_ORG_URL=https://lagcloud.visualstudio.com
   AZURE_DEVOPS_PAT=tu-personal-access-token
   
   # Proyectos (OPCIONAL - si no se configura, se obtienen automáticamente todos)
   # AZURE_DEVOPS_PROJECTS=Control de Cambios y Errores,Proyecto 2,Proyecto 3
   
   # O un solo proyecto (compatibilidad con versión anterior)
   # AZURE_DEVOPS_PROJECT=Control de Cambios y Errores
   
   # Si no configuras proyectos, el bot trabajará con TODOS los proyectos de la organización
   
   # Microsoft Teams
   TEAMS_WEBHOOK_URL=https://outlook.office.com/webhook/tu-webhook-url
   
   # Ajusta los horarios según tu zona horaria
   WORK_START_HOUR=9
   WORK_START_MINUTE=0
   WORK_END_HOUR=18
   WORK_END_MINUTE=0
   WORK_TIMEZONE=America/Mexico_City
   ```

### 5. Probar la Configuración

Ejecuta el script principal:
```bash
python main.py
```

Selecciona la opción 2 para enviar una notificación de prueba.

## Uso

### Ejecutar el Bot con Notificaciones Programadas

```bash
python main.py
# Selecciona opción 1
```

El bot enviará notificaciones automáticamente:
- **Antes de iniciar la jornada** (configurado en `NOTIFICATION_BEFORE_START_MINUTES`)
- **Antes de finalizar la jornada** (configurado en `NOTIFICATION_BEFORE_END_MINUTES`)

### Generar Reportes Manualmente

```bash
python generate_reports.py
```

Los reportes se guardarán en la carpeta `reports/` en formato Excel (.xlsx).

## Notificaciones

El bot envía los siguientes tipos de notificaciones:

1. **Notificación Matutina**: 
   - Se envía antes de iniciar la jornada
   - Muestra tareas pendientes del día

2. **Notificación Vespertina**:
   - Se envía antes de finalizar la jornada
   - Muestra tareas pendientes
   - Alerta sobre horas de trabajo no cumplidas

3. **Notificaciones de Tareas Pendientes**:
   - Se pueden enviar manualmente
   - Muestran todas las tareas activas asignadas

4. **Notificaciones de Horas de Trabajo**:
   - Alertan cuando un usuario no ha cumplido las horas mínimas

## Colección de Postman

Se incluye una colección de Postman (`postman_collection.json`) para probar manualmente todos los endpoints de Azure DevOps:

1. **Importar la colección en Postman**:
   - Abre Postman
   - Click en "Import"
   - Selecciona el archivo `postman_collection.json`

2. **Configurar variables de entorno en Postman**:
   - Ve a la colección → Variables
   - Actualiza:
     - `ORG_URL`: Tu URL de organización
     - `PROJECT_NAME`: Nombre de un proyecto (para pruebas)
     - `PROJECT_ID`: ID del proyecto (obtenerlo de "Obtener todos los proyectos")
     - `PAT`: Tu Personal Access Token
     - `USER_EMAIL`: Email de un usuario para pruebas

3. **Endpoints disponibles**:
   - **Proyectos**: Obtener todos los proyectos, obtener proyecto por ID
   - **Equipos y Miembros**: Obtener equipos, obtener miembros de equipos
   - **Identidades**: Obtener todos los usuarios de la organización
   - **Work Items**: Queries WIQL, obtener detalles de work items

## Solución de Problemas

### Error: "AZURE_DEVOPS_ORG_URL no está configurado"
- Verifica que el archivo `.env` existe y contiene todas las variables necesarias

### Error: "401 Unauthorized"
- Verifica que tu PAT (Personal Access Token) es válido y tiene los permisos correctos
- Asegúrate de que el token no haya expirado

### Error: "404 Not Found"
- Verifica que la URL de la organización y el nombre del proyecto son correctos
- El nombre del proyecto debe coincidir exactamente con el nombre en Azure DevOps

### Las notificaciones no se envían a Teams
- Verifica que la URL del webhook es correcta
- Prueba enviar una notificación manualmente (opción 2 en main.py)
- Verifica que el webhook no haya sido deshabilitado en Teams
