"""
Dónde vive cada cosa en la computadora del usuario.

- RECURSOS: archivos del programa (assets/, plantillas de fábrica). Solo lectura.
  Instalado, esto queda en "Archivos de programa", donde Windows NO deja escribir.
- DATOS: base de datos, backups y logs  ->  %APPDATA%\\IUSer  (oculto, propio del usuario)
- DOCUMENTOS: lo que el abogado ve y abre a mano  ->  Documentos\\IUSer
      Expedientes\\  (una carpeta por expediente con sus escritos Word)
      Plantillas Word\\  (modelos editables desde Word)

Para pruebas se pueden cambiar con las variables de entorno IUSER_DATOS e IUSER_DOCUMENTOS.
"""
import os
import sys

# Carpeta del programa (con PyInstaller, los recursos se descomprimen en sys._MEIPASS)
RECURSOS = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(RECURSOS, "assets")


def _carpeta_documentos():
    """Carpeta 'Documentos' real del usuario (respeta si OneDrive la movió)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            from uuid import UUID

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

            u = UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7")  # FOLDERID_Documents
            guid = GUID(u.fields[0], u.fields[1], u.fields[2], (ctypes.c_ubyte * 8)(*u.bytes[8:]))
            ruta = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(ruta)) == 0:
                resultado = ruta.value
                ctypes.windll.ole32.CoTaskMemFree(ruta)
                if resultado:
                    return resultado
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def _carpeta_datos():
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return os.path.join(os.environ["APPDATA"], "IUSer")
    return os.path.join(os.path.expanduser("~"), ".local", "share", "IUSer")


DATOS = os.environ.get("IUSER_DATOS") or _carpeta_datos()
DOCUMENTOS = os.environ.get("IUSER_DOCUMENTOS") or os.path.join(_carpeta_documentos(), "IUSer")

RUTA_DB = os.path.join(DATOS, "iuser_database.db")
CARPETA_BACKUPS = os.path.join(DATOS, "backups")
CARPETA_LOGS = os.path.join(DATOS, "logs")
CARPETA_EXPEDIENTES = os.path.join(DOCUMENTOS, "Expedientes")
CARPETA_PLANTILLAS_WORD = os.path.join(DOCUMENTOS, "Plantillas Word")
PLANTILLAS_WORD_FABRICA = os.path.join(ASSETS, "plantillas_word")

for _c in (DATOS, CARPETA_BACKUPS, CARPETA_LOGS, CARPETA_EXPEDIENTES, CARPETA_PLANTILLAS_WORD):
    os.makedirs(_c, exist_ok=True)
