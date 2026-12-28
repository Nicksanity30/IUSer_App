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
if not rutas.USANDO_COMPARTIDA and os.path.exists(_RUTA_DB_VIEJA) and not os.path.exists(RUTA_DB) \
        and os.path.abspath(_RUTA_DB_VIEJA) != os.path.abspath(RUTA_DB):
    shutil.copy2(_RUTA_DB_VIEJA, RUTA_DB)


def conectar():
    # timeout: si otro abogado del estudio está guardando en la base compartida, esperamos
    # hasta 20 s en lugar de fallar. journal DELETE (no WAL): WAL no funciona en carpetas de red.
    conn = sqlite3.connect(RUTA_DB, timeout=20)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 20000")
    if rutas.USANDO_COMPARTIDA:
        conn.execute("PRAGMA journal_mode = DELETE")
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


def _migracion_3_tipos_de_movimiento(conn):
    """Cada movimiento tiene un tipo: escrito (editor interno), word, nota o adjunto."""
    _agregar_columna(conn, "movimientos", "tipo", "TEXT")
    conn.execute("UPDATE movimientos SET tipo='word' WHERE tipo IS NULL AND archivo IS NOT NULL AND archivo <> ''")
    conn.execute("UPDATE movimientos SET tipo='escrito' WHERE tipo IS NULL")


def _migracion_4_estado_expediente(conn):
    """Estado procesal del expediente y un 'próximo paso' escrito por el abogado."""
    _agregar_columna(conn, "expedientes", "estado", "TEXT DEFAULT 'En trámite'")
    _agregar_columna(conn, "expedientes", "proximo_paso", "TEXT")
    conn.execute("UPDATE expedientes SET estado='En trámite' WHERE estado IS NULL OR estado=''")


