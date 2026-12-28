"""
Liquidaciones: planilla de rubros con intereses, porcentajes, pagos a cuenta y fórmulas tipo Excel.

Cada fila tiene un tipo:
  Monto          importe = base
  Interés        importe = base × tasa% anual × días(desde, hasta) / 365   (interés simple)
  Porcentaje     importe = base × tasa%          (honorarios, IVA, tasa de justicia...)
  Pago a cuenta  importe = −base
  Fórmula        importe = la fórmula escrita
  Subtotal       suma de las filas desde el subtotal anterior (no se suma al total)

La base y las fórmulas aceptan referencias a otras filas como en Excel en español:
  =F1+F2      =SUMA(F1:F3)      =REDONDEAR(F4*0,21;2)      =MAX(F1;F2)
(F1 es el importe de la fila 1; los decimales van con coma y los argumentos se separan con ;)
"""
import ast
import json
import operator
import re
from datetime import date, datetime

import base_datos

TIPOS = ["Monto", "Interés", "Porcentaje", "Pago a cuenta", "Fórmula", "Subtotal"]
AYUDA_TIPOS = {
    "Monto": "Un importe fijo (capital, gastos, multa...)",
    "Interés": "Interés simple: base × tasa anual × días entre 'desde' y 'hasta' / 365",
    "Porcentaje": "Porcentaje de la base (honorarios, IVA, tasa de justicia...)",
    "Pago a cuenta": "Se resta del total",
    "Fórmula": "Cálculo libre, como en Excel: =F1*0,2  =SUMA(F1:F3)",
    "Subtotal": "Suma las filas desde el subtotal anterior (no se vuelve a sumar en el total)",
}


class ErrorFormula(Exception):
    pass


# ==========================================
# NÚMEROS Y FECHAS EN FORMATO ARGENTINO
# ==========================================
def a_numero(texto):
    """'1.234.567,89' -> 1234567.89 ; '1500000' -> 1500000.0 ; '' -> 0."""
    t = str(texto or "").strip().replace("$", "").replace(" ", "")
    if not t:
        return 0.0
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    return float(t)


def moneda(valor):
    negativo = valor < 0
    entero, dec = f"{abs(valor):,.2f}".split(".")
    texto = f"$ {entero.replace(',', '.')},{dec}"
    return f"−{texto}" if negativo else texto


def a_fecha(texto):
    try:
        return datetime.strptime((texto or "").strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def dias_entre(desde, hasta):
    d, h = a_fecha(desde), a_fecha(hasta)
    if not d or not h:
        return 0
    return max((h - d).days, 0)


# ==========================================
# FÓRMULAS (evaluación segura: solo números, F1..Fn y funciones permitidas)
# ==========================================
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _aplanar(args):
    for a in args:
        if isinstance(a, (list, tuple)):
            yield from a
        else:
            yield a


_FUNCIONES = {
    "SUMA": lambda *a: sum(_aplanar(a)),
    "MAX": lambda *a: max(_aplanar(a)),
    "MIN": lambda *a: min(_aplanar(a)),
    "ABS": abs,
    "REDONDEAR": lambda x, n=2: round(x, int(n)),
    "DIAS": lambda d, h: float(dias_entre(d, h)),
}


def _preparar(formula):
    f = formula.strip()
    if f.startswith("="):
        f = f[1:]
    f = f.upper()
    f = re.sub(r"F(\d+)\s*:\s*F(\d+)", r"RANGO(\1, \2)", f)       # F1:F3
    f = re.sub(r"(\d)\.(\d{3})(?!\d)", r"\1\2", f)                  # miles 1.500.000
    f = re.sub(r"(\d),(\d)", r"\1.\2", f)                           # decimal con coma
    f = f.replace(";", ",")                                         # separador de argumentos
    f = f.replace("%", "/100")
    return f


def evaluar(formula, importes):
    """importes: dict {numero_de_fila: valor}. Lanza ErrorFormula con un mensaje entendible."""
    expr = _preparar(formula)
    try:
        arbol = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ErrorFormula(f"No se entiende la fórmula «{formula}»")

    def rango(a, b):
        a, b = int(a), int(b)
        if a > b:
            a, b = b, a
        return [importes.get(i, 0.0) for i in range(a, b + 1)]

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Name):
            m = re.fullmatch(r"F(\d+)", n.id)
            if m:
                fila = int(m.group(1))
                if fila not in importes:
                    raise ErrorFormula(f"La fila {fila} no existe o todavía no tiene importe")
                return importes[fila]
            raise ErrorFormula(f"No conozco «{n.id}». Usá F1, F2... o SUMA, MAX, MIN, ABS, REDONDEAR")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            nombre = n.func.id
            if nombre == "RANGO":
                return rango(*[ev(a) for a in n.args])
            if nombre in _FUNCIONES:
                return _FUNCIONES[nombre](*[ev(a) for a in n.args])
            raise ErrorFormula(f"La función {nombre} no existe")
        raise ErrorFormula(f"No se entiende la fórmula «{formula}»")

    try:
        valor = ev(arbol)
    except ZeroDivisionError:
        raise ErrorFormula("División por cero")
    except TypeError:
        raise ErrorFormula(f"Revisá los argumentos de «{formula}»")
    if isinstance(valor, list):
        valor = sum(valor)
    return float(valor)


