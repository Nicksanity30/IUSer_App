"""
Capa de datos de IUSer.

- Toda la creación y actualización de tablas pasa por un sistema de versiones
  (PRAGMA user_version). Cada cambio de estructura es una "migración" numerada
  y se aplica una sola vez, en orden. Así nunca se rompe la base de un cliente
  al actualizar el programa.
- Al iniciar se hace una copia de seguridad automática (se guardan las últimas 15).
- Las operaciones que tocan varias tablas (ej: borrar un expediente) viven acá,
  no en las ventanas, para que todas las pantallas usen la misma lógica.
"""
import os
import sqlite3
import shutil
from datetime import datetime

import rutas

RUTA_DB = rutas.RUTA_DB                  # %APPDATA%\IUSer\iuser_database.db
CARPETA_BACKUPS = rutas.CARPETA_BACKUPS
BACKUPS_A_CONSERVAR = 15

# Versiones anteriores guardaban la base al lado del código. Si existe y todavía no hay
# base nueva, se copia (no se mueve: la original queda como respaldo).
_RUTA_DB_VIEJA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iuser_database.db")
if os.path.exists(_RUTA_DB_VIEJA) and not os.path.exists(RUTA_DB) \
        and os.path.abspath(_RUTA_DB_VIEJA) != os.path.abspath(RUTA_DB):
    shutil.copy2(_RUTA_DB_VIEJA, RUTA_DB)


def conectar():
    conn = sqlite3.connect(RUTA_DB)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# PLANTILLAS DE FÁBRICA
# ==========================================
PLANTILLAS_BASE = [
    ("Mero Trámite / Acompaña Oficio",
     "<p class='ql-align-right'><strong>SEÑOR JUEZ:</strong></p>"
     "<p class='ql-align-justify'>/// abogado_nombre ///, abogado, Mat. /// abogado_matricula ///, "
     "en autos caratulados \"/// caratula ///\" (Expte. N° /// nro_exp ///), manteniendo el domicilio "
     "legal constituido, a V.S. respetuosamente digo:</p>"
     "<p class='ql-align-justify'>Que por la presente vengo a acompañar oficio debidamente diligenciado, "
     "solicitando se agregue a sus antecedentes.</p>"
     "<p class='ql-align-center'><strong>PROVEER DE CONFORMIDAD,</strong></p>"
     "<p class='ql-align-center'><strong>SERÁ JUSTICIA.</strong></p>"),
    ("Solicita Pronto Despacho",
     "<p class='ql-align-right'><strong>SEÑOR JUEZ:</strong></p>"
     "<p class='ql-align-justify'>/// abogado_nombre ///, por la representación invocada en autos "
     "\"/// caratula ///\" (Expte. N° /// nro_exp ///), a V.S. respetuosamente digo:</p>"
     "<p class='ql-align-justify'>Que habiendo transcurrido con creces los plazos procesales legales desde "
     "la última presentación de esta parte sin que se haya dictado resolución, vengo por la presente a "
     "solicitar PRONTO DESPACHO sobre lo peticionado oportunamente.</p>"
     "<p class='ql-align-center'><strong>SERÁ JUSTICIA.</strong></p>"),
    ("Constituye Domicilio Electrónico",
     "<p class='ql-align-right'><strong>SEÑOR JUEZ:</strong></p>"
     "<p class='ql-align-justify'>/// abogado_nombre ///, en autos \"/// caratula ///\" "
     "(Expte. N° /// nro_exp ///), a V.S. respetuosamente digo:</p>"
     "<p class='ql-align-justify'>Que vengo por la presente a constituir domicilio electrónico en la casilla "
     "<strong>/// abogado_email ///</strong>, solicitando se tenga presente para futuras notificaciones.</p>"
     "<p class='ql-align-center'><strong>SERÁ JUSTICIA.</strong></p>"),
]


# ==========================================
# MIGRACIONES (NUNCA modificar una ya publicada: agregar una nueva al final)
# ==========================================
def _existe_columna(conn, tabla, columna):
    return any(c[1] == columna for c in conn.execute(f"PRAGMA table_info({tabla})"))


def _agregar_columna(conn, tabla, columna, definicion):
    if not _existe_columna(conn, tabla, columna):
        conn.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")


