"""
Script CLI para ejecutar seguimiento PM
"""
import argparse
import sys
import logging
from datetime import datetime
from pm_tracker import PMTracker
from config import Config
import pandas as pd
from pathlib import Path

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('pm_tracker.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


def parse_date(date_str: str) -> datetime:
    """Parsea una fecha en formato YYYY-MM-DD"""
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        tz = Config.get_timezone()
        return tz.localize(date_obj)
    except ValueError:
        raise ValueError(f"Formato de fecha inválido: {date_str}. Use YYYY-MM-DD")


def print_summary_table(summary: list):
    """Imprime tabla resumen de alertas"""
    if not summary:
        print("\n✅ No hay alertas. Todos los colaboradores están al día.")
        return
    
    print("\n" + "="*80)
    print("RESUMEN PM - ALERTAS")
    print("="*80)
    
    # Preparar datos para tabla
    table_data = []
    for alert in summary:
        table_data.append({
            'Nombre': alert.get('nombre', 'N/A'),
            'Email': alert.get('email', 'N/A'),
            'Tareas Pendientes': len(alert.get('pending_tasks', [])),
            'Tareas Atrasadas': len(alert.get('overdue_tasks', [])),
            'Horas Esperadas': f"{alert.get('expected_hours', 0):.1f}h",
            'Horas Registradas': f"{alert.get('logged_hours', 0):.1f}h",
            'Horas Faltantes': f"{alert.get('missing_hours', 0):.1f}h",
            'Estado': alert.get('status', 'N/A').upper()
        })
    
    df = pd.DataFrame(table_data)
    print(df.to_string(index=False))
    print("="*80)


def print_messages(messages: dict, summary: list):
    """Imprime mensajes generados"""
    print("\n" + "="*80)
    print("MENSAJES GENERADOS")
    print("="*80)
    
    # Solo mostrar mensajes de quienes tienen alertas
    alert_emails = {alert.get('email') for alert in summary}
    
    for email, message in messages.items():
        if email in alert_emails:
            print(f"\n📧 Para: {email}")
            print("-" * 80)
            print(message)
            print("-" * 80)


def save_report_to_excel(report_data: dict, output_file: str):
    """Guarda reporte completo en Excel"""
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
            date_str = report_data.get('target_date', datetime.now()).strftime('%Y%m%d')
            filepath = reports_dir / f'pm_seguimiento_{date_str}.xlsx'
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        print(f"\n✅ Reporte guardado en: {filepath}")
        return str(filepath)
    except Exception as e:
        print(f"\n❌ Error al guardar reporte: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description='Seguimiento PM - Identifica colaboradores con tareas pendientes/atrasadas o jornada incompleta'
    )
    parser.add_argument(
        '--date',
        type=str,
        help='Fecha objetivo (formato YYYY-MM-DD). Default: hoy',
        default=None
    )
    parser.add_argument(
        '--excel',
        type=str,
        help='Guardar reporte en Excel (especificar ruta o usar default)',
        nargs='?',
        const='',
        default=None
    )
    parser.add_argument(
        '--send-teams',
        action='store_true',
        help='Enviar mensajes a Teams (requiere confirmación)'
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Modo silencioso (solo mostrar alertas)'
    )
    
    args = parser.parse_args()
    
    try:
        # Validar configuración
        Config.validate()
    except ValueError as e:
        print(f"❌ Error de configuración:\n{e}")
        sys.exit(1)
    
    # Parsear fecha
    if args.date:
        try:
            target_date = parse_date(args.date)
        except ValueError as e:
            print(f"❌ {e}")
            sys.exit(1)
    else:
        tz = Config.get_timezone()
        target_date = datetime.now(tz)
    
    print(f"\n🔍 Ejecutando seguimiento PM para fecha: {target_date.strftime('%Y-%m-%d')}")
    print("="*80)
    
    # Ejecutar análisis
    try:
        logger.info("Iniciando creación de PMTracker...")
        tracker = PMTracker()
        logger.info("PMTracker creado exitosamente")
        
        logger.info(f"Iniciando generación de reporte PM para fecha: {target_date.strftime('%Y-%m-%d')}")
        report = tracker.generate_pm_report(target_date)
        logger.info("Reporte PM generado exitosamente")
        
        summary = report.get('summary', [])
        messages = report.get('messages', {})
        
        logger.info(f"Reporte procesado: {len(summary)} alertas encontradas, {len(messages)} mensajes generados")
        
        # Mostrar resumen
        print_summary_table(summary)
        
        # Mostrar mensajes (si no es modo silencioso)
        if not args.quiet:
            print_messages(messages, summary)
        
        # Guardar en Excel si se solicita
        if args.excel is not None:
            excel_path = tracker.save_report_to_excel(report, args.excel if args.excel else None)
            if excel_path:
                print(f"\n✅ Reporte guardado en: {excel_path}")
        
        # Enviar a Teams si se solicita
        if args.send_teams:
            print("\n⚠️  Función de envío a Teams aún no implementada.")
            print("   Los mensajes están listos para copiar y enviar manualmente.")
        
        print(f"\n✅ Análisis completado. {len(summary)} alerta(s) encontrada(s).")
        
    except Exception as e:
        print(f"\n❌ Error durante el análisis: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