def _valor(texto, importes):
    t = str(texto or "").strip()
    if t.startswith("="):
        return evaluar(t, importes)
    return a_numero(t)


# ==========================================
# CÁLCULO DE LA PLANILLA
# ==========================================
def calcular(filas, fecha_corte=None):
    """Calcula cada fila en orden. Devuelve (filas_con_resultado, total).
    Cada fila resultado agrega: importe (float), detalle (texto), dias, error (texto o "")."""
    importes = {}
    resultado = []
    total = 0.0
    acumulado_desde_subtotal = 0.0
    for i, f in enumerate(filas, start=1):
        tipo = f.get("tipo") or "Monto"
        r = dict(f, importe=0.0, detalle="", dias=0, error="")
        try:
            if tipo == "Subtotal":
                r["importe"] = round(acumulado_desde_subtotal, 2)
                r["detalle"] = "Subtotal"
                acumulado_desde_subtotal = 0.0
                importes[i] = r["importe"]
                resultado.append(r)
                continue
            base = _valor(f.get("base"), importes) if tipo != "Fórmula" else 0.0
            tasa = a_numero(f.get("tasa")) if str(f.get("tasa") or "").strip() else 0.0
            if tipo == "Monto":
                r["importe"] = base
            elif tipo == "Interés":
                if not str(f.get("hasta") or "").strip() and fecha_corte:
                    f = dict(f, hasta=fecha_corte)   # sin 'hasta': se calcula a la fecha de la liquidación
                dias = dias_entre(f.get("desde"), f.get("hasta"))
                r["dias"] = dias
                r["importe"] = base * tasa / 100 * dias / 365
                r["detalle"] = (f"{moneda(base)} al {str(f.get('tasa')).strip()}% anual del {f.get('desde')} "
                                f"al {f.get('hasta')} ({dias} días)")
                if not dias:
                    r["error"] = "Faltan las fechas 'desde' y 'hasta' (dd/mm/aaaa)"
            elif tipo == "Porcentaje":
                r["importe"] = base * tasa / 100
                r["detalle"] = f"{str(f.get('tasa')).strip()}% sobre {moneda(base)}"
            elif tipo == "Pago a cuenta":
                r["importe"] = -abs(base)
                r["detalle"] = f"Pago a cuenta{(' del ' + f.get('desde')) if f.get('desde') else ''}"
            elif tipo == "Fórmula":
                r["importe"] = evaluar(f.get("formula") or f.get("base") or "0", importes)
        except (ErrorFormula, ValueError) as e:
            r["error"] = str(e) if isinstance(e, ErrorFormula) else "Número inválido"
            r["importe"] = 0.0
        if str(f.get("nota") or "").strip():
            r["detalle"] = str(f["nota"]).strip()   # el detalle escrito a mano reemplaza al automático
        r["importe"] = round(r["importe"], 2)
        importes[i] = r["importe"]
        total += r["importe"]
        acumulado_desde_subtotal += r["importe"]
        resultado.append(r)
    return resultado, round(total, 2)


def html_tabla(titulo, filas_calc, total, fecha_calculo=None, notas=""):
    """Tabla HTML lista para pegar en Word, insertar en el editor o imprimir en PDF."""
    import html as h
    filas = []
    for i, r in enumerate(filas_calc, start=1):
        es_sub = r.get("tipo") == "Subtotal"
        estilo = "font-weight:bold;background:#F4F4F2;" if es_sub else ""
        detalle = h.escape(r.get("detalle") or "") if not es_sub else ""
        filas.append(f"<tr style='{estilo}'><td style='border:1px solid #999;padding:4px 6px'>{h.escape(r.get('concepto') or '')}</td>"
                     f"<td style='border:1px solid #999;padding:4px 6px;font-size:90%'>{detalle}</td>"
                     f"<td style='border:1px solid #999;padding:4px 6px;text-align:right;white-space:nowrap'>{moneda(r['importe'])}</td></tr>")
    pie = (f"<tr style='font-weight:bold'><td colspan='2' style='border:1px solid #999;padding:4px 6px;text-align:right'>TOTAL"
           f"{(' al ' + fecha_calculo) if fecha_calculo else ''}</td>"
           f"<td style='border:1px solid #999;padding:4px 6px;text-align:right;white-space:nowrap'>{moneda(total)}</td></tr>")
    notas_html = f"<p style='font-size:90%'>{h.escape(notas)}</p>" if notas else ""
    return (f"<p><strong>{h.escape(titulo or 'Liquidación')}</strong></p>"
            f"<table style='border-collapse:collapse;width:100%;font-family:Arial,sans-serif;font-size:11pt'>"
            f"<tr style='background:#E8E8E4;font-weight:bold'><td style='border:1px solid #999;padding:4px 6px'>Rubro</td>"
            f"<td style='border:1px solid #999;padding:4px 6px'>Detalle</td>"
            f"<td style='border:1px solid #999;padding:4px 6px;text-align:right'>Importe</td></tr>"
            f"{''.join(filas)}{pie}</table>{notas_html}")


