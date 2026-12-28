"""
Pantalla de inicio: el panorama del día.
- Saludo y fecha.
- Cuatro tarjetas de resumen (clic para ir a la sección).
- Causas con actividad reciente, con su estado.
- Agenda de hoy y de los próximos días.
- Accesos rápidos a sitios y códigos.
"""
from datetime import date, datetime, timedelta

from PyQt6.QtWidgets import (QLayout, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                             QFrame, QGridLayout, QSizePolicy)
from PyQt6.QtCore import Qt, QUrl, QSettings, QRect, QSize, QPoint
from PyQt6.QtGui import QDesktopServices

import base_datos
import estilos
from widgets import Tarjeta, etiqueta_estado, separador

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(d):
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"



class FilaQueSeParte(QLayout):
    """Pone los botones uno al lado del otro y pasa a la línea siguiente cuando no entran."""
    def __init__(self, espacio=8):
        super().__init__()
        self._items = []
        self._espacio = espacio

    def addItem(self, item):
        self._items.append(item)

    def addStretch(self, *_):
        pass

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, ancho):
        return self._ubicar(QRect(0, 0, ancho, 0), probar=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._ubicar(rect, probar=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        tam = QSize()
        for it in self._items:
            tam = tam.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return tam + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _ubicar(self, rect, probar):
        m = self.contentsMargins()
        zona = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, alto_fila = zona.x(), zona.y(), 0
        for it in self._items:
            tam = it.sizeHint()
            if x + tam.width() > zona.right() + 1 and alto_fila > 0:
                x = zona.x()
                y += alto_fila + self._espacio
                alto_fila = 0
            if not probar:
                it.setGeometry(QRect(QPoint(x, y), tam))
            x += tam.width() + self._espacio
            alto_fila = max(alto_fila, tam.height())
        return y + alto_fila - rect.y() + m.bottom()

class FilaClickeable(QFrame):
    def __init__(self, al_clic, tooltip="", parent=None):
        super().__init__(parent)
        self._al_clic = al_clic
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setStyleSheet(f"FilaClickeable {{ border: none; border-bottom: 1px solid {estilos.BORDE}; background: transparent; }}"
                           f"FilaClickeable:hover {{ background-color: {estilos.HOVER_FILA}; }}")

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._al_clic()
        super().mouseReleaseEvent(e)


class PanelInicio(QWidget):
    def __init__(self, abrir_expediente, ir_a, nuevo_expediente, configurar_accesos, parent=None):
        super().__init__(parent)
        self.setObjectName("pagina")
        self._abrir_expediente = abrir_expediente
        self._ir_a = ir_a
        self._nuevo_expediente = nuevo_expediente
        self._configurar_accesos = configurar_accesos

        externo = QVBoxLayout(self)
        externo.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        externo.addWidget(scroll)
        contenido = QWidget()
        contenido.setObjectName("pagina")
        scroll.setWidget(contenido)

        self.lay = QVBoxLayout(contenido)
        self.lay.setContentsMargins(28, 22, 28, 22)
        self.lay.setSpacing(16)

        # --- Encabezado ---
        cab = QHBoxLayout()
        textos = QVBoxLayout()
        textos.setSpacing(2)
        self.lbl_saludo = QLabel()
        estilos.rol(self.lbl_saludo, "display")
        self.lbl_fecha = QLabel()
        estilos.rol(self.lbl_fecha, "subtitulo")
        textos.addWidget(self.lbl_saludo)
        textos.addWidget(self.lbl_fecha)
        cab.addLayout(textos, 1)
        btn_nuevo = QPushButton("+  Nuevo expediente")
        btn_nuevo.setToolTip("Cargar la ficha de un expediente nuevo")
        estilos.variante(btn_nuevo, "primario")
        btn_nuevo.clicked.connect(self._nuevo_expediente)
        cab.addWidget(btn_nuevo, 0, Qt.AlignmentFlag.AlignTop)
        self.lay.addLayout(cab)

        # --- Tarjetas de resumen ---
        self.kpis = {}
        fila_kpi = QHBoxLayout()
        fila_kpi.setSpacing(12)
        for clave, titulo, destino, acento, ayuda in [
            ("activos", "Expedientes activos", "expedientes", False, "Todos los expedientes que no están archivados"),
            ("vencen_semana", "Vencen esta semana", "agenda", True, "Tareas pendientes de hoy a 7 días"),
            ("audiencias", "Audiencias próximas", "agenda", False, "Tareas con la palabra 'audiencia' en los próximos 30 días"),
            ("pendientes", "Tareas del mes", "agenda", False, "Tareas pendientes en los próximos 30 días"),
        ]:
            t = Tarjeta(clickeable=True, acento=acento)
            t.setToolTip(ayuda + ". Clic para ver.")
            l = QVBoxLayout(t)
            l.setContentsMargins(14, 10, 14, 10)
            l.setSpacing(0)
            lbl_t = QLabel(titulo)
            estilos.rol(lbl_t, "ayuda")
            lbl_n = QLabel("0")
            estilos.rol(lbl_n, "kpi", tono="acento" if acento else None)
            lbl_extra = QLabel("")
            estilos.rol(lbl_extra, "ayuda")
            l.addWidget(lbl_t)
            l.addWidget(lbl_n)
            l.addWidget(lbl_extra)
            t.clic.connect(lambda d=destino: self._ir_a(d))
            fila_kpi.addWidget(t)
            self.kpis[clave] = (lbl_n, lbl_extra)
        self.lay.addLayout(fila_kpi)

        # --- Causas recientes + agenda ---
        fila = QHBoxLayout()
        fila.setSpacing(12)

        self.t_causas = Tarjeta()
        lc = QVBoxLayout(self.t_causas)
        lc.setContentsMargins(0, 0, 0, 6)
        lc.setSpacing(0)
        lc.addLayout(self._cabecera_tarjeta("Causas recientes", "Ver todas", lambda: self._ir_a("expedientes")))
        self.lista_causas = QVBoxLayout()
        self.lista_causas.setSpacing(0)
        lc.addLayout(self.lista_causas)
        lc.addStretch()
        fila.addWidget(self.t_causas, 3)

        self.t_agenda = Tarjeta()
        la = QVBoxLayout(self.t_agenda)
        la.setContentsMargins(0, 0, 0, 6)
        la.setSpacing(0)
        la.addLayout(self._cabecera_tarjeta("Hoy", "Abrir agenda", lambda: self._ir_a("agenda")))
        self.lista_hoy = QVBoxLayout()
        self.lista_hoy.setSpacing(0)
        la.addLayout(self.lista_hoy)
        lbl_prox = QLabel("PRÓXIMOS DÍAS")
        estilos.rol(lbl_prox, "seccion")
        lbl_prox.setContentsMargins(14, 12, 14, 4)
        la.addWidget(lbl_prox)
        self.lista_proximos = QVBoxLayout()
        self.lista_proximos.setSpacing(0)
        la.addLayout(self.lista_proximos)
        la.addStretch()
        fila.addWidget(self.t_agenda, 2)
        self.lay.addLayout(fila, 1)

        # --- Accesos rápidos ---
        self.t_accesos = Tarjeta()
        lacc = QVBoxLayout(self.t_accesos)
        lacc.setContentsMargins(0, 0, 0, 10)
        lacc.addLayout(self._cabecera_tarjeta("Accesos rápidos", "Configurar", self._configurar_accesos))
        self.fila_accesos = FilaQueSeParte(8)
        self.fila_accesos.setContentsMargins(14, 4, 14, 0)
        lacc.addLayout(self.fila_accesos)
        self.lay.addWidget(self.t_accesos)

        self.refrescar()

    # ------------------------------------------
    def _cabecera_tarjeta(self, titulo, texto_link, accion):
        fila = QHBoxLayout()
        fila.setContentsMargins(14, 10, 14, 8)
        lbl = QLabel(titulo)
        estilos.rol(lbl, "titulo")
        fila.addWidget(lbl)
        fila.addStretch()
        if texto_link:
            link = QPushButton(texto_link)
            estilos.variante(link, "enlace")
            link.setCursor(Qt.CursorShape.PointingHandCursor)
            link.clicked.connect(accion)
            fila.addWidget(link)
        return fila

    @staticmethod
    def _vaciar(layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                w = item.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
            elif item.layout():
                PanelInicio._vaciar(item.layout())

    def _mensaje_vacio(self, layout, texto):
        lbl = QLabel(texto)
        estilos.rol(lbl, "ayuda")
        lbl.setContentsMargins(14, 8, 14, 8)
        layout.addWidget(lbl)

    # ------------------------------------------
    def refrescar(self):
        hoy = date.today()
        perfil = base_datos.obtener_perfil()
        hora = datetime.now().hour
        saludo = "Buenos días" if hora < 13 else ("Buenas tardes" if hora < 20 else "Buenas noches")
        nombre = (perfil.get("nombre") or "").strip()
        mensaje = (perfil.get("mensaje_bienvenida") or "").strip()
        if mensaje:
            primer_nombre = nombre.replace("Dr.", "").replace("Dra.", "").split(",")[-1].strip().split(" ")[0] if nombre else ""
            self.lbl_saludo.setText(mensaje.replace("{nombre}", primer_nombre or nombre))
        else:
            self.lbl_saludo.setText(f"{saludo}, {nombre}" if nombre else f"{saludo}")

        r = base_datos.resumen_inicio()
        detalle = f"{r['vencen_semana']} vencimiento{'s' if r['vencen_semana'] != 1 else ''} esta semana"
        if r["atrasadas"]:
            detalle += f" · {r['atrasadas']} tarea{'s' if r['atrasadas'] != 1 else ''} atrasada{'s' if r['atrasadas'] != 1 else ''}"
        self.lbl_fecha.setText(f"{fecha_larga(hoy)} · {detalle}")
        for clave, (lbl_n, lbl_extra) in self.kpis.items():
            lbl_n.setText(str(r.get(clave, 0)))
        self.kpis["vencen_semana"][1].setText(f"{r['atrasadas']} atrasadas" if r["atrasadas"] else "")

        self._pintar_causas()
        self._pintar_agenda(hoy)
        self._pintar_accesos()

    def _pintar_causas(self):
        self._vaciar(self.lista_causas)
        con_vencimiento = base_datos.expedientes_con_vencimiento(3)
        causas = base_datos.causas_recientes(8)
        if not causas:
            self._mensaje_vacio(self.lista_causas, "Todavía no hay expedientes. Cargá el primero con “Nuevo expediente”.")
            return
        for id_exp, nro, caratula, estado, juzgado, proximo in causas:
            juz = (juzgado or "").split("|")[-1].strip()
            fila = FilaClickeable(lambda i=id_exp: self._abrir_expediente(i), "Clic para abrir la carpeta")
            l = QHBoxLayout(fila)
            l.setContentsMargins(14, 7, 14, 7)
            textos = QVBoxLayout()
            textos.setSpacing(0)
            lbl_c = QLabel(caratula or "Sin carátula")
            lbl_c.setStyleSheet("font-weight: 600;")
            lbl_c.setMinimumWidth(10)
            lbl_c.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            meta = " · ".join(x for x in (nro, juz) if x)
            if proximo:
                meta += f"  —  Próximo paso: {proximo}"
            lbl_m = QLabel(meta)
            estilos.rol(lbl_m, "ayuda")
            lbl_m.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            textos.addWidget(lbl_c)
            textos.addWidget(lbl_m)
            l.addLayout(textos, 1)
            l.addWidget(etiqueta_estado("Vence plazo" if id_exp in con_vencimiento else estado))
            self.lista_causas.addWidget(fila)

    def _fila_tarea(self, t, mostrar_dia=False):
        fila = FilaClickeable(lambda i=t["id_exp"]: self._abrir_expediente(i) if i else self._ir_a("agenda"),
                              "Clic para abrir el expediente" if t["id_exp"] else "Clic para abrir la agenda")
        l = QHBoxLayout(fila)
        l.setContentsMargins(14, 6, 14, 6)
        l.setSpacing(10)
        cuando = (f"{t['dia'].day:02d}/{t['dia'].month:02d}" if mostrar_dia else t["hora"]) or "—"
        lbl_h = QLabel(cuando)
        estilos.rol(lbl_h, "ayuda")
        lbl_h.setFixedWidth(40)
        l.addWidget(lbl_h, 0, Qt.AlignmentFlag.AlignTop)

        desc = t["descripcion"].lower()
        if t["completada"]:
            color_linea, color_texto = estilos.CUMPLIDA_TEXTO, estilos.CUMPLIDA_TEXTO
        elif "audiencia" in desc:
            color_linea, color_texto = "#4B3F72", estilos.TEXTO
        elif any(p in desc for p in ("vence", "plazo", "traslado", "contestar")):
            color_linea, color_texto = estilos.CELESTE_MEDIO, estilos.AZUL_OSCURO
        else:
            color_linea, color_texto = estilos.BORDE_FUERTE, estilos.TEXTO
        bloque = QFrame()
        bloque.setStyleSheet(f"QFrame {{ border: none; border-left: 2px solid {color_linea};"
                             f"background: {estilos.CUMPLIDA_FONDO if t['completada'] else 'transparent'}; }}")
        lb = QVBoxLayout(bloque)
        lb.setContentsMargins(8, 1, 4, 1)
        lb.setSpacing(0)
        tachado = "text-decoration: line-through;" if t["completada"] else ""
        lbl_d = QLabel(t["descripcion"] or "Tarea")
        lbl_d.setWordWrap(True)
        lbl_d.setStyleSheet(f"border: none; color: {color_texto}; font-weight: 500; {tachado}")
        lb.addWidget(lbl_d)
        if t["caratula"]:
            lbl_e = QLabel(t["caratula"] + (" · cumplida" if t["completada"] else ""))
            lbl_e.setStyleSheet(f"border: none; color: {estilos.TEXTO_SUAVE}; font-size: 8pt;")
            lbl_e.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            lb.addWidget(lbl_e)
        l.addWidget(bloque, 1)
        return fila

    def _pintar_agenda(self, hoy):
        self._vaciar(self.lista_hoy)
        self._vaciar(self.lista_proximos)
        de_hoy = base_datos.tareas_entre(hoy, hoy)
        if not de_hoy:
            self._mensaje_vacio(self.lista_hoy, "Sin tareas para hoy.")
        for t in de_hoy:
            self.lista_hoy.addWidget(self._fila_tarea(t))
        proximas = base_datos.tareas_entre(hoy + timedelta(days=1), hoy + timedelta(days=7), incluir_cumplidas=False)
        if not proximas:
            self._mensaje_vacio(self.lista_proximos, "Nada pendiente en los próximos 7 días.")
        for t in proximas[:6]:
            self.lista_proximos.addWidget(self._fila_tarea(t, mostrar_dia=True))

    def _pintar_accesos(self):
        self._vaciar(self.fila_accesos)
        s = QSettings("IUSer", "Preferencias")
        for prefijo in ("web", "cod"):
            for i in range(1, 5):
                nom = str(s.value(f"{prefijo}{i}_nom", "") or "").replace("\n", " ").strip()
                url = str(s.value(f"{prefijo}{i}_url", "") or "").strip()
                if not nom or not url or url == "https://":
                    continue
                b = QPushButton(nom)
                estilos.variante(b, "chip")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.setToolTip(f"Abrir {url} en el navegador")
                b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
                self.fila_accesos.addWidget(b)
        self.fila_accesos.addStretch()
