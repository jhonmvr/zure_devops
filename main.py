"""
Script principal del bot de Azure DevOps
"""
import sys
from config import Config
from scheduler import NotificationScheduler
from teams_notifier import TeamsNotifier
from reports_generator import ReportsGenerator
from pm_tracker import PMTracker
from datetime import datetime

def main():
    """Función principal"""
    print("=" * 60)
    print("🤖 Bot Azure DevOps - MVP")
    print("=" * 60)
    
    # Validar configuración
    try:
        Config.validate()
        print("✅ Configuración validada correctamente")
    except ValueError as e:
        print(f"❌ Error de configuración:\n{e}")
        print("\nPor favor, configura las variables de entorno en el archivo .env")
        sys.exit(1)
    
    # Mostrar menú
    print("\nOpciones disponibles:")
    print("1. Iniciar bot con notificaciones programadas")
    print("2. Enviar notificación de prueba")
    print("3. Generar reportes")
    print("4. Enviar notificación matutina ahora")
    print("5. Enviar notificación vespertina ahora")
    print("6. Seguimiento PM")
    print("7. Salir")
    
    choice = input("\nSelecciona una opción (1-7): ").strip()
    
    if choice == "1":
        # Iniciar scheduler
        scheduler = NotificationScheduler()
        scheduler.run_forever()
    
    elif choice == "2":
        # Notificación de prueba
        notifier = TeamsNotifier()
        success = notifier.send_message(
            "🧪 Prueba de Notificación",
            "Esta es una notificación de prueba del bot de Azure DevOps.",
            "0078D4"
        )
        if success:
            print("✅ Notificación enviada correctamente")
        else:
            print("❌ Error al enviar notificación")
    
    elif choice == "3":
        # Generar reportes
        print("\n📊 Generando reportes...")
        generator = ReportsGenerator()
        reports = generator.generate_all_reports()
        
        print("\n✅ Reportes generados:")
        for report_type, filepath in reports.items():
            print(f"   - {report_type}: {filepath}")
    
    elif choice == "4":
        # Notificación matutina
        notifier = TeamsNotifier()
        success = notifier.send_morning_notification()
        if success:
            print("✅ Notificación matutina enviada")
        else:
            print("❌ Error al enviar notificación")
    
    elif choice == "5":
        # Notificación vespertina
        notifier = TeamsNotifier()
        success = notifier.send_evening_notification()
        if success:
            print("✅ Notificación vespertina enviada")
        else:
            print("❌ Error al enviar notificación")
    
    elif choice == "6":
        # Seguimiento PM
        print("\n📊 Seguimiento PM")
        print("-" * 60)
        
        # Solicitar fecha (opcional)
        date_input = input("Fecha objetivo (YYYY-MM-DD) o Enter para hoy: ").strip()
        
        try:
            if date_input:
                from datetime import datetime
                target_date = datetime.strptime(date_input, '%Y-%m-%d')
                tz = Config.get_timezone()
                target_date = tz.localize(target_date)
            else:
                tz = Config.get_timezone()
                target_date = datetime.now(tz)
            
            print(f"\n🔍 Analizando para fecha: {target_date.strftime('%Y-%m-%d')}...")
            
            tracker = PMTracker()
            report = tracker.generate_pm_report(target_date)
            
            summary = report.get('summary', [])
            messages = report.get('messages', {})
            
            # Mostrar resumen
            print("\n" + "="*80)
            print("RESUMEN PM - ALERTAS")
            print("="*80)
            
            if not summary:
                print("✅ No hay alertas. Todos los colaboradores están al día.")
            else:
                import pandas as pd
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
                
                # Mostrar mensajes
                print("\n" + "="*80)
                print("MENSAJES GENERADOS")
                print("="*80)
                
                alert_emails = {alert.get('email') for alert in summary}
                for email, message in messages.items():
                    if email in alert_emails:
                        print(f"\n📧 Para: {email}")
                        print("-" * 80)
                        print(message)
                        print("-" * 80)
                
                # Opción para guardar reporte
                save_report = input("\n¿Guardar reporte en Excel? (s/n): ").strip().lower()
                if save_report == 's':
                    from pathlib import Path
                    reports_dir = Path('reports')
                    reports_dir.mkdir(exist_ok=True)
                    date_str = target_date.strftime('%Y%m%d')
                    filepath = reports_dir / f'pm_seguimiento_{date_str}.xlsx'
                    
                    excel_data = []
                    for data in report.get('report_data', []):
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
                    
                    df_report = pd.DataFrame(excel_data)
                    df_report.to_excel(filepath, index=False, engine='openpyxl')
                    print(f"✅ Reporte guardado en: {filepath}")
            
            print(f"\n✅ Análisis completado. {len(summary)} alerta(s) encontrada(s).")
            
        except ValueError as e:
            print(f"❌ Error: {e}")
        except Exception as e:
            print(f"❌ Error durante el análisis: {e}")
            import traceback
            traceback.print_exc()
    
    elif choice == "7":
        print("👋 ¡Hasta luego!")
        sys.exit(0)
    
    else:
        print("❌ Opción no válida")
        sys.exit(1)

if __name__ == "__main__":
    main()