def _migracion_1_estructura_inicial(conn):
    """Crea las tablas y repara bases viejas (las que se armaron con los ALTER sueltos)."""
    conn.execute('''CREATE TABLE IF NOT EXISTS expedientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        caratula TEXT, nro_exp TEXT, juzgado TEXT, responsable TEXT,
        act_nom TEXT, act_cuit TEXT, act_dom TEXT, act_loc TEXT, act_tel TEXT, act_mail TEXT,
        dem_nom TEXT, dem_cuit TEXT, dem_dom TEXT, dem_loc TEXT, dem_tel TEXT, dem_mail TEXT,
        monto_reclamo TEXT, fecha_inicio TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS movimientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_exp INTEGER, fecha TEXT, hora TEXT, titulo TEXT, contenido TEXT,
        origen TEXT DEFAULT 'Otros', resaltado INTEGER DEFAULT 0,
        FOREIGN KEY(id_exp) REFERENCES expedientes(id))''')
    conn.execute('''CREATE TABLE IF NOT EXISTS tareas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT, hora TEXT, descripcion TEXT, completada INTEGER DEFAULT 0,
        id_exp INTEGER)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS plantillas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT, contenido TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS usuario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT, matricula TEXT, telefono TEXT, email TEXT,
        domicilio TEXT, usar_membrete INTEGER DEFAULT 1,
        posicion TEXT DEFAULT 'Derecha')''')

    # Columnas que se fueron agregando en versiones anteriores
    _agregar_columna(conn, "movimientos", "origen", "TEXT DEFAULT 'Otros'")
    _agregar_columna(conn, "movimientos", "resaltado", "INTEGER DEFAULT 0")
    _agregar_columna(conn, "tareas", "completada", "INTEGER DEFAULT 0")
    _agregar_columna(conn, "tareas", "id_exp", "INTEGER")
    _agregar_columna(conn, "expedientes", "monto_reclamo", "TEXT")
    _agregar_columna(conn, "expedientes", "fecha_inicio", "TEXT")

    # Unificación del nombre de las plantillas: antes había 'titulo' y 'nombre' mezclados
    _agregar_columna(conn, "plantillas", "nombre", "TEXT")
    if _existe_columna(conn, "plantillas", "titulo"):
        conn.execute("UPDATE plantillas SET nombre = titulo WHERE (nombre IS NULL OR nombre = '') AND titulo IS NOT NULL")

    if conn.execute("SELECT count(*) FROM plantillas").fetchone()[0] == 0:
        conn.executemany("INSERT INTO plantillas (nombre, contenido) VALUES (?, ?)", PLANTILLAS_BASE)

    if conn.execute("SELECT count(*) FROM usuario").fetchone()[0] == 0:
        conn.execute("INSERT INTO usuario (id, nombre, matricula, telefono, email, domicilio, usar_membrete, posicion) "
                     "VALUES (1, '', '', '', '', '', 1, 'Derecha')")

    # Índices para que la grilla y la agenda sigan rápidas con miles de registros
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mov_exp ON movimientos(id_exp)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tareas_fecha ON tareas(fecha)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tareas_exp ON tareas(id_exp)")


def _migracion_2_escritos_word(conn):
    """Los movimientos pueden apuntar a un archivo .docx guardado en la carpeta del expediente."""
    _agregar_columna(conn, "movimientos", "archivo", "TEXT")


MIGRACIONES = [
    _migracion_1_estructura_inicial,
    _migracion_2_escritos_word,
    # _migracion_3_lo_que_sigue,
]


def iniciar_db():
    conn = conectar()
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < len(MIGRACIONES) and os.path.exists(RUTA_DB) and os.path.getsize(RUTA_DB) > 0:
            hacer_backup()  # antes de tocar la estructura, siempre una copia
        for numero, migracion in enumerate(MIGRACIONES, start=1):
            if numero > version:
                migracion(conn)
                conn.execute(f"PRAGMA user_version = {numero}")
                conn.commit()
    finally:
        conn.close()


# ==========================================
# COPIAS DE SEGURIDAD
# ==========================================
def hacer_backup():
    """Copia la base a backups/ con fecha y hora. Devuelve la ruta o None si no había base."""
    if not os.path.exists(RUTA_DB):
        return None
    os.makedirs(CARPETA_BACKUPS, exist_ok=True)
    destino = os.path.join(CARPETA_BACKUPS, f"iuser_{datetime.now():%Y-%m-%d_%H-%M-%S}.db")
    # La API de backup de SQLite copia bien aunque la base esté en uso
    origen = sqlite3.connect(RUTA_DB)
    copia = sqlite3.connect(destino)
    with copia:
        origen.backup(copia)
    copia.close(); origen.close()

    copias = sorted(f for f in os.listdir(CARPETA_BACKUPS) if f.startswith("iuser_") and f.endswith(".db"))
    for vieja in copias[:-BACKUPS_A_CONSERVAR]:
        try: os.remove(os.path.join(CARPETA_BACKUPS, vieja))
        except OSError: pass
    return destino


