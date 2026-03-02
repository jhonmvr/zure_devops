# Bot Azure DevOps - MVP

Aplicación MVP para crear reportes y notificaciones de Azure DevOps mediante Microsoft Teams.

## Características

- 📊 Generación de reportes de proyectos, trabajadores, historias de usuario y horas trabajadas
- 🔔 Notificaciones automáticas por Teams:
  - Antes de iniciar la jornada laboral
  - Antes de finalizar la jornada laboral
  - Alertas de tareas pendientes
  - Alertas de horas no cumplidas

## Configuración

1. Copia `.env.example` a `.env` y configura las variables:
   ```bash
   cp .env.example .env
   ```

2. Configura las siguientes variables en `.env`:
   - `AZURE_DEVOPS_ORG_URL`: URL de tu organización de Azure DevOps
   - `AZURE_DEVOPS_PAT`: Personal Access Token de Azure DevOps
   - `AZURE_DEVOPS_PROJECTS`: Lista de proyectos separados por comas (ej: `Proyecto1,Proyecto2,Proyecto3`)
     - También puedes usar `AZURE_DEVOPS_PROJECT` para un solo proyecto (compatibilidad)
   - `TEAMS_WEBHOOK_URL`: Webhook URL de Microsoft Teams
   - Horarios de trabajo y zona horaria

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Ejecutar el bot con notificaciones programadas:
```bash
python main.py
```

### Generar reportes manualmente:
```bash
python generate_reports.py
```

## Estructura del Proyecto

- `azure_devops_client.py`: Cliente para interactuar con Azure DevOps API
- `reports_generator.py`: Generador de reportes
- `teams_notifier.py`: Integración con Microsoft Teams
- `scheduler.py`: Programador de notificaciones
- `main.py`: Script principal
- `config.py`: Configuración y utilidades
