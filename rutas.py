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
os.makedirs(DATOS, exist_ok=True)

# ==========================================
# CONFIGURACIÓN LOCAL DE ESTA PC  (%APPDATA%\IUSer\config.json)
#   carpeta_compartida: carpeta en la red del estudio (ej. \\SERVIDOR\IUSer). Vacío = trabajar solo en esta PC.
#   usuario_id: qué abogado usa esta PC.
# ==========================================
import json

RUTA_CONFIG = os.path.join(DATOS, "config.json")


def leer_config():
    try:
        with open(RUTA_CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def guardar_config(**cambios):
    cfg = leer_config()
    cfg.update(cambios)
    with open(RUTA_CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    return cfg


CONFIG = leer_config()
CARPETA_COMPARTIDA = (CONFIG.get("carpeta_compartida") or "").strip()
# True si hay carpeta de red configurada pero ahora no se puede usar (red caída, servidor apagado)
COMPARTIDA_NO_DISPONIBLE = bool(CARPETA_COMPARTIDA) and not os.path.isdir(CARPETA_COMPARTIDA)
USANDO_COMPARTIDA = bool(CARPETA_COMPARTIDA) and not COMPARTIDA_NO_DISPONIBLE
if os.environ.get("IUSER_FORZAR_LOCAL"):
    USANDO_COMPARTIDA = False

# Base y documentos: en la carpeta del estudio si está configurada; si no, en esta PC
BASE_DATOS = CARPETA_COMPARTIDA if USANDO_COMPARTIDA else DATOS
BASE_DOCUMENTOS = CARPETA_COMPARTIDA if USANDO_COMPARTIDA else DOCUMENTOS

RUTA_DB = os.path.join(BASE_DATOS, "iuser_database.db")
CARPETA_BACKUPS = os.path.join(DATOS, "backups")          # las copias quedan siempre en esta PC
CARPETA_LOGS = os.path.join(DATOS, "logs")
CARPETA_EXPEDIENTES = os.path.join(BASE_DOCUMENTOS, "Expedientes")
CARPETA_PLANTILLAS_WORD = os.path.join(BASE_DOCUMENTOS, "Plantillas Word")
PLANTILLAS_WORD_FABRICA = os.path.join(ASSETS, "plantillas_word")

for _c in (DATOS, CARPETA_BACKUPS, CARPETA_LOGS, CARPETA_EXPEDIENTES, CARPETA_PLANTILLAS_WORD):
    try:
        os.makedirs(_c, exist_ok=True)
    except OSError:
        pass
