"""
Listados de expedientes, etiquetas e historial de consultas.

ESTADOS + ETIQUETAS + LISTADOS (la versión IUSer de los "estados" de Lex Doctor):
  - Estado procesal: uno por expediente (En trámite, En prueba, Con sentencia...).
  - Etiquetas: todas las que el estudio quiera, varias por expediente
    ("Cliente moroso", "Esperando pericia", "Cobrar honorarios"...).
  - Listados: combinaciones guardadas de filtros que se actualizan solas y muestran
    cuántos expedientes cumplen cada una ("Juzgado 2 de Cutral Co", "Con sentencia",
    "Sin movimientos hace 60 días"...).
"""
import json
from datetime import date, datetime, timedelta

import base_datos

# Criterios posibles (todos opcionales):
#   texto, localidades[], fueros[], juzgado (contiene), estados[], etiquetas[] (ids, alcanza con una),
#   responsable (contiene), cliente_rol, sin_movimiento_dias, con_vencimiento_dias,
#   inicio_desde, inicio_hasta (dd/mm/aaaa), incluir_archivados (bool)

LISTADOS_DE_FABRICA = [
    ("Expedientes activos", {}),
    ("Con vencimientos esta semana", {"con_vencimiento_dias": 7}),
    ("Sin movimientos hace más de 60 días", {"sin_movimiento_dias": 60}),
    ("En prueba", {"estados": ["En prueba"]}),
    ("Con sentencia", {"estados": ["Con sentencia"]}),
    ("Archivados", {"estados": ["Archivado"], "incluir_archivados": True}),
]

COLORES_ETIQUETA = ["#E3EEF7", "#ECE8F6", "#E1F1F0", "#E7F1EA", "#FBF1DC", "#F6EEE6", "#F9E7E5", "#F3E6EF", "#F1F3F5"]


def _fecha(t):
    try:
        return datetime.strptime(t or "", "%d/%m/%Y").date()
    except ValueError:
        return None


# ==========================================
# ETIQUETAS
# ==========================================
def etiquetas():
    conn = base_datos.conectar()
    try:
        return [{"id": f[0], "nombre": f[1], "color": f[2] or COLORES_ETIQUETA[0]}
                for f in conn.execute("SELECT id, nombre, color FROM etiquetas ORDER BY nombre COLLATE NOCASE")]
    finally:
        conn.close()


def crear_etiqueta(nombre, color=None):
    nombre = (nombre or "").strip()
    if not nombre:
        return None
    conn = base_datos.conectar()
    try:
        existente = conn.execute("SELECT id FROM etiquetas WHERE nombre=? COLLATE NOCASE", (nombre,)).fetchone()
        if existente:
            return existente[0]
        n = conn.execute("SELECT count(*) FROM etiquetas").fetchone()[0]
        cur = conn.execute("INSERT INTO etiquetas (nombre, color) VALUES (?, ?)",
                           (nombre, color or COLORES_ETIQUETA[n % len(COLORES_ETIQUETA)]))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def borrar_etiqueta(id_etiqueta):
    conn = base_datos.conectar()
    try:
        conn.execute("DELETE FROM expediente_etiquetas WHERE id_etiqueta=?", (id_etiqueta,))
        conn.execute("DELETE FROM etiquetas WHERE id=?", (id_etiqueta,))
        conn.commit()
    finally:
        conn.close()


def etiquetas_de(id_exp):
    conn = base_datos.conectar()
    try:
        return [f[0] for f in conn.execute("SELECT id_etiqueta FROM expediente_etiquetas WHERE id_exp=?", (id_exp,))]
    finally:
        conn.close()


def asignar_etiquetas(id_exp, ids):
    conn = base_datos.conectar()
    try:
        conn.execute("DELETE FROM expediente_etiquetas WHERE id_exp=?", (id_exp,))
        conn.executemany("INSERT OR IGNORE INTO expediente_etiquetas (id_exp, id_etiqueta) VALUES (?, ?)",
                         [(id_exp, i) for i in ids])
        conn.commit()
    finally:
        conn.close()


