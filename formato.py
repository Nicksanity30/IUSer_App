"""Formas de mostrar los datos en pantalla, sin cambiar lo guardado.

La carátula se guarda como la cargó el usuario (en los escritos sale así),
pero en listados y tarjetas se muestra en minúsculas con mayúscula inicial,
que se lee mucho mejor: "Gómez, Ana c/ Patagonia Seguros S.A. s/ daños y perjuicios".
"""
import re

import rutas

SIGLAS = {"SA", "S.A.", "SRL", "S.R.L.", "SAS", "S.A.S.", "SAU", "S.A.U.", "SCA", "SE", "S.E.", "UTE",
          "ART", "IPVU", "ISSN", "EPAS", "EPEN", "AFIP", "ANSES", "ARCA", "YPF", "DPR", "CALF", "BPN",
          "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII"}
MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y", "e", "en", "por", "para", "con", "a", "o", "u"}


_preferencia = None


def caratulas_en_mayusculas():
    global _preferencia
    if _preferencia is None:
        _preferencia = bool(rutas.leer_config().get("caratulas_mayusculas", False))
    return _preferencia


def olvidar_preferencia():
    global _preferencia
    _preferencia = None


ARTICULOS = {"la", "las", "los", "el"}


def _palabra(p, primera, anterior=""):
    limpia = p.strip(",;:()")
    if limpia.upper() in SIGLAS or re.fullmatch(r"[A-Z]\.(?:[A-Z]\.)+", limpia.upper()):
        return p.upper()
    if any(ch.isdigit() for ch in p):
        return p.upper() if re.fullmatch(r"[\dA-Za-z/.\-°º]+", p) else p
    baja = p.lower()
    if not primera and baja in MINUSCULAS:
        # "de la Fuente" va en minúscula; "ART La Segunda" no
        if baja not in ARTICULOS or anterior.lower() in ("de", "del", "y"):
            return baja
    # Mayúscula en cada parte de "Pérez-Gómez" o "O'Neill"
    return re.sub(r"(^|[-'(])(\w)", lambda m: m.group(1) + m.group(2).upper(), baja)


def _nombres(texto):
    palabras = texto.split()
    return " ".join(_palabra(p, i == 0, palabras[i - 1] if i else "") for i, p in enumerate(palabras))


def caratula(texto):
    """Carátula legible para pantalla. Si el usuario prefiere mayúsculas, la deja como está."""
    texto = (texto or "").strip()
    if not texto or caratulas_en_mayusculas():
        return texto
    if texto != texto.upper():
        return texto          # ya la cargaron en minúsculas: se respeta
    partes = re.split(r"\s+(S/|C/)\s*", texto, flags=re.IGNORECASE)
    salida, modo = [], "nombres"
    for trozo in partes:
        sep = trozo.upper()
        if sep in ("C/", "S/"):
            salida.append(sep.lower())
            modo = "objeto" if sep == "S/" else "nombres"
            continue
        if modo == "objeto":
            obj = trozo.lower()
            # Las siglas siguen en mayúscula dentro del objeto (ART, IPVU...)
            obj = " ".join(p.upper() if p.upper().strip(",.;") in SIGLAS else p for p in obj.split())
            salida.append(obj)
        else:
            salida.append(_nombres(trozo))
    return " ".join(s for s in salida if s)


_FUEROS = [
    ("EJECUTIV", "Ejecutivos"), ("LABORAL", "Laboral"), ("FAMILIA", "Familia"),
    ("CONCURSO", "Concursos"), ("QUIEBRA", "Concursos"), ("SUCESION", "Sucesiones"),
    ("CONTENCIOSO", "Contencioso"), ("PENAL", "Penal"), ("GARANT", "Garantías"),
    ("PAZ", "Paz"), ("CÁMARA", "Cámara"), ("CAMARA", "Cámara"), ("TRIBUNAL SUPERIOR", "TSJ"),
    ("CIVIL", "Civil"), ("MULTIFUERO", "Multifuero"), ("DEFENSOR", "Defensoría"), ("FISCAL", "Fiscalía"),
]


def juzgado(texto):
    """Nombre corto del organismo: 'JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 2' → 'Civil N° 2'."""
    texto = (texto or "").split("|")[-1].strip()
    if not texto:
        return ""
    mayus = texto.upper().replace("Ó", "O").replace("Í", "I")
    num = re.search(r"N\s*[°º]?\s*(\d+)", texto.upper())
    numero = f" N° {num.group(1)}" if num else ""
    previo = "Of. Judicial " if mayus.startswith("OFICINA JUDICIAL") else ""
    for clave, corto in _FUEROS:
        if clave.replace("Ó", "O") in mayus:
            return previo + corto + numero
    corto = _nombres(texto.lower())
    return corto if len(corto) <= 34 else corto[:32].rstrip() + "…"
