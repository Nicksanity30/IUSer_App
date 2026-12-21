import os
import sys
import traceback

# Trabajamos siempre desde la carpeta del programa (rutas de assets/ y de la base)
os.chdir(os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    import base_datos
    import main_window

    try:
        base_datos.hacer_backup()  # copia de seguridad automática en la carpeta backups/
    except Exception as e:
        print(f"Aviso: no se pudo hacer la copia de seguridad: {e}")

    if __name__ == "__main__":
        print("Iniciando aplicación IUSer...")
        app = QApplication(sys.argv)
        
        # Opcional: Establecer el logo a nivel global de la aplicación
        app.setWindowIcon(QIcon("assets/logo.png"))
        
        # Instanciamos la clase de la ventana principal
        window = main_window.MainWindow()
        window.show()
        
        print("Ventana cargada con éxito.")
        sys.exit(app.exec())

except Exception as e:
    print("\n" + "="*40)
    print("¡CRASH DETECTADO!")
    print("="*40)
    traceback.print_exc()
    input("\nPresiona la tecla ENTER para cerrar esta ventana...")