# ==========================================
# FILTRAR
# ==========================================
def filtrar(criterios=None):
    """Devuelve una lista de dicts: id, nro_exp, caratula, estado, juzgado, localidad, fuero,
    organismo, etiquetas (ids), ultimo_mov (date o None), dias_sin_mov, vence (bool)."""
    c = criterios or {}
    conn = base_datos.conectar()
    try:
        filas = conn.execute(
            "SELECT e.id, e.nro_exp, e.caratula, COALESCE(e.estado,'En trámite'), COALESCE(e.juzgado,''), "
            "COALESCE(e.responsable,''), COALESCE(e.cliente_rol,'Actor/a'), e.fecha_inicio, "
            "COALESCE(e.act_nom,'') || ' ' || COALESCE(e.dem_nom,''), e.proximo_paso "
            "FROM expedientes e ORDER BY e.id DESC").fetchall()
        movs = {}
        for id_exp, fecha in conn.execute("SELECT id_exp, fecha FROM movimientos"):
            d = _fecha(fecha)
            if d and (id_exp not in movs or d > movs[id_exp]):
                movs[id_exp] = d
        etqs = {}
        for id_exp, id_e in conn.execute("SELECT id_exp, id_etiqueta FROM expediente_etiquetas"):
            etqs.setdefault(id_exp, []).append(id_e)
        nombres_partes = {}
        for id_exp, nombre in conn.execute("SELECT id_exp, nombre FROM partes"):
            nombres_partes[id_exp] = nombres_partes.get(id_exp, "") + " " + (nombre or "")
        nombres_repr = {}
        for id_exp, nombre in conn.execute("SELECT p.id_exp, r.nombre FROM representantes r JOIN partes p ON p.id = r.id_parte"):
            nombres_repr[id_exp] = nombres_repr.get(id_exp, "") + " " + (nombre or "")
    finally:
        conn.close()

    hoy = date.today()
    venc_dias = c.get("con_vencimiento_dias")
    con_venc = base_datos.expedientes_con_vencimiento(int(venc_dias)) if venc_dias else set()
    cerca = base_datos.expedientes_con_vencimiento(3)
    texto = (c.get("texto") or "").strip().lower()
    juzgado = (c.get("juzgado") or "").strip().lower()
    responsable = (c.get("responsable") or "").strip().lower()
    estados = set(c.get("estados") or [])
    incluir_archivados = c.get("incluir_archivados") or "Archivado" in estados
    localidades = {x.upper() for x in c.get("localidades") or []}
    fueros = {x.upper() for x in c.get("fueros") or []}
    etiquetas_req = set(c.get("etiquetas") or [])
    desde, hasta = _fecha(c.get("inicio_desde")), _fecha(c.get("inicio_hasta"))

    salida = []
    for (id_exp, nro, caratula, estado, juz, resp, rol, inicio, nombres, proximo) in filas:
        partes_juz = [x.strip() for x in juz.split("|")]
        localidad = partes_juz[0] if len(partes_juz) > 1 else ""
        fuero = partes_juz[1] if len(partes_juz) > 2 else ""
        organismo = partes_juz[-1] if partes_juz else ""
        if not incluir_archivados and estado == "Archivado":
            continue
        if estados and estado not in estados:
            continue
        if localidades and localidad.upper() not in localidades:
            continue
        if fueros and fuero.upper() not in fueros:
            continue
        if juzgado and juzgado not in juz.lower():
            continue
        if responsable and responsable not in resp.lower():
            continue
        if c.get("cliente_rol") and rol != c["cliente_rol"]:
            continue
        mis_etq = etqs.get(id_exp, [])
        if etiquetas_req and not etiquetas_req.intersection(mis_etq):
            continue
        ultimo = movs.get(id_exp)
        dias_sin = (hoy - ultimo).days if ultimo else None
        if c.get("sin_movimiento_dias"):
            ref = ultimo or _fecha(inicio)
            if ref and (hoy - ref).days < int(c["sin_movimiento_dias"]):
                continue
        if venc_dias and id_exp not in con_venc:
            continue
        d_inicio = _fecha(inicio)
        if desde and (not d_inicio or d_inicio < desde):
            continue
        if hasta and (not d_inicio or d_inicio > hasta):
            continue
        if texto:
            pajar = " ".join(str(x or "") for x in (nro, caratula, juz, resp, nombres, proximo,
                                                    nombres_partes.get(id_exp), nombres_repr.get(id_exp))).lower()
            if texto not in pajar:
                continue
        salida.append({"id": id_exp, "nro_exp": nro or "", "caratula": caratula or "", "estado": estado,
                       "juzgado": juz, "localidad": localidad, "fuero": fuero, "organismo": organismo,
                       "etiquetas": mis_etq, "ultimo_mov": ultimo, "dias_sin_mov": dias_sin,
                       "vence": id_exp in cerca, "proximo_paso": proximo or "", "responsable": resp})
    return salida


def describir(criterios):
    """Texto corto de los filtros activos: 'Cutral Co · Juzgado N° 2 · Con sentencia'."""
    c = criterios or {}
    partes = []
    if c.get("texto"): partes.append(f"“{c['texto']}”")
    partes += [x.title() for x in c.get("localidades") or []]
    partes += [x.capitalize() for x in c.get("fueros") or []]
    if c.get("juzgado"): partes.append(c["juzgado"])
    partes += c.get("estados") or []
    if c.get("etiquetas"):
        nombres = {e["id"]: e["nombre"] for e in etiquetas()}
        partes += [f"#{nombres.get(i, i)}" for i in c["etiquetas"]]
    if c.get("responsable"): partes.append(f"Resp.: {c['responsable']}")
    if c.get("cliente_rol"): partes.append(f"Representamos: {c['cliente_rol']}")
    if c.get("sin_movimiento_dias"): partes.append(f"Sin movimientos +{c['sin_movimiento_dias']} días")
    if c.get("con_vencimiento_dias"): partes.append(f"Vencen en {c['con_vencimiento_dias']} días")
    if c.get("inicio_desde") or c.get("inicio_hasta"):
        partes.append(f"Inicio {c.get('inicio_desde') or '…'} a {c.get('inicio_hasta') or '…'}")
    return " · ".join(partes)


