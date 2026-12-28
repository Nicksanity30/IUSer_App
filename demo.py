"""
Modo demostración: carga expedientes, movimientos, notas y tareas de ejemplo (todos inventados).
Sirve para mostrar IUSer a colegas y para las capturas automáticas.
Se usa sobre una base vacía; no toca datos reales si se lo llama con otra carpeta de datos.
"""
from datetime import date, timedelta

import base_datos


def _f(d):
    return d.strftime("%d/%m/%Y")


def cargar(forzar=False):
    conn = base_datos.conectar()
    try:
        if not forzar and conn.execute("SELECT count(*) FROM expedientes").fetchone()[0] > 0:
            return False
        hoy = date.today()
        cols = {c[1] for c in conn.execute("PRAGMA table_info(expedientes)")}
        expedientes = [
            ("GÓMEZ, ANA C/ PATAGONIA SEGUROS S.A. S/ DAÑOS Y PERJUICIOS", "EXP 51234/2025",
             "NEUQUÉN | CIVIL, COMERCIAL Y MINERÍA | JUEZ/A CIVIL, COMERCIAL Y DE MINERÍA N° 3",
             "Gómez, Ana", "27-28123456-4", "Patagonia Seguros S.A.", "30-71234567-8", "En prueba", "Ofrecer prueba pericial"),
            ("PROVINCIA DEL NEUQUÉN C/ RUIZ, MARTÍN S/ APREMIO", "EXD 118450/2025",
             "NEUQUÉN | JUICIOS EJECUTIVOS | JUZGADO DE JUICIOS EJECUTIVOS N° 2",
             "Provincia del Neuquén", "30-99912345-6", "Ruiz, Martín", "20-30111222-3", "En trámite", "Contestar traslado de la liquidación"),
            ("MARTÍNEZ, LUIS C/ CONSTRUCTORA SUR S.R.L. S/ DESPIDO", "EXP 49871/2024",
             "NEUQUÉN | LABORAL | JUZGADO LABORAL N° 1",
             "Martínez, Luis", "20-25444555-7", "Constructora Sur S.R.L.", "30-70888999-1", "Audiencia", "Preparar testigos"),
            ("SUCESIÓN DE PÉREZ, JUAN S/ SUCESIÓN AB INTESTATO", "EXP 50112/2025",
             "NEUQUÉN | CIVIL, COMERCIAL Y MINERÍA | OFICINA JUDICIAL CIVIL - DESPACHO ESPECIALIZADO N° 3 (Sucesiones. Acciones reales)",
             "Pérez, Rosa", "27-14555666-2", "", "", "En trámite", "Acompañar inventario"),
            ("LÓPEZ, MARÍA C/ LÓPEZ, CARLOS S/ ALIMENTOS", "EXP 47702/2024",
             "CUTRAL CO | FAMILIA | JUZGADO DE FAMILIA, NIÑEZ Y ADOLESCENCIA",
             "López, María", "27-33222111-0", "López, Carlos", "20-31222333-9", "Con sentencia", "Controlar cumplimiento de la cuota"),
            ("BANCO DEL SUR S.A. C/ FERNÁNDEZ, JORGE S/ COBRO EJECUTIVO", "EXP 40221/2023",
             "CUTRAL CO | CIVIL, COMERCIAL Y MINERÍA | JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 2",
             "Banco del Sur S.A.", "30-50000111-2", "Fernández, Jorge", "20-27999000-5", "Paralizado", "Revisar caducidad de instancia"),
        ]
        ids = []
        for car, nro, juz, act, act_cuit, dem, dem_cuit, estado, prox in expedientes:
            datos = {"caratula": car, "nro_exp": nro, "juzgado": juz, "act_nom": act, "act_cuit": act_cuit,
                     "dem_nom": dem, "dem_cuit": dem_cuit, "estado": estado, "proximo_paso": prox,
                     "fecha_inicio": _f(hoy - timedelta(days=300)), "responsable": "Dr. Demo"}
            datos = {k: v for k, v in datos.items() if k in cols}
            cur = conn.execute(f"INSERT INTO expedientes ({', '.join(datos)}) VALUES ({', '.join('?' * len(datos))})",
                               tuple(datos.values()))
            ids.append(cur.lastrowid)

        movcols = {c[1] for c in conn.execute("PRAGMA table_info(movimientos)")}
        movs = [
            (0, 200, "Actor/a", "escrito", "Demanda por daños y perjuicios", ""),
            (0, 170, "Juzgado", "adjunto", "Proveído: traslado de la demanda", ""),
            (0, 120, "Demandado/a", "escrito", "Contestación de demanda", ""),
            (0, 90, "Juzgado", "adjunto", "Apertura a prueba", ""),
            (0, 60, "Interno", "nota", "Para el próximo escrito leer nuevamente la contestación", "Para el próximo escrito leer nuevamente la contestación de demanda: niegan la mecánica del hecho."),
            (0, 20, "Actor/a", "escrito", "Ofrece prueba pericial mecánica", ""),
            (1, 40, "Actor/a", "escrito", "Practica liquidación", ""),
            (1, 10, "Juzgado", "adjunto", "Traslado de la liquidación", ""),
            (2, 30, "Juzgado", "adjunto", "Fija audiencia de vista de causa", ""),
            (3, 50, "Actor/a", "escrito", "Inicia sucesión", ""),
            (4, 15, "Juzgado", "adjunto", "Sentencia: fija cuota alimentaria", ""),
        ]
        for i, dias, origen, tipo, titulo, contenido in movs:
            datos = {"id_exp": ids[i], "fecha": _f(hoy - timedelta(days=dias)), "hora": "10:00", "titulo": titulo,
                     "contenido": contenido or "<p>Texto de ejemplo.</p>", "origen": origen, "tipo": tipo}
            datos = {k: v for k, v in datos.items() if k in movcols}
            conn.execute(f"INSERT INTO movimientos ({', '.join(datos)}) VALUES ({', '.join('?' * len(datos))})",
                         tuple(datos.values()))

        tareas = [
            (0, "09:00", "Audiencia preliminar", None, False),
            (0, "11:30", "Vence traslado de la liquidación", 1, False),
            (0, "17:00", "Presentar escrito de prueba", 0, True),
            (2, "10:00", "Audiencia de vista de causa", 2, False),
            (4, "12:00", "Vence plazo para alegar", 0, False),
            (6, "09:30", "Reunión con cliente", 3, False),
        ]
        for dias, hora, desc, i, hecha in tareas:
            conn.execute("INSERT INTO tareas (fecha, hora, descripcion, completada, id_exp) VALUES (?, ?, ?, ?, ?)",
                         (_f(hoy + timedelta(days=dias)), hora, desc, 1 if hecha else 0, ids[i] if i is not None else None))
        conn.commit()
        return True
    finally:
        conn.close()