# ==========================================
# OPERACIONES COMPARTIDAS
# ==========================================
def eliminar_expediente(id_exp):
    """Borra el expediente y sus movimientos. Las tareas de agenda vinculadas se conservan
    pero quedan sin expediente asociado (así no se pierde un vencimiento por error)."""
    conn = conectar()
    try:
        conn.execute("DELETE FROM movimientos WHERE id_exp=?", (id_exp,))
        conn.execute("UPDATE tareas SET id_exp=NULL WHERE id_exp=?", (id_exp,))
        conn.execute("DELETE FROM expedientes WHERE id=?", (id_exp,))
        conn.commit()
    finally:
        conn.close()


def buscar_expedientes(filtro=""):
    conn = conectar()
    try:
        if filtro:
            patron = f"%{filtro}%"
            return conn.execute(
                "SELECT id, nro_exp, caratula FROM expedientes "
                "WHERE caratula LIKE ? OR nro_exp LIKE ? OR act_nom LIKE ? OR dem_nom LIKE ? "
                "ORDER BY id DESC", (patron, patron, patron, patron)).fetchall()
        return conn.execute("SELECT id, nro_exp, caratula FROM expedientes ORDER BY id DESC").fetchall()
    finally:
        conn.close()


def obtener_perfil():
    conn = conectar()
    try:
        fila = conn.execute("SELECT nombre, matricula, telefono, email, domicilio, usar_membrete, posicion "
                            "FROM usuario ORDER BY id LIMIT 1").fetchone()
    finally:
        conn.close()
    claves = ["nombre", "matricula", "telefono", "email", "domicilio", "usar_membrete", "posicion"]
    if not fila:
        return dict.fromkeys(claves, "") | {"usar_membrete": 1, "posicion": "Derecha"}
    return {k: (v if v is not None else "") for k, v in zip(claves, fila)}


def obtener_contexto(id_exp=None):
    """Variables disponibles para las plantillas (HTML y Word): datos del expediente + perfil."""
    ctx = {"fecha_hoy": datetime.now().strftime("%d/%m/%Y")}
    if id_exp:
        conn = conectar()
        try:
            fila = conn.execute(
                "SELECT caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, "
                "dem_nom, dem_cuit, dem_dom, monto_reclamo, fecha_inicio FROM expedientes WHERE id=?",
                (id_exp,)).fetchone()
        finally:
            conn.close()
        if fila:
            claves = ["caratula", "nro_exp", "juzgado", "responsable", "actor", "actor_cuit", "actor_domicilio",
                      "demandado", "demandado_cuit", "demandado_domicilio", "monto_reclamo", "fecha_inicio"]
            ctx.update({k: str(v).strip() for k, v in zip(claves, fila) if v and str(v).strip()})
            # El juzgado se guarda como "LOCALIDAD | FUERO | JUZGADO"; para los escritos
            # conviene tener el nombre del juzgado y la localidad por separado.
            if ctx.get("juzgado"):
                partes = [x.strip() for x in ctx["juzgado"].split("|") if x.strip()]
                ctx["juzgado_nombre"] = partes[-1]
                if len(partes) > 1:
                    ctx["juzgado_localidad"] = partes[0]
    perfil = obtener_perfil()
    for clave in ("nombre", "matricula", "telefono", "email", "domicilio"):
        if perfil.get(clave):
            ctx[f"abogado_{clave}"] = perfil[clave]
    return ctx


def registrar_escrito_word(id_exp, titulo, ruta_archivo, origen="Actor/a"):
    ahora = datetime.now()
    conn = conectar()
    try:
        conn.execute("INSERT INTO movimientos (id_exp, fecha, hora, titulo, contenido, origen, archivo) "
                     "VALUES (?, ?, ?, ?, '', ?, ?)",
                     (id_exp, ahora.strftime("%d/%m/%Y"), ahora.strftime("%H:%M"), titulo, origen, ruta_archivo))
        conn.commit()
    finally:
        conn.close()


iniciar_db()
