import os
import sys
import logging
import traceback
from logging.handlers import RotatingFileHandler

# --- Modo prueba con capturas (lo usa GitHub): datos temporales y sin pantalla ---
if "--captura" in sys.argv:
    import tempfile
    _tmp = tempfile.mkdtemp(prefix="iuser_prueba_")
    os.environ["IUSER_DATOS"] = os.path.join(_tmp, "datos")
    os.environ["IUSER_DOCUMENTOS"] = os.path.join(_tmp, "documentos")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import rutas

# Trabajamos siempre desde la carpeta de recursos del programa (assets/)
os.chdir(rutas.RECURSOS)

VERSION = "0.5 beta"

# ==========================================
# REGISTRO DE ERRORES
# Todo queda en %APPDATA%\IUSer\logs\iuser.log (máx. 3 archivos de 1 MB).
# Si un colega tiene un problema, que te mande ese archivo.
# ==========================================
RUTA_LOG = os.path.join(rutas.CARPETA_LOGS, "iuser.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    handlers=[RotatingFileHandler(RUTA_LOG, maxBytes=1_000_000, backupCount=3, encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger("iuser")


def _mostrar_error(titulo, detalle):
    """Muestra el error en una ventana (en el .exe no hay consola donde leerlo)."""
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        caja = QMessageBox()
        caja.setIcon(QMessageBox.Icon.Critical)
        caja.setWindowTitle(titulo)
        caja.setText("Ocurrió un error inesperado. El detalle quedó guardado en:\n" + RUTA_LOG)
        caja.setDetailedText(detalle)
        caja.exec()
    except Exception:
        print(detalle)


def _excepcion_no_capturada(tipo, valor, tb):
    detalle = "".join(traceback.format_exception(tipo, valor, tb))
    log.error("Error no capturado:\n%s", detalle)
    _mostrar_error("IUSer - Error", detalle)


# Cualquier error que no se haya atajado en una ventana queda registrado y avisa,
# en lugar de cerrar el programa en silencio.
sys.excepthook = _excepcion_no_capturada


def main():
    log.info("Iniciando IUSer %s | datos: %s | documentos: %s", VERSION, rutas.DATOS, rutas.DOCUMENTOS)
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    import base_datos
    import main_window

    try:
        base_datos.hacer_backup()  # copia de seguridad automática en %APPDATA%\IUSer\backups
    except Exception:
        log.exception("No se pudo hacer la copia de seguridad")

    app = QApplication(sys.argv)
    import estilos
    estilos.aplicar(app)  # paleta C y hoja de estilos global
    app.setApplicationName("IUSer")
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(os.path.join(rutas.ASSETS, "logo.png")))

    window = main_window.MainWindow()
    window.show()
    log.info("Ventana principal cargada")
    sys.exit(app.exec())


if __name__ == "__main__":
    if "--captura" in sys.argv:
        i = sys.argv.index("--captura")
        destino = sys.argv[i + 1] if len(sys.argv) > i + 1 else "capturas"
        import capturas
        sys.exit(capturas.ejecutar(os.path.abspath(destino)))
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        detalle = traceback.format_exc()
        log.critical("Fallo al iniciar:\n%s", detalle)
        _mostrar_error("IUSer - No se pudo iniciar", detalle)
