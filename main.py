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
    # Pantalla virtual de 1440x900 (la predeterminada mide 800 px y aprieta todo)
    _conf = os.path.join(_tmp, "pantalla.json")
    with open(_conf, "w", encoding="utf-8") as _f:
        _f.write('{"screens": [{"name": "virtual", "x": 0, "y": 0, "width": 1440, "height": 900, '
                 '"logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}')
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen:configfile=" + _conf.replace("\\", "/"))

import rutas

# Trabajamos siempre desde la carpeta de recursos del programa (assets/)
os.chdir(rutas.RECURSOS)

VERSION = "0.6 beta"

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


def _verificar_carpeta_compartida(app):
    """Si la carpeta del estudio en la red no responde, preguntar antes de seguir.
    Devuelve True para continuar. Trabajar 'en esta PC' usa la base local (separada de la del estudio)."""
    from PyQt6.QtWidgets import QMessageBox
    while rutas.COMPARTIDA_NO_DISPONIBLE:
        caja = QMessageBox()
        caja.setIcon(QMessageBox.Icon.Warning)
        caja.setWindowTitle("Carpeta del estudio no disponible")
        caja.setText(f"No se puede acceder a la carpeta compartida del estudio:\n{rutas.CARPETA_COMPARTIDA}\n\n"
                     "Revisá que la computadora o servidor donde está esté encendido y conectado a la red.")
        caja.setInformativeText("Si trabajás en esta PC, vas a ver solo los datos guardados localmente: "
                                "lo que cargues no va a aparecer en la base del estudio.")
        reintentar = caja.addButton("Reintentar", QMessageBox.ButtonRole.AcceptRole)
        local = caja.addButton("Trabajar en esta PC", QMessageBox.ButtonRole.DestructiveRole)
        caja.addButton("Salir", QMessageBox.ButtonRole.RejectRole)
        caja.exec()
        if caja.clickedButton() == reintentar:
            if os.path.isdir(rutas.CARPETA_COMPARTIDA):
                # la red volvió: reiniciamos para que todo apunte a la carpeta del estudio
                os.execv(sys.executable, [sys.executable] + sys.argv)
            continue
        if caja.clickedButton() == local:
            return True
        return False
    return True


def main():
    log.info("Iniciando IUSer %s | datos: %s | base: %s | compartida: %s", VERSION, rutas.DATOS, rutas.RUTA_DB,
             rutas.USANDO_COMPARTIDA)
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    from PyQt6 import QtWebEngineWidgets  # noqa: F401  (tiene que cargarse antes que QApplication)
    import estilos

    app = QApplication(sys.argv)
    estilos.aplicar(app)
    app.setApplicationName("IUSer")
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(os.path.join(rutas.ASSETS, "logo.png")))

    if not _verificar_carpeta_compartida(app):
        return 0

    import base_datos
    try:
        base_datos.hacer_backup()  # copia de seguridad automática en %APPDATA%\IUSer\backups
    except Exception:
        log.exception("No se pudo hacer la copia de seguridad")

    import dialogo_usuarios
    if not dialogo_usuarios.asegurar_usuario():
        return 0

    import main_window
    window = main_window.MainWindow()
    window.show()
    log.info("Ventana principal cargada")
    return app.exec()


if __name__ == "__main__":
    if "--captura" in sys.argv:
        i = sys.argv.index("--captura")
        destino = sys.argv[i + 1] if len(sys.argv) > i + 1 else "capturas"
        import capturas
        sys.exit(capturas.ejecutar(os.path.abspath(destino)))
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        detalle = traceback.format_exc()
        log.critical("Fallo al iniciar:\n%s", detalle)
        _mostrar_error("IUSer - No se pudo iniciar", detalle)