def guardar_docx(ruta, titulo, filas_calc, total, fecha_calculo=None, notas=""):
    """La liquidación como documento Word (para copiar la tabla al escrito)."""
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    doc = Document()
    p = doc.add_paragraph()
    run = p.add_run(titulo or "Liquidación")
    run.bold = True
    tabla = doc.add_table(rows=1, cols=3)
    tabla.style = "Table Grid"
    for celda, texto in zip(tabla.rows[0].cells, ("Rubro", "Detalle", "Importe")):
        celda.text = texto
        celda.paragraphs[0].runs[0].bold = True
    for r in filas_calc:
        c = tabla.add_row().cells
        c[0].text = r.get("concepto") or ""
        c[1].text = "" if r.get("tipo") == "Subtotal" else (r.get("detalle") or "")
        c[2].text = moneda(r["importe"])
        c[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if r.get("tipo") == "Subtotal":
            for celda in c:
                for run in celda.paragraphs[0].runs:
                    run.bold = True
    c = tabla.add_row().cells
    c[0].merge(c[1]).text = f"TOTAL{(' al ' + fecha_calculo) if fecha_calculo else ''}"
    c[2].text = moneda(total)
    c[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for celda in (c[0], c[2]):
        for run in celda.paragraphs[0].runs:
            run.bold = True
    for fila in tabla.rows:
        for celda in fila.cells:
            for par in celda.paragraphs:
                for run in par.runs:
                    run.font.size = Pt(10)
    from docx.shared import Cm
    for fila in tabla.rows:
        for celda, ancho in zip(fila.cells, (Cm(5), Cm(8.5), Cm(3.5))):
            celda.width = ancho
    if notas:
        doc.add_paragraph(notas)
    doc.save(ruta)
    return ruta


# ==========================================
# GUARDADO
# ==========================================
def listar(id_exp):
    conn = base_datos.conectar()
    try:
        return [{"id": f[0], "titulo": f[1], "fecha": f[2], "total": f[3] or 0.0, "id_mov": f[4]}
                for f in conn.execute("SELECT id, titulo, fecha, total, id_mov FROM liquidaciones WHERE id_exp=? ORDER BY id DESC",
                                      (id_exp,))]
    finally:
        conn.close()


def obtener(id_liq):
    conn = base_datos.conectar()
    try:
        fila = conn.execute("SELECT id, id_exp, id_mov, titulo, fecha, datos, total FROM liquidaciones WHERE id=?",
                            (id_liq,)).fetchone()
    finally:
        conn.close()
    if not fila:
        return None
    try:
        datos = json.loads(fila[5] or "{}")
    except ValueError:
        datos = {}
    return {"id": fila[0], "id_exp": fila[1], "id_mov": fila[2], "titulo": fila[3], "fecha": fila[4],
            "datos": datos, "total": fila[6] or 0.0}


def guardar(id_exp, titulo, datos, total, id_liq=None, origen="Actor/a"):
    """Guarda la liquidación y la registra como movimiento del expediente (tipo 'liquidacion')."""
    hoy = date.today().strftime("%d/%m/%Y")
    texto = json.dumps(datos, ensure_ascii=False)
    conn = base_datos.conectar()
    try:
        if id_liq:
            conn.execute("UPDATE liquidaciones SET titulo=?, datos=?, total=? WHERE id=?", (titulo, texto, total, id_liq))
            fila = conn.execute("SELECT id_mov FROM liquidaciones WHERE id=?", (id_liq,)).fetchone()
            if fila and fila[0]:
                conn.execute("UPDATE movimientos SET titulo=? WHERE id=?", (f"{titulo} ({moneda(total)})", fila[0]))
        else:
            cur = conn.execute("INSERT INTO liquidaciones (id_exp, titulo, fecha, datos, total) VALUES (?, ?, ?, ?, ?)",
                               (id_exp, titulo, hoy, texto, total))
            id_liq = cur.lastrowid
            cur = conn.execute("INSERT INTO movimientos (id_exp, fecha, hora, titulo, contenido, origen, tipo) "
                               "VALUES (?, ?, ?, ?, ?, ?, 'liquidacion')",
                               (id_exp, hoy, datetime.now().strftime("%H:%M"), f"{titulo} ({moneda(total)})",
                                str(id_liq), origen))
            conn.execute("UPDATE liquidaciones SET id_mov=? WHERE id=?", (cur.lastrowid, id_liq))
        conn.commit()
    finally:
        conn.close()
    return id_liq


def id_por_movimiento(id_mov):
    conn = base_datos.conectar()
    try:
        fila = conn.execute("SELECT id FROM liquidaciones WHERE id_mov=?", (id_mov,)).fetchone()
    finally:
        conn.close()
    return fila[0] if fila else None