# ==========================================
# LISTADOS GUARDADOS
# ==========================================
def listados():
    conn = base_datos.conectar()
    try:
        filas = conn.execute("SELECT id, nombre, criterios FROM listados ORDER BY orden, id").fetchall()
        if not filas:
            for i, (nombre, crit) in enumerate(LISTADOS_DE_FABRICA):
                conn.execute("INSERT INTO listados (nombre, criterios, orden) VALUES (?, ?, ?)",
                             (nombre, json.dumps(crit, ensure_ascii=False), i))
            conn.commit()
            filas = conn.execute("SELECT id, nombre, criterios FROM listados ORDER BY orden, id").fetchall()
    finally:
        conn.close()
    salida = []
    for id_l, nombre, crit in filas:
        try:
            criterios = json.loads(crit)
        except ValueError:
            criterios = {}
        salida.append({"id": id_l, "nombre": nombre, "criterios": criterios})
    return salida


def guardar_listado(nombre, criterios, id_listado=None):
    conn = base_datos.conectar()
    try:
        texto = json.dumps(criterios, ensure_ascii=False)
        if id_listado:
            conn.execute("UPDATE listados SET nombre=?, criterios=? WHERE id=?", (nombre, texto, id_listado))
        else:
            orden = conn.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM listados").fetchone()[0]
            cur = conn.execute("INSERT INTO listados (nombre, criterios, orden) VALUES (?, ?, ?)", (nombre, texto, orden))
            id_listado = cur.lastrowid
        conn.commit()
    finally:
        conn.close()
    return id_listado


def borrar_listado(id_listado):
    conn = base_datos.conectar()
    try:
        conn.execute("DELETE FROM listados WHERE id=?", (id_listado,))
        conn.commit()
    finally:
        conn.close()


def valores_existentes():
    """Localidades, fueros y responsables que aparecen en los expedientes cargados (para los filtros)."""
    conn = base_datos.conectar()
    try:
        juzgados = [f[0] for f in conn.execute("SELECT DISTINCT juzgado FROM expedientes WHERE juzgado IS NOT NULL")]
        responsables = sorted({(f[0] or "").strip() for f in conn.execute("SELECT responsable FROM expedientes")} - {""})
    finally:
        conn.close()
    localidades, fueros, organismos = set(), set(), set()
    for j in juzgados:
        p = [x.strip() for x in (j or "").split("|")]
        if len(p) == 3:
            localidades.add(p[0]); fueros.add(p[1]); organismos.add(p[2])
        elif p and p[0]:
            organismos.add(p[0])
    return sorted(localidades), sorted(fueros), sorted(organismos), responsables


# ==========================================
# HISTORIAL DE CONSULTAS
# ==========================================
def registrar_consulta(id_exp, id_usuario=None):
    """Anota que se abrió un expediente. Si es el mismo de hace menos de 5 minutos, no repite."""
    ahora = datetime.now()
    conn = base_datos.conectar()
    try:
        ultimo = conn.execute("SELECT id_exp, fecha_hora FROM historial ORDER BY id DESC LIMIT 1").fetchone()
        if ultimo and str(ultimo[0]) == str(id_exp):
            try:
                if ahora - datetime.fromisoformat(ultimo[1]) < timedelta(minutes=5):
                    return
            except ValueError:
                pass
        conn.execute("INSERT INTO historial (id_exp, fecha_hora, id_usuario) VALUES (?, ?, ?)",
                     (id_exp, ahora.isoformat(timespec="seconds"), id_usuario))
        conn.commit()
    finally:
        conn.close()


def historial(dias=None, texto="", limite=2000):
    conn = base_datos.conectar()
    try:
        filas = conn.execute(
            "SELECT h.fecha_hora, h.id_exp, e.caratula, e.nro_exp, u.nombre FROM historial h "
            "LEFT JOIN expedientes e ON e.id = h.id_exp LEFT JOIN usuarios u ON u.id = h.id_usuario "
            "ORDER BY h.id DESC LIMIT ?", (limite,)).fetchall()
    finally:
        conn.close()
    desde = datetime.now() - timedelta(days=dias) if dias else None
    texto = (texto or "").lower()
    salida = []
    for fh, id_exp, car, nro, usuario in filas:
        try:
            momento = datetime.fromisoformat(fh)
        except (TypeError, ValueError):
            continue
        if desde and momento < desde:
            continue
        if texto and texto not in f"{car} {nro} {usuario}".lower():
            continue
        salida.append({"momento": momento, "id_exp": id_exp, "caratula": car or "(expediente borrado)",
                       "nro_exp": nro or "", "usuario": usuario or ""})
    return salida
