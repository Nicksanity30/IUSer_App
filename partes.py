"""
Partes del expediente y sus representantes (apoderados y patrocinantes).

- Cada expediente puede tener todas las partes que haga falta (actores, demandados, terceros,
  citados en garantía...), cada una con sus letrados.
- Actor y demandado "principales" se siguen viendo en la ficha y en las plantillas.
- Autocompletado: si una aseguradora o un estudio contrario ya apareció en otra causa,
  al escribir su nombre se completan solos sus datos y los de sus letrados.
"""
import re

import base_datos

ROLES = ["Actor/a", "Demandado/a", "Tercero/a", "Citado/a en garantía", "Codemandado/a", "Otro"]
CARACTERES = ["Apoderado/a", "Patrocinante", "Apoderado/a y patrocinante", "Gestor/a procesal", "Defensor/a oficial"]
CAMPOS_PARTE = ["rol", "nombre", "documento", "domicilio_real", "domicilio_constituido", "domicilio_electronico",
                "localidad", "telefono", "email", "principal", "notas"]
CAMPOS_REPR = ["nombre", "caracter", "matricula", "domicilio_constituido", "domicilio_electronico", "telefono", "email"]


def _d(fila, claves):
    return {k: ("" if v is None else v) for k, v in zip(claves, fila)}


# ==========================================
# CONSULTAS
# ==========================================
def listar(id_exp):
    """Partes del expediente, cada una con su lista de representantes."""
    conn = base_datos.conectar()
    try:
        partes = [_d(f, ["id"] + CAMPOS_PARTE) for f in conn.execute(
            f"SELECT id, {', '.join(CAMPOS_PARTE)} FROM partes WHERE id_exp=? "
            "ORDER BY CASE rol WHEN 'Actor/a' THEN 0 WHEN 'Demandado/a' THEN 1 ELSE 2 END, principal DESC, id",
            (id_exp,))]
        for p in partes:
            p["representantes"] = [_d(f, ["id"] + CAMPOS_REPR) for f in conn.execute(
                f"SELECT id, {', '.join(CAMPOS_REPR)} FROM representantes WHERE id_parte=? ORDER BY id", (p["id"],))]
    finally:
        conn.close()
    return partes


def guardar_parte(id_exp, datos, representantes=None, id_parte=None):
    valores = {k: datos.get(k, "") for k in CAMPOS_PARTE if k in datos}
    conn = base_datos.conectar()
    try:
        if id_parte:
            if valores:
                conn.execute(f"UPDATE partes SET {', '.join(f'{k}=?' for k in valores)} WHERE id=?",
                             (*valores.values(), id_parte))
        else:
            cur = conn.execute(f"INSERT INTO partes (id_exp, {', '.join(valores)}) VALUES (?, {', '.join('?' * len(valores))})",
                               (id_exp, *valores.values()))
            id_parte = cur.lastrowid
        if representantes is not None:
            conn.execute("DELETE FROM representantes WHERE id_parte=?", (id_parte,))
            for r in representantes:
                if (r.get("nombre") or "").strip():
                    conn.execute(f"INSERT INTO representantes (id_parte, {', '.join(CAMPOS_REPR)}) "
                                 f"VALUES (?, {', '.join('?' * len(CAMPOS_REPR))})",
                                 (id_parte, *[r.get(k, "") for k in CAMPOS_REPR]))
        conn.commit()
    finally:
        conn.close()
    _espejar_principales(id_exp)
    return id_parte


def borrar_parte(id_parte):
    conn = base_datos.conectar()
    try:
        fila = conn.execute("SELECT id_exp FROM partes WHERE id=?", (id_parte,)).fetchone()
        conn.execute("DELETE FROM representantes WHERE id_parte=?", (id_parte,))
        conn.execute("DELETE FROM partes WHERE id=?", (id_parte,))
        conn.commit()
    finally:
        conn.close()
    if fila:
        _espejar_principales(fila[0])


