import sys
import traceback

try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    import main_window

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
