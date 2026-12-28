"""
Escritos en Word (.docx) a partir de plantillas.

Las plantillas son documentos Word comunes, guardados en Documentos\\IUSer\\Plantillas Word,
con variables escritas como  /// caratula ///  donde se quiera insertar un dato.
Se editan directamente en Word: membrete, tablas, márgenes, todo se conserva.

El reemplazo respeta el formato del texto (negrita, fuente, tamaño) aunque Word haya
partido la variable en varios pedazos internos, cosa que pasa muy seguido.
Si una variable no tiene dato, queda escrita tal cual para completarla a mano.
"""
import os
import re
import shutil
from datetime import datetime

from docx import Document

import rutas

PATRON_VARIABLE = re.compile(r"///\s*([A-Za-z_][A-Za-z0-9_]*)\s*///")


# ==========================================
# REEMPLAZO DENTRO DEL DOCUMENTO
# ==========================================
def _reemplazar_en_parrafo(parrafo, patron, obtener_valor):
    """Reemplaza cada coincidencia de `patron` en el párrafo, aunque cruce varios 'runs'.
    `obtener_valor(match)` devuelve el texto nuevo, o None para dejarlo como está."""
    cambios = 0
    while True:
        runs = parrafo.runs
        texto = "".join(r.text for r in runs)
        # buscamos de atrás para adelante la primera coincidencia que haya que cambiar
        coincidencias = [m for m in patron.finditer(texto) if obtener_valor(m) is not None]
        if not coincidencias:
            return cambios
        m = coincidencias[-1]
        valor = obtener_valor(m)
        inicio, fin = m.start(), m.end()

        pos = 0
        primero = True
        for run in runs:
            r_ini, r_fin = pos, pos + len(run.text)
            pos = r_fin
            if r_fin <= inicio or r_ini >= fin:
                continue
            t = run.text
            corte_ini = max(inicio, r_ini) - r_ini
            corte_fin = min(fin, r_fin) - r_ini
            if primero:
                # el texto nuevo toma el formato del pedazo donde empieza la variable
                run.text = t[:corte_ini] + valor + t[corte_fin:]
                primero = False
            else:
                run.text = t[:corte_ini] + t[corte_fin:]
        cambios += 1
        # los valores nunca contienen la variable de nuevo, así que el ciclo termina
        if valor and patron.search(valor):
            return cambios


def _todos_los_parrafos(documento):
    """Párrafos del cuerpo, de tablas (incluso anidadas) y de encabezados y pies de página."""
    def de_tablas(tablas):
        for tabla in tablas:
            for fila in tabla.rows:
                for celda in fila.cells:
                    yield from celda.paragraphs
                    yield from de_tablas(celda.tables)

    yield from documento.paragraphs
    yield from de_tablas(documento.tables)
    for seccion in documento.sections:
        for parte in (seccion.header, seccion.footer, seccion.first_page_header,
                      seccion.first_page_footer, seccion.even_page_header, seccion.even_page_footer):
            if parte is not None and not parte.is_linked_to_previous:
                yield from parte.paragraphs
                yield from de_tablas(parte.tables)


def reemplazar_variables(documento, contexto):
    def valor(m):
        v = contexto.get(m.group(1))
        return str(v) if v not in (None, "") else None
    return sum(_reemplazar_en_parrafo(p, PATRON_VARIABLE, valor) for p in _todos_los_parrafos(documento))


def reemplazar_texto(documento, buscado, nuevo):
    """Reemplazo literal (lo usamos para convertir modelos viejos en plantillas)."""
    patron = re.compile(re.escape(buscado))
    return sum(_reemplazar_en_parrafo(p, patron, lambda m: nuevo) for p in _todos_los_parrafos(documento))


def variables_de_plantilla(ruta):
    """Lista las variables que usa una plantilla (para mostrarlas antes de generar)."""
    doc = Document(ruta)
    encontradas = []
    for p in _todos_los_parrafos(doc):
        for m in PATRON_VARIABLE.finditer(p.text):
            if m.group(1) not in encontradas:
                encontradas.append(m.group(1))
    return encontradas


# ==========================================
# PLANTILLAS Y CARPETAS
# ==========================================
def instalar_plantillas_de_fabrica():
    """La primera vez copia los modelos incluidos con el programa. Nunca pisa los del usuario."""
    if not os.path.isdir(rutas.PLANTILLAS_WORD_FABRICA):
        return
    for nombre in os.listdir(rutas.PLANTILLAS_WORD_FABRICA):
        destino = os.path.join(rutas.CARPETA_PLANTILLAS_WORD, nombre)
        if nombre.lower().endswith(".docx") and not os.path.exists(destino):
            shutil.copy2(os.path.join(rutas.PLANTILLAS_WORD_FABRICA, nombre), destino)