def _migracion_5_estudio_listados_partes(conn):
    """Versión 0.6: usuarios y estudio, etiquetas, listados guardados, historial de consultas,
    partes con sus representantes, liquidaciones, objeto del juicio y a quién representamos."""
    conn.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL, matricula TEXT, telefono TEXT, email TEXT, domicilio TEXT,
        domicilio_electronico TEXT, mensaje_bienvenida TEXT,
        usar_membrete INTEGER DEFAULT 1, posicion TEXT DEFAULT 'Derecha', activo INTEGER DEFAULT 1)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS estudio (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        nombre TEXT, domicilio TEXT, telefono TEXT, email TEXT, cuit TEXT, sitio TEXT)''')
    conn.execute("INSERT OR IGNORE INTO estudio (id, nombre) VALUES (1, '')")
    # El perfil único de versiones anteriores pasa a ser el primer usuario
    if conn.execute("SELECT count(*) FROM usuarios").fetchone()[0] == 0:
        viejo = conn.execute("SELECT nombre, matricula, telefono, email, domicilio, usar_membrete, posicion "
                             "FROM usuario ORDER BY id LIMIT 1").fetchone()
        if viejo and (viejo[0] or "").strip():
            conn.execute("INSERT INTO usuarios (nombre, matricula, telefono, email, domicilio, usar_membrete, posicion) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?)", viejo)

    conn.execute("CREATE TABLE IF NOT EXISTS etiquetas (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "nombre TEXT UNIQUE NOT NULL, color TEXT DEFAULT '#E3EEF7')")
    conn.execute("CREATE TABLE IF NOT EXISTS expediente_etiquetas (id_exp INTEGER, id_etiqueta INTEGER, "
                 "PRIMARY KEY (id_exp, id_etiqueta))")
    conn.execute("CREATE TABLE IF NOT EXISTS listados (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "nombre TEXT NOT NULL, criterios TEXT NOT NULL, orden INTEGER DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS historial (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "id_exp INTEGER, fecha_hora TEXT, id_usuario INTEGER)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_historial_fecha ON historial(fecha_hora)")

    conn.execute('''CREATE TABLE IF NOT EXISTS partes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, id_exp INTEGER NOT NULL,
        rol TEXT, nombre TEXT, documento TEXT, domicilio_real TEXT, domicilio_constituido TEXT,
        domicilio_electronico TEXT, localidad TEXT, telefono TEXT, email TEXT,
        principal INTEGER DEFAULT 0, notas TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS representantes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, id_parte INTEGER NOT NULL,
        nombre TEXT, caracter TEXT, matricula TEXT, domicilio_constituido TEXT,
        domicilio_electronico TEXT, telefono TEXT, email TEXT)''')
    conn.execute("CREATE INDEX IF NOT EXISTS idx_partes_exp ON partes(id_exp)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_repr_parte ON representantes(id_parte)")

    conn.execute('''CREATE TABLE IF NOT EXISTS liquidaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT, id_exp INTEGER, id_mov INTEGER,
        titulo TEXT, fecha TEXT, datos TEXT, total REAL)''')

    _agregar_columna(conn, "expedientes", "objeto", "TEXT")
    _agregar_columna(conn, "expedientes", "cliente_rol", "TEXT DEFAULT 'Actor/a'")
    _agregar_columna(conn, "movimientos", "id_usuario", "INTEGER")

    # Actor y demandado de cada expediente pasan a la tabla de partes (como partes principales)
    for fila in conn.execute("SELECT id, act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, "
                             "dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail FROM expedientes").fetchall():
        id_exp = fila[0]
        if conn.execute("SELECT count(*) FROM partes WHERE id_exp=?", (id_exp,)).fetchone()[0]:
            continue
        for rol, datos in (("Actor/a", fila[1:7]), ("Demandado/a", fila[7:13])):
            if (datos[0] or "").strip():
                conn.execute("INSERT INTO partes (id_exp, rol, nombre, documento, domicilio_real, localidad, telefono, "
                             "email, principal) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)", (id_exp, rol, *datos))


MIGRACIONES = [
    _migracion_1_estructura_inicial,
    _migracion_2_escritos_word,
    _migracion_3_tipos_de_movimiento,
    _migracion_4_estado_expediente,
    _migracion_5_estudio_listados_partes,
    # _migracion_6_lo_que_sigue,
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


def buscar_expedientes(filtro="", estado=None):
    """Devuelve (id, nro_exp, caratula, estado, juzgado) filtrando por texto y/o estado."""
    condiciones, params = [], []
    if filtro:
        patron = f"%{filtro}%"
        condiciones.append("(caratula LIKE ? OR nro_exp LIKE ? OR act_nom LIKE ? OR dem_nom LIKE ? OR juzgado LIKE ?)")
        params += [patron] * 5
    if estado == "Activos":
        condiciones.append("COALESCE(estado,'En trámite') <> 'Archivado'")
    elif estado:
        condiciones.append("COALESCE(estado,'En trámite') = ?")
        params.append(estado)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    conn = conectar()
    try:
        return conn.execute(f"SELECT id, nro_exp, caratula, COALESCE(estado,'En trámite'), juzgado "
                            f"FROM expedientes {where} ORDER BY id DESC", params).fetchall()
    finally:
        conn.close()


def obtener_perfil():
    """Datos del abogado que usa esta PC (para membrete, plantillas y saludo).
    Mantiene las mismas claves que en versiones anteriores, más las del estudio."""
    claves = ["nombre", "matricula", "telefono", "email", "domicilio", "usar_membrete", "posicion"]
    perfil = dict.fromkeys(claves, "") | {"usar_membrete": 1, "posicion": "Derecha"}
    try:
        import usuarios
        u = usuarios.actual()
        est = usuarios.estudio()
    except sqlite3.OperationalError:
        u, est = None, {}
    if u:
        perfil.update({k: u.get(k, "") for k in claves})
        perfil["domicilio_electronico"] = u.get("domicilio_electronico", "")
        perfil["mensaje_bienvenida"] = u.get("mensaje_bienvenida", "")
        perfil["id"] = u["id"]
    else:
        conn = conectar()
        try:
            fila = conn.execute("SELECT nombre, matricula, telefono, email, domicilio, usar_membrete, posicion "
                                "FROM usuario ORDER BY id LIMIT 1").fetchone()
        finally:
            conn.close()
        if fila:
            perfil.update({k: (v if v is not None else "") for k, v in zip(claves, fila)})
    for k, v in (est or {}).items():
        perfil[f"estudio_{k}"] = v or ""
    if perfil.get("usar_membrete") in ("", None):
        perfil["usar_membrete"] = 1
    return perfil


# ==========================================
# PANTALLA DE INICIO
# ==========================================
def _fecha(ddmmaaaa):
    try:
        return datetime.strptime(ddmmaaaa or "", "%d/%m/%Y").date()
    except ValueError:
        return None


def tareas_entre(desde, hasta, incluir_cumplidas=True):
    """Tareas entre dos fechas (date), con la carátula del expediente vinculado. Ordenadas por fecha y hora."""
    conn = conectar()
    try:
        filas = conn.execute(
            "SELECT t.id, t.fecha, t.hora, t.descripcion, t.completada, t.id_exp, e.caratula "
            "FROM tareas t LEFT JOIN expedientes e ON e.id = t.id_exp").fetchall()
    finally:
        conn.close()
    salida = []
    for f in filas:
        d = _fecha(f[1])
        if d and desde <= d <= hasta and (incluir_cumplidas or not f[4]):
            salida.append({"id": f[0], "fecha": f[1], "dia": d, "hora": f[2] or "", "descripcion": f[3] or "",
                           "completada": bool(f[4]), "id_exp": f[5], "caratula": f[6] or ""})
    return sorted(salida, key=lambda t: (t["dia"], t["hora"]))


def expedientes_con_vencimiento(dias=3):
    """ids de expedientes con una tarea pendiente desde hoy hasta dentro de `dias` días."""
    from datetime import date, timedelta
    hoy = date.today()
    return {t["id_exp"] for t in tareas_entre(hoy, hoy + timedelta(days=dias), incluir_cumplidas=False) if t["id_exp"]}


def resumen_inicio():
    from datetime import date, timedelta
    hoy = date.today()
    conn = conectar()
    try:
        activos = conn.execute("SELECT count(*) FROM expedientes WHERE COALESCE(estado,'En trámite') <> 'Archivado'").fetchone()[0]
        en_audiencia = conn.execute("SELECT count(*) FROM expedientes WHERE estado='Audiencia'").fetchone()[0]
    finally:
        conn.close()
    semana = tareas_entre(hoy, hoy + timedelta(days=6), incluir_cumplidas=False)
    mes = tareas_entre(hoy, hoy + timedelta(days=30), incluir_cumplidas=False)
    audiencias = [t for t in mes if "audiencia" in t["descripcion"].lower()]
    atrasadas = tareas_entre(date(2000, 1, 1), hoy - timedelta(days=1), incluir_cumplidas=False)
    return {"activos": activos, "vencen_semana": len(semana),
            "audiencias": max(len(audiencias), en_audiencia),
            "pendientes": len(mes), "atrasadas": len(atrasadas)}


def causas_recientes(limite=8):
    """Expedientes con actividad más reciente (último movimiento cargado o expediente nuevo)."""
    conn = conectar()
    try:
        return conn.execute(
            "SELECT e.id, e.nro_exp, e.caratula, COALESCE(e.estado,'En trámite'), e.juzgado, e.proximo_paso "
            "FROM expedientes e LEFT JOIN movimientos m ON m.id_exp = e.id "
            "WHERE COALESCE(e.estado,'En trámite') <> 'Archivado' "
            "GROUP BY e.id ORDER BY MAX(COALESCE(m.id, 0)) DESC, e.id DESC LIMIT ?", (limite,)).fetchall()
    finally:
        conn.close()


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
                # datos de contacto desde la guía de organismos precargada
                import juzgados
                org = juzgados.buscar(ctx["juzgado_nombre"], ctx.get("juzgado_localidad"))
                if org:
                    for clave in ("domicilio", "telefono", "email"):
                        if org.get(clave):
                            ctx[f"juzgado_{clave}"] = org[clave]
    perfil = obtener_perfil()
    for clave in ("nombre", "matricula", "telefono", "email", "domicilio", "domicilio_electronico"):
        if perfil.get(clave):
            ctx[f"abogado_{clave}"] = perfil[clave]
    for clave in ("nombre", "domicilio", "telefono", "email", "cuit"):
        if perfil.get(f"estudio_{clave}"):
            ctx[f"estudio_{clave}"] = perfil[f"estudio_{clave}"]
    if id_exp:
        try:
            import partes
            ctx.update(partes.variables_para_plantillas(id_exp))
        except Exception:
            pass
    return ctx


# ==========================================
# MOVIMIENTOS DEL EXPEDIENTE
# tipo: 'escrito' (editor interno) | 'word' | 'nota' | 'adjunto'
# ==========================================
_ORDEN_FECHA = "substr(fecha,7,4) || substr(fecha,4,2) || substr(fecha,1,2)"


def crear_movimiento(id_exp, tipo, titulo, origen, fecha=None, contenido="", archivo=None):
    ahora = datetime.now()
    conn = conectar()
    try:
        cur = conn.execute(
            "INSERT INTO movimientos (id_exp, fecha, hora, titulo, contenido, origen, archivo, tipo) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (id_exp, fecha or ahora.strftime("%d/%m/%Y"), ahora.strftime("%H:%M"), titulo,
             contenido or "", origen, archivo, tipo))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def registrar_escrito_word(id_exp, titulo, ruta_archivo, origen="Actor/a"):
    return crear_movimiento(id_exp, "word", titulo, origen, archivo=ruta_archivo)


def obtener_movimiento(id_mov):
    conn = conectar()
    try:
        fila = conn.execute("SELECT id, id_exp, fecha, hora, titulo, contenido, origen, resaltado, archivo, tipo "
                            "FROM movimientos WHERE id=?", (id_mov,)).fetchone()
    finally:
        conn.close()
    if not fila:
        return None
    claves = ["id", "id_exp", "fecha", "hora", "titulo", "contenido", "origen", "resaltado", "archivo", "tipo"]
    return dict(zip(claves, fila))


def actualizar_movimiento(id_mov, **campos):
    permitidos = {"fecha", "titulo", "contenido", "origen", "archivo", "tipo", "resaltado"}
    campos = {k: v for k, v in campos.items() if k in permitidos}
    if not campos:
        return
    conn = conectar()
    try:
        asignaciones = ", ".join(f"{k}=?" for k in campos)
        conn.execute(f"UPDATE movimientos SET {asignaciones} WHERE id=?", (*campos.values(), id_mov))
        conn.commit()
    finally:
        conn.close()


def listar_movimientos(id_exp):
    """Movimientos ordenados por fecha (los proveídos cargados después quedan en su lugar)."""
    conn = conectar()
    try:
        filas = conn.execute(
            f"SELECT id, fecha, origen, titulo, resaltado, archivo, tipo, contenido FROM movimientos "
            f"WHERE id_exp=? ORDER BY {_ORDEN_FECHA} ASC, id ASC", (id_exp,)).fetchall()
    finally:
        conn.close()
    claves = ["id", "fecha", "origen", "titulo", "resaltado", "archivo", "tipo", "contenido"]
    return [dict(zip(claves, f)) for f in filas]


iniciar_db()