def sincronizar_principal(id_exp, rol, datos):
    """La ficha del expediente edita al actor y al demandado principales."""
    if not (datos.get("nombre") or "").strip():
        return
    conn = base_datos.conectar()
    try:
        fila = conn.execute("SELECT id FROM partes WHERE id_exp=? AND rol=? AND principal=1 ORDER BY id LIMIT 1",
                            (id_exp, rol)).fetchone()
    finally:
        conn.close()
    datos = dict(datos, rol=rol, principal=1)
    guardar_parte(id_exp, datos, None, fila[0] if fila else None)


def crear_desde_columnas(id_exp):
    """Si el expediente no tiene partes cargadas, las crea con el actor y demandado de la ficha."""
    conn = base_datos.conectar()
    try:
        if conn.execute("SELECT count(*) FROM partes WHERE id_exp=?", (id_exp,)).fetchone()[0]:
            return
        f = conn.execute("SELECT act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, "
                         "dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail FROM expedientes WHERE id=?", (id_exp,)).fetchone()
    finally:
        conn.close()
    if not f:
        return
    for rol, d in (("Actor/a", f[0:6]), ("Demandado/a", f[6:12])):
        if (d[0] or "").strip():
            sincronizar_principal(id_exp, rol, {"nombre": d[0], "documento": d[1] or "", "domicilio_real": d[2] or "",
                                                "localidad": d[3] or "", "telefono": d[4] or "", "email": d[5] or ""})


def _espejar_principales(id_exp):
    """Copia actor y demandado principales a las columnas viejas (búsqueda y compatibilidad)."""
    conn = base_datos.conectar()
    try:
        for rol, pref in (("Actor/a", "act"), ("Demandado/a", "dem")):
            p = conn.execute("SELECT nombre, documento, domicilio_real, localidad, telefono, email FROM partes "
                             "WHERE id_exp=? AND rol=? ORDER BY principal DESC, id LIMIT 1", (id_exp, rol)).fetchone()
            if p:
                conn.execute(f"UPDATE expedientes SET {pref}_nom=?, {pref}_cuit=?, {pref}_dom=?, {pref}_loc=?, "
                             f"{pref}_tel=?, {pref}_mail=? WHERE id=?", (*p, id_exp))
        conn.commit()
    finally:
        conn.close()


# ==========================================
# AUTOCOMPLETADO
# ==========================================
def nombres_conocidos(tipo="parte"):
    tabla = "partes" if tipo == "parte" else "representantes"
    conn = base_datos.conectar()
    try:
        return [f[0] for f in conn.execute(
            f"SELECT nombre FROM {tabla} WHERE trim(COALESCE(nombre,'')) <> '' GROUP BY nombre COLLATE NOCASE "
            f"ORDER BY MAX(id) DESC LIMIT 2000")]
    finally:
        conn.close()


def ultimo_registro(nombre, tipo="parte"):
    """Los datos más recientes cargados para ese nombre (y, si es parte, sus letrados de entonces)."""
    if not (nombre or "").strip():
        return None
    conn = base_datos.conectar()
    try:
        if tipo == "parte":
            fila = conn.execute(f"SELECT id, {', '.join(CAMPOS_PARTE)} FROM partes WHERE nombre=? COLLATE NOCASE "
                                "ORDER BY id DESC LIMIT 1", (nombre.strip(),)).fetchone()
            if not fila:
                return None
            datos = _d(fila, ["id"] + CAMPOS_PARTE)
            datos["representantes"] = [_d(f, CAMPOS_REPR) for f in conn.execute(
                f"SELECT {', '.join(CAMPOS_REPR)} FROM representantes WHERE id_parte=? ORDER BY id", (datos["id"],))]
            return datos
        fila = conn.execute(f"SELECT {', '.join(CAMPOS_REPR)} FROM representantes WHERE nombre=? COLLATE NOCASE "
                            "ORDER BY id DESC LIMIT 1", (nombre.strip(),)).fetchone()
        return _d(fila, CAMPOS_REPR) if fila else None
    finally:
        conn.close()


