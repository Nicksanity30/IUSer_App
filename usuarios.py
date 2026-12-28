"""
Usuarios (abogados) y estudio.

- Cada abogado tiene su perfil: nombre, matrícula, domicilios, membrete y su mensaje de bienvenida.
- Todos pertenecen al mismo estudio (nombre, domicilio, CUIT...), que aparece en el membrete.
- Cada PC recuerda qué usuario la está usando (config.json local), aunque la base esté en la red.
"""
import base_datos
import rutas

CAMPOS = ["nombre", "matricula", "telefono", "email", "domicilio", "domicilio_electronico",
          "mensaje_bienvenida", "usar_membrete", "posicion", "activo"]
CAMPOS_ESTUDIO = ["nombre", "domicilio", "telefono", "email", "cuit", "sitio"]


def _dict(fila, claves):
    return {k: ("" if v is None else v) for k, v in zip(claves, fila)}


def listar(solo_activos=True):
    conn = base_datos.conectar()
    try:
        filas = conn.execute(f"SELECT id, {', '.join(CAMPOS)} FROM usuarios "
                             f"{'WHERE activo=1' if solo_activos else ''} ORDER BY nombre COLLATE NOCASE").fetchall()
    finally:
        conn.close()
    return [_dict(f, ["id"] + CAMPOS) for f in filas]


def obtener(id_usuario):
    conn = base_datos.conectar()
    try:
        fila = conn.execute(f"SELECT id, {', '.join(CAMPOS)} FROM usuarios WHERE id=?", (id_usuario,)).fetchone()
    finally:
        conn.close()
    return _dict(fila, ["id"] + CAMPOS) if fila else None


def guardar(datos, id_usuario=None):
    valores = {k: datos.get(k) for k in CAMPOS if k in datos}
    conn = base_datos.conectar()
    try:
        if id_usuario:
            conn.execute(f"UPDATE usuarios SET {', '.join(f'{k}=?' for k in valores)} WHERE id=?",
                         (*valores.values(), id_usuario))
        else:
            cur = conn.execute(f"INSERT INTO usuarios ({', '.join(valores)}) VALUES ({', '.join('?' * len(valores))})",
                               tuple(valores.values()))
            id_usuario = cur.lastrowid
        conn.commit()
    finally:
        conn.close()
    return id_usuario


def id_actual():
    return rutas.leer_config().get("usuario_id")


def elegir(id_usuario):
    rutas.guardar_config(usuario_id=id_usuario)


def actual():
    """Usuario que está usando esta PC. Si no eligió ninguno y hay uno solo, es ese."""
    id_u = id_actual()
    u = obtener(id_u) if id_u else None
    if u and u.get("activo", 1):
        return u
    todos = listar()
    if len(todos) == 1:
        elegir(todos[0]["id"])
        return todos[0]
    return None


def necesita_eleccion():
    """True si hay que preguntar quién usa la PC (primer uso, o varios usuarios y ninguno elegido)."""
    return actual() is None


def estudio():
    conn = base_datos.conectar()
    try:
        fila = conn.execute(f"SELECT {', '.join(CAMPOS_ESTUDIO)} FROM estudio WHERE id=1").fetchone()
    finally:
        conn.close()
    return _dict(fila, CAMPOS_ESTUDIO) if fila else dict.fromkeys(CAMPOS_ESTUDIO, "")


def guardar_estudio(datos):
    valores = {k: datos.get(k, "") for k in CAMPOS_ESTUDIO}
    conn = base_datos.conectar()
    try:
        conn.execute("INSERT OR IGNORE INTO estudio (id) VALUES (1)")
        conn.execute(f"UPDATE estudio SET {', '.join(f'{k}=?' for k in valores)} WHERE id=1", tuple(valores.values()))
        conn.commit()
    finally:
        conn.close()


def iniciales(nombre):
    partes = [p for p in (nombre or "").replace("Dr.", "").replace("Dra.", "").split() if p[:1].isalpha()]
    return "".join(p[0].upper() for p in partes[:2]) or "?"