def listar_plantillas():
    """Devuelve [(nombre_visible, ruta)] ordenado. Ignora archivos temporales de Word (~$...)."""
    salida = []
    for nombre in os.listdir(rutas.CARPETA_PLANTILLAS_WORD):
        if nombre.lower().endswith(".docx") and not nombre.startswith("~$"):
            salida.append((os.path.splitext(nombre)[0], os.path.join(rutas.CARPETA_PLANTILLAS_WORD, nombre)))
    return sorted(salida, key=lambda x: x[0].lower())


def _limpiar_nombre(texto, largo=70):
    prohibidos = '<>:"/\\|?*'
    limpio = "".join("-" if c in prohibidos else c for c in (texto or "")).strip(" .")
    limpio = re.sub(r"\s+", " ", limpio)
    return limpio[:largo].strip(" .") or "sin titulo"


def carpeta_expediente(id_exp, caratula):
    """Documentos\\IUSer\\Expedientes\\0004 - PROVINCIA DEL NEUQUEN C- ..."""
    prefijo = f"{int(id_exp):04d} - "
    # Si la carátula cambió, reusamos la carpeta que ya tenga ese número
    for existente in os.listdir(rutas.CARPETA_EXPEDIENTES):
        if existente.startswith(prefijo) and os.path.isdir(os.path.join(rutas.CARPETA_EXPEDIENTES, existente)):
            return os.path.join(rutas.CARPETA_EXPEDIENTES, existente)
    ruta = os.path.join(rutas.CARPETA_EXPEDIENTES, prefijo + _limpiar_nombre(caratula, 60))
    os.makedirs(ruta, exist_ok=True)
    return ruta


def generar_escrito(ruta_plantilla, id_exp, caratula, titulo, contexto):
    """Crea el .docx del escrito en la carpeta del expediente. Devuelve (ruta, variables_sin_dato)."""
    carpeta = carpeta_expediente(id_exp, caratula)
    base = f"{datetime.now():%Y-%m-%d} - {_limpiar_nombre(titulo)}"
    destino = os.path.join(carpeta, base + ".docx")
    n = 2
    while os.path.exists(destino):
        destino = os.path.join(carpeta, f"{base} ({n}).docx")
        n += 1

    if ruta_plantilla:
        doc = Document(ruta_plantilla)
        reemplazar_variables(doc, contexto)
    else:
        doc = Document()  # documento en blanco
    doc.core_properties.title = titulo
    if contexto.get("abogado_nombre"):
        doc.core_properties.author = contexto["abogado_nombre"]
    doc.save(destino)

    faltantes = variables_de_plantilla(destino) if ruta_plantilla else []
    return destino, faltantes


# ==========================================
# ADJUNTOS (proveídos escaneados, PDF, imágenes, documental)
# ==========================================
EXTENSIONES_ADJUNTO = "Documentos (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif *.webp *.docx *.doc *.odt *.rtf *.txt *.xlsx *.xls *.csv *.eml *.msg *.mp3 *.ogg *.m4a *.mp4 *.zip);;Todos los archivos (*.*)"


def adjuntar_archivo(id_exp, caratula, ruta_origen, descripcion, fecha_ddmmaaaa=None):
    """Copia el archivo a la carpeta del expediente (el original queda donde estaba).
    Devuelve la ruta de la copia."""
    carpeta = carpeta_expediente(id_exp, caratula)
    if fecha_ddmmaaaa:
        d, m, a = fecha_ddmmaaaa.split("/")
        prefijo = f"{a}-{m}-{d}"
    else:
        prefijo = f"{datetime.now():%Y-%m-%d}"
    extension = os.path.splitext(ruta_origen)[1].lower()
    base = f"{prefijo} - {_limpiar_nombre(descripcion)}"
    destino = os.path.join(carpeta, base + extension)
    n = 2
    while os.path.exists(destino):
        destino = os.path.join(carpeta, f"{base} ({n}){extension}")
        n += 1
    shutil.copy2(ruta_origen, destino)
    return destino


def tipo_de_archivo(ruta):
    ext = os.path.splitext(ruta or "")[1].lower()
    if ext == ".pdf": return "PDF"
    if ext in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"): return "Imagen"
    if ext in (".docx", ".doc", ".odt", ".rtf"): return "Word"
    if ext in (".xlsx", ".xls", ".csv"): return "Planilla"
    if ext in (".mp3", ".ogg", ".m4a", ".mp4"): return "Audio/Video"
    if ext in (".eml", ".msg"): return "Correo"
    return "Archivo"
