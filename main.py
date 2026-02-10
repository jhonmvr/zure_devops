"""
Script principal del bot de Azure DevOps
"""
import sys
from config import Config
from scheduler import NotificationScheduler
from teams_notifier import TeamsNotifier
from reports_generator import ReportsGenerator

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
    print("6. Salir")
    
    choice = input("\nSelecciona una opción (1-6): ").strip()
    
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
        print("👋 ¡Hasta luego!")
        sys.exit(0)
    
    else:
        print("❌ Opción no válida")
        sys.exit(1)

if __name__ == "__main__":
    main()
