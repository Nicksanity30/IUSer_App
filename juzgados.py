"""
Organismos judiciales de Neuquén precargados (juzgados, cámaras, oficinas judiciales,
defensorías, registros), con domicilio, teléfono y correo.

Origen de los datos: Guía Judicial oficial del Poder Judicial de Neuquén (assets/juzgados.json).
Si el usuario necesita corregir o agregar algo, se copia el archivo a
%APPDATA%\\IUSer\\juzgados.json y ese pasa a tener prioridad (no se pisa al actualizar IUSer).
"""
import json
import os

import rutas

ARCHIVO_FABRICA = os.path.join(rutas.ASSETS, "juzgados.json")
ARCHIVO_USUARIO = os.path.join(rutas.DATOS, "juzgados.json")
OTRO = "OTRO (Completar manualmente)"

_cache = None


def _cargar():
    global _cache
    if _cache is None:
        ruta = ARCHIVO_USUARIO if os.path.exists(ARCHIVO_USUARIO) else ARCHIVO_FABRICA
        try:
            with open(ruta, encoding="utf-8") as f:
                _cache = json.load(f)
        except (OSError, ValueError):
            _cache = {"fuente": "", "organismos": []}
    return _cache


def fuente():
    return _cargar().get("fuente", "")


def organismos():
    return _cargar().get("organismos", [])


def estructura():
    """{LOCALIDAD: {FUERO: [nombres]}} para los combos de la ficha del expediente."""
    salida = {}
    for o in organismos():
        salida.setdefault(o["localidad"], {}).setdefault(o["fuero"], []).append(o["nombre"])
    salida[OTRO] = {}
    return salida


def buscar(nombre, localidad=None):
    """Datos de contacto de un organismo por su nombre (y localidad, si se conoce)."""
    if not nombre:
        return None
    nombre = nombre.strip().upper()
    candidatos = [o for o in organismos() if o["nombre"].upper() == nombre]
    if localidad:
        por_localidad = [o for o in candidatos if o["localidad"].upper() == localidad.strip().upper()]
        candidatos = por_localidad or candidatos
    return candidatos[0] if candidatos else None


def editar_copia_usuario():
    """Crea (si no existe) la copia editable del usuario y devuelve su ruta."""
    if not os.path.exists(ARCHIVO_USUARIO):
        with open(ARCHIVO_FABRICA, encoding="utf-8") as f:
            datos = json.load(f)
        with open(ARCHIVO_USUARIO, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
    return ARCHIVO_USUARIO