# ==========================================
# FORMALIDADES
# ==========================================
def validar_cuit(texto):
    """Valida CUIT/CUIL (11 dígitos con dígito verificador) o DNI (7-8 dígitos).
    Devuelve (ok, mensaje). Vacío se acepta."""
    numeros = re.sub(r"\D", "", texto or "")
    if not numeros:
        return True, ""
    if len(numeros) in (7, 8):
        return True, "DNI"
    if len(numeros) != 11:
        return False, "Un CUIT/CUIL tiene 11 dígitos (o un DNI 7 u 8)."
    pesos = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    suma = sum(int(d) * p for d, p in zip(numeros[:10], pesos))
    verificador = 11 - (suma % 11)
    verificador = 0 if verificador == 11 else (9 if verificador == 10 else verificador)
    if verificador != int(numeros[10]):
        return False, f"El dígito verificador no coincide (debería ser {verificador}). Revisá el número."
    return True, "CUIT/CUIL válido"


def formatear_cuit(texto):
    numeros = re.sub(r"\D", "", texto or "")
    if len(numeros) == 11:
        return f"{numeros[:2]}-{numeros[2:10]}-{numeros[10]}"
    return (texto or "").strip()


def armar_caratula(actores, demandados, objeto):
    """'GÓMEZ, ANA C/ PATAGONIA SEGUROS S.A. Y OTRO S/ DAÑOS Y PERJUICIOS'."""
    def lado(nombres):
        nombres = [n.strip() for n in nombres if n and n.strip()]
        if not nombres:
            return ""
        if len(nombres) == 1:
            return nombres[0]
        return f"{nombres[0]} Y {'OTRO' if len(nombres) == 2 else 'OTROS'}"
    a, d, o = lado(actores), lado(demandados), (objeto or "").strip()
    texto = a
    if d:
        texto += f" C/ {d}"
    if o:
        texto += f" S/ {o}"
    return texto.upper().strip()


# ==========================================
# VARIABLES PARA PLANTILLAS
# ==========================================
def variables_para_plantillas(id_exp):
    """Cliente, contraparte y sus letrados, según a quién representamos en la causa."""
    conn = base_datos.conectar()
    try:
        fila = conn.execute("SELECT COALESCE(cliente_rol,'Actor/a'), objeto FROM expedientes WHERE id=?", (id_exp,)).fetchone()
    finally:
        conn.close()
    cliente_rol = fila[0] if fila else "Actor/a"
    ctx = {}
    if fila and fila[1]:
        ctx["objeto"] = fila[1]
    contraria = "Demandado/a" if cliente_rol == "Actor/a" else "Actor/a"
    todas = listar(id_exp)

    def principal(rol):
        candidatas = [p for p in todas if p["rol"] == rol]
        return candidatas[0] if candidatas else None

    for prefijo, rol in (("cliente", cliente_rol), ("contraparte", contraria),
                         ("actor", "Actor/a"), ("demandado", "Demandado/a")):
        p = principal(rol)
        if not p:
            continue
        for campo in ("nombre", "documento", "domicilio_real", "domicilio_constituido", "domicilio_electronico"):
            if p.get(campo):
                clave = prefijo if campo == "nombre" else f"{prefijo}_{campo}"
                ctx.setdefault(clave, p[campo])
        if p["representantes"]:
            r = p["representantes"][0]
            for campo in ("nombre", "matricula", "domicilio_constituido", "domicilio_electronico", "caracter"):
                if r.get(campo):
                    clave = f"{prefijo}_letrado" if campo == "nombre" else f"{prefijo}_letrado_{campo}"
                    ctx.setdefault(clave, r[campo])
    return ctx
