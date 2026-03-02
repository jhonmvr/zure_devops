"""
Script para generar reportes manualmente
"""
import sys
from config import Config
from reports_generator import ReportsGenerator

def main():
    """Función principal"""
    print("=" * 60)
    print("📊 Generador de Reportes - Azure DevOps")
    print("=" * 60)
    
    # Validar configuración
    try:
        Config.validate()
        print("✅ Configuración validada correctamente")
    except ValueError as e:
        print(f"❌ Error de configuración:\n{e}")
        print("\nPor favor, configura las variables de entorno en el archivo .env")
        sys.exit(1)
    
    generator = ReportsGenerator()
    
    print("\nOpciones disponibles:")
    print("1. Generar todos los reportes")
    print("2. Reporte de todos los proyectos configurados")
    print("3. Reporte completo de colaboradores (todos los proyectos)")
    print("4. Resumen multi-proyecto")
    print("5. Reporte de miembros del equipo (proyecto actual)")
    print("6. Reporte de elementos de trabajo")
    print("7. Reporte resumen diario")
    print("8. Salir")
    
    choice = input("\nSelecciona una opción (1-8): ").strip()
    
    try:
        if choice == "1":
            print("\n📊 Generando todos los reportes...")
            reports = generator.generate_all_reports()
            print("\n✅ Reportes generados:")
            for report_type, filepath in reports.items():
                print(f"   - {report_type}: {filepath}")
        
        elif choice == "2":
            print("\n📊 Generando reporte de todos los proyectos configurados...")
            filepath = generator.generate_all_projects_report()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "3":
            print("\n📊 Generando reporte completo de colaboradores...")
            filepath = generator.generate_collaborators_report()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "4":
            print("\n📊 Generando resumen multi-proyecto...")
            filepath = generator.generate_cross_project_summary()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "5":
            print("\n📊 Generando reporte de miembros del equipo...")
            filepath = generator.generate_team_members_report()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "6":
            print("\n📊 Generando reporte de elementos de trabajo...")
            filepath = generator.generate_work_items_report()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "7":
            print("\n📊 Generando reporte resumen diario...")
            filepath = generator.generate_daily_summary_report()
            print(f"✅ Reporte generado: {filepath}")
        
        elif choice == "8":
            print("👋 ¡Hasta luego!")
            sys.exit(0)
        
        else:
            print("❌ Opción no válida")
            sys.exit(1)
    
    except Exception as e:
        print(f"❌ Error generando reporte: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
