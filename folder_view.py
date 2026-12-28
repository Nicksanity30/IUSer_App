"""
Carpeta del expediente: el legajo completo, en tres pestañas.

MOVIMIENTOS: todo lo que pasa en la causa, ordenado por fecha:
  escritos (Word o editor interno), proveídos y documental adjuntos, notas internas,
  liquidaciones y separadores de etapa. Cada origen tiene su color (configurable).
PARTES: todas las partes con sus domicilios y letrados (carga rápida con autocompletado).
LIQUIDACIONES: planillas de cálculo guardadas en el expediente.
"""
import os
import html
import traceback

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
                             QTreeWidgetItem, QLabel, QFrame, QMessageBox, QComboBox, QAbstractItemView,
                             QHeaderView, QTabWidget, QApplication)
from PyQt6.QtGui import QFont, QColor, QShortcut, QKeySequence, QDesktopServices, QBrush
from PyQt6.QtCore import QUrl, Qt

import base_datos
import estilos
import formato
import generador_docx
import listados
import liquidaciones
import partes
import pdf_export
from text_editor import EditorProfesional, armar_html_impresion
from dialogo_escrito_word import DialogoEscritoWord
from dialogo_movimiento import (DialogoNota, DialogoAdjunto, DialogoEditarMovimiento,
                                DialogoColores, DialogoEtapa, icono_origen)
from dialogo_partes import DialogoParte
from dialogo_liquidacion import DialogoLiquidacion
from dialogo_listados import DialogoEtiquetas
from widgets import etiqueta_estado

NOMBRE_TIPO = {"escrito": "Escrito", "word": "Escrito Word", "nota": "Nota", "adjunto": "Documento",
               "liquidacion": "Liquidación", "etapa": "Etapa"}
FILTROS = [
    ("Todo el expediente", lambda m: True),
    ("Solo juzgado", lambda m: m["origen"] == "Juzgado"),
    ("Solo las partes", lambda m: m["origen"] in ("Actor/a", "Demandado/a")),
    ("Solo documentos adjuntos", lambda m: m["tipo"] == "adjunto"),
    ("Solo escritos", lambda m: m["tipo"] in ("escrito", "word")),
    ("Solo liquidaciones", lambda m: m["tipo"] == "liquidacion"),
    ("Solo notas internas", lambda m: m["tipo"] == "nota" or m["origen"] == "Interno"),
    ("Solo resaltados", lambda m: m["resaltado"] == 1),
]


def abrir_en_sistema(ruta):
    """Abre un archivo o carpeta con el programa predeterminado (Word, visor de PDF, Explorador)."""
    return QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))


def boton(texto, ayuda, accion, variante=None):
    b = QPushButton(texto)
    b.setToolTip(ayuda)
    b.clicked.connect(accion)
    if variante:
        estilos.variante(b, variante)
    b.setMinimumWidth(b.fontMetrics().horizontalAdvance(texto) + 34)
    return b


class ListaMovimientos(QTreeWidget):
    """Lista que acepta archivos arrastrados desde el Explorador."""
    def __init__(self, al_soltar_archivos):
        super().__init__()
        self._al_soltar = al_soltar_archivos
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        rutas = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        rutas = [r for r in rutas if os.path.isfile(r)]
        if rutas:
            e.acceptProposedAction()
            self._al_soltar(rutas)


class VentanaCarpeta(QWidget):
    def __init__(self, id_exp, info_exp, callback_cerrar=None, editar_ficha=None):
        super().__init__()
        try:
            self.id_exp = id_exp
            self.caratula = str(info_exp[0] or "Sin Carátula")
            self.nro_exp = str(info_exp[1] or "")
            self.callback_cerrar = callback_cerrar
            self.editar_ficha = editar_ficha
            self.editor_abierto = None
            self.movimientos = []
            self.setWindowTitle(f"Carpeta: {self.nro_exp}")

            QShortcut(QKeySequence("Esc"), self).activated.connect(self.close)
            QShortcut(QKeySequence("Ctrl+N"), self).activated.connect(self.nueva_nota)
            QShortcut(QKeySequence("Ctrl+D"), self).activated.connect(self.adjuntar)
            QShortcut(QKeySequence("Ctrl+E"), self).activated.connect(self.nueva_etapa)
            QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self.nueva_liquidacion)
            QShortcut(QKeySequence("Ctrl+P"), self).activated.connect(self.exportar_pdf)
            atajo_borrar = QShortcut(QKeySequence("Delete"), self)
            atajo_borrar.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            atajo_borrar.activated.connect(self.borrar_mov)

            layout = QVBoxLayout(self)
            layout.setContentsMargins(14, 14, 14, 14)
            layout.setSpacing(10)

            # --- Encabezado: carátula, número, juzgado, estado y etiquetas ---
            cab = QFrame()
            cab.setObjectName("tarjeta")
            l_cab = QHBoxLayout(cab)
            l_cab.setContentsMargins(16, 12, 16, 12)
            textos = QVBoxLayout()
            textos.setSpacing(2)
            self.lbl_caratula = QLabel(formato.caratula(self.caratula))
            self.lbl_caratula.setWordWrap(True)
            self.lbl_caratula.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            estilos.rol(self.lbl_caratula, "titulo")
            self.lbl_datos = QLabel()
            estilos.rol(self.lbl_datos, "subtitulo")
            self.lbl_datos.setWordWrap(True)
            textos.addWidget(self.lbl_caratula)
            textos.addWidget(self.lbl_datos)
            l_cab.addLayout(textos, 1)
            derecha = QVBoxLayout()
            self.caja_estado = QHBoxLayout()
            self.caja_estado.setSpacing(6)
            derecha.addLayout(self.caja_estado)
            derecha.addStretch()
            acciones_cab = QHBoxLayout()
            acciones_cab.addStretch()
            acciones_cab.addWidget(boton("Ficha", "Editar los datos del expediente", self._editar_ficha, "enlace"))
            acciones_cab.addWidget(boton("Etiquetas", "Etiquetas para armar listados", self.editar_etiquetas, "enlace"))
            acciones_cab.addWidget(boton("Carpeta de archivos", "Abre en el Explorador la carpeta de este expediente",
                                         lambda: abrir_en_sistema(generador_docx.carpeta_expediente(self.id_exp, self.caratula)),
                                         "enlace"))
            derecha.addLayout(acciones_cab)
            l_cab.addLayout(derecha)
            layout.addWidget(cab)

            self.pestanas = QTabWidget()
            self.pestanas.addTab(self._pestana_movimientos(), "Movimientos")
            self.pestanas.addTab(self._pestana_partes(), "Partes")
            self.pestanas.addTab(self._pestana_liquidaciones(), "Liquidaciones")
            layout.addWidget(self.pestanas, 1)

            self.refrescar_todo()
        except Exception:
            QMessageBox.critical(self, "Error", f"Falló al abrir la carpeta:\n\n{traceback.format_exc()}")

    # ==========================================
    # PESTAÑAS
    # ==========================================
    def _pestana_movimientos(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 8)
        lay.setSpacing(8)

        barra = QHBoxLayout()
        barra.setSpacing(6)
        lbl = QLabel("AGREGAR")
        estilos.rol(lbl, "seccion")
        barra.addWidget(lbl)
        barra.addWidget(boton("Nuevo escrito", "Escrito desde una plantilla, con los datos del expediente ya completos; se abre en Word",
                              self.nuevo_escrito_word, "primario"))
        barra.addWidget(boton("Documento", "Proveídos, cédulas, documental, PDF o fotos (Ctrl+D). "
                              "También podés arrastrar archivos sobre la lista.", lambda: self.adjuntar(), "suave"))
        barra.addWidget(boton("Nota", "Nota o recordatorio interno (Ctrl+N)", self.nueva_nota, "suave"))
        barra.addWidget(boton("Etapa", "Separador de etapa procesal (Ctrl+E)", self.nueva_etapa, "suave"))
        barra.addWidget(boton("Liquidación", "Planilla de cálculo con rubros e intereses (Ctrl+L)", self.nueva_liquidacion, "suave"))
        barra.addWidget(boton("Escrito rápido", "Texto corto con el editor interno de IUSer", lambda: self.lanzar_editor()))
        barra.addStretch()
        self.cmb_filtro = QComboBox()
        self.cmb_filtro.addItems([f[0] for f in FILTROS])
        self.cmb_filtro.setToolTip("Mostrar solo una parte del expediente (las etapas siempre se ven)")
        self.cmb_filtro.currentIndexChanged.connect(self.pintar_lista)
        barra.addWidget(self.cmb_filtro)
        lay.addLayout(barra)

        self.tree = ListaMovimientos(self.adjuntar)
        self.tree.setHeaderLabels(["Fecha", "Origen", "Tipo", "Movimiento", "ID"])
        self.tree.hideColumn(4)
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 95)
        self.tree.setColumnWidth(1, 125)
        self.tree.setColumnWidth(2, 110)
        self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setStretchLastSection(False)
        self.tree.setToolTip("Doble clic: abrir.  Arrastrá archivos acá para agregarlos al expediente.")
        self.tree.itemDoubleClicked.connect(lambda item, _col: self.abrir_mov(item))
        self.tree.itemSelectionChanged.connect(self._actualizar_detalle)
        lay.addWidget(self.tree, 1)

        self.detalle = QLabel("")
        self.detalle.setWordWrap(True)
        self.detalle.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        estilos.rol(self.detalle, "ayuda")
        lay.addWidget(self.detalle)

        self.leyenda = QHBoxLayout()
        self.leyenda.setSpacing(8)
        fila_leyenda = QHBoxLayout()
        fila_leyenda.addLayout(self.leyenda)
        fila_leyenda.addStretch()
        fila_leyenda.addWidget(boton("Colores", "Elegir el color y formato de cada origen", self.configurar_colores, "enlace"))
        lay.addLayout(fila_leyenda)

        inferior = QHBoxLayout()
        for texto, ayuda, accion, var in [
            ("Abrir", "Abrir el movimiento elegido (doble clic hace lo mismo)", lambda: self.abrir_mov(self.tree.currentItem()), None),
            ("Exportar PDF", "PDF del escrito elegido, listo para presentar (Ctrl+P)", self.exportar_pdf, None),
            ("Editar datos", "Cambiar nombre, fecha u origen del movimiento elegido", self.editar_datos, None),
            ("Resaltar", "Destaca el movimiento con ★ (o lo vuelve a la normalidad)", self.resaltar_mov, "alerta"),
            ("Borrar", "Quitar el movimiento elegido (Supr)", self.borrar_mov, "peligro"),
        ]:
            inferior.addWidget(boton(texto, ayuda, accion, var))
        inferior.addStretch()
        lay.addLayout(inferior)
        return w

    def _pestana_partes(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 8)
        barra = QHBoxLayout()
        barra.addWidget(boton("+ Agregar parte", "Actor, demandado, tercero, citado en garantía... con sus letrados",
                              lambda: self.agregar_parte(), "primario"))
        barra.addWidget(boton("Editar", "Editar la parte elegida y sus letrados", self.editar_parte))
        barra.addWidget(boton("Copiar datos", "Copia nombre, documento, domicilios y letrados de la parte elegida",
                              self.copiar_parte))
        barra.addWidget(boton("Quitar", "Quitar la parte elegida del expediente", self.quitar_parte, "peligro"))
        barra.addStretch()
        lay.addLayout(barra)
        self.tree_partes = QTreeWidget()
        self.tree_partes.setStyleSheet("QTreeWidget::item { padding: 6px 2px; }")
        self.tree_partes.setHeaderLabels(["Rol / carácter", "Nombre", "CUIT / DNI / Mat.", "Domicilio constituido",
                                          "Domicilio electrónico", "Contacto", "id"])
        self.tree_partes.hideColumn(6)
        self.tree_partes.setColumnWidth(0, 170)
        self.tree_partes.setColumnWidth(1, 230)
        self.tree_partes.setColumnWidth(2, 130)
        self.tree_partes.setColumnWidth(3, 200)
        self.tree_partes.setColumnWidth(4, 150)
        self.tree_partes.itemDoubleClicked.connect(lambda *_: self.editar_parte())
        lay.addWidget(self.tree_partes, 1)
        ayuda = QLabel("Los datos de las partes y sus letrados se usan en las plantillas: /// contraparte ///, "
                       "/// contraparte_letrado ///, /// contraparte_letrado_domicilio_electronico ///, etc.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)
        return w

    def _pestana_liquidaciones(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 8)
        barra = QHBoxLayout()
        barra.addWidget(boton("+ Nueva liquidación", "Planilla con capital, intereses, honorarios, pagos a cuenta y fórmulas",
                              self.nueva_liquidacion, "primario"))
        barra.addWidget(boton("Abrir", "Abrir y actualizar la liquidación elegida", self.abrir_liquidacion))
        barra.addWidget(boton("Duplicar", "Copia la liquidación elegida para actualizarla a otra fecha", self.duplicar_liquidacion))
        barra.addStretch()
        lay.addLayout(barra)
        self.tree_liq = QTreeWidget()
        self.tree_liq.setHeaderLabels(["Fecha", "Liquidación", "Total", "id"])
        self.tree_liq.hideColumn(3)
        self.tree_liq.setRootIsDecorated(False)
        self.tree_liq.setColumnWidth(0, 100)
        self.tree_liq.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tree_liq.header().setStretchLastSection(False)
        self.tree_liq.setColumnWidth(2, 160)
        self.tree_liq.itemDoubleClicked.connect(lambda *_: self.abrir_liquidacion())
        lay.addWidget(self.tree_liq, 1)
        return w

    # ==========================================
    # DATOS
    # ==========================================
    def closeEvent(self, event):
        if self.callback_cerrar:
            self.callback_cerrar(self.id_exp)
        super().closeEvent(event)

    def refrescar_todo(self):
        self._pintar_encabezado()
        self._pintar_leyenda()
        self.refrescar_movimientos()
        self.refrescar_partes()
        self.refrescar_liquidaciones()

    def _pintar_encabezado(self):
        conn = base_datos.conectar()
        try:
            e = conn.execute("SELECT caratula, nro_exp, juzgado, COALESCE(estado,'En trámite'), proximo_paso, "
                             "COALESCE(cliente_rol,'Actor/a') FROM expedientes WHERE id=?", (self.id_exp,)).fetchone()
        finally:
            conn.close()
        if not e:
            return
        self.caratula = e[0] or self.caratula
        self.lbl_caratula.setText(formato.caratula(self.caratula))
        self.lbl_caratula.setToolTip(self.caratula)
        juz = (e[2] or "").split("|")
        self.lbl_datos.setToolTip(juz[-1].strip() if juz else "")
        datos = [f"Expte. {e[1] or 'S/N'}", formato.juzgado(e[2]), f"Representamos: {e[5]}"]
        if e[4]:
            datos.append(f"Próximo paso: {e[4]}")
        self.lbl_datos.setText("  ·  ".join(x for x in datos if x))
        while self.caja_estado.count():
            w = self.caja_estado.takeAt(0).widget()
            if w:
                w.hide(); w.setParent(None); w.deleteLater()
        self.caja_estado.addStretch()
        vence = int(self.id_exp) in base_datos.expedientes_con_vencimiento(3)
        arriba = Qt.AlignmentFlag.AlignTop
        self.caja_estado.addWidget(etiqueta_estado("Vence plazo" if vence else e[3]), 0, arriba)
        nombres = {x["id"]: x for x in listados.etiquetas()}
        for id_e in listados.etiquetas_de(self.id_exp):
            if id_e in nombres:
                chip = QLabel(nombres[id_e]["nombre"])
                chip.setStyleSheet(f"background:{nombres[id_e]['color']}; border:1px solid {estilos.BORDE_FUERTE};"
                                   f"border-radius:10px; padding:1px 9px; font-size:8pt;")
                self.caja_estado.addWidget(chip, 0, arriba)

    def refrescar_movimientos(self):
        try:
            self.movimientos = base_datos.listar_movimientos(self.id_exp)
        except Exception:
            QMessageBox.critical(self, "Error de base de datos",
                                 f"No se pudieron cargar los movimientos:\n\n{traceback.format_exc()}")
            self.movimientos = []
        self.pintar_lista()

    def pintar_lista(self):
        seleccionado = self._id_seleccionado()
        filtro = FILTROS[self.cmb_filtro.currentIndex()][1]
        self.tree.clear()
        cache = {o: estilos.estilo_origen(o) for o in estilos.ORIGENES}
        for m in self.movimientos:
            tipo = m["tipo"] or "escrito"
            if tipo == "etapa":
                item = QTreeWidgetItem([f"{m['titulo'] or 'ETAPA'}    ·    desde {m['fecha'] or ''}", "", "", "", str(m["id"])])
                self.tree.addTopLevelItem(item)
                item.setFirstColumnSpanned(True)
                f = item.font(0)
                f.setBold(True)
                f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
                item.setFont(0, f)
                item.setForeground(0, QBrush(QColor(estilos.TINTA)))
                item.setBackground(0, QBrush(QColor("#E9EBEE")))
                item.setToolTip(0, "Separador de etapa. Doble clic para editarlo.")
                if seleccionado and str(m["id"]) == seleccionado:
                    self.tree.setCurrentItem(item)
                continue
            if not filtro(m):
                continue
            origen = m["origen"] if m["origen"] in cache else "Otros"
            est = cache[origen]
            nombre_tipo = NOMBRE_TIPO.get(tipo, "Escrito")
            if tipo == "adjunto":
                nombre_tipo = generador_docx.tipo_de_archivo(m["archivo"])
            titulo = m["titulo"] or "Sin título"
            if m["resaltado"] == 1:
                titulo = "★  " + titulo
            item = QTreeWidgetItem([m["fecha"] or "", m["origen"] or "Otros", nombre_tipo, titulo, str(m["id"])])
            item.setIcon(1, icono_origen(origen))
            fondo, texto = QBrush(QColor(est["fondo"])), QBrush(QColor(est["texto"]))
            for col in range(4):
                item.setBackground(col, fondo)
                item.setForeground(col, texto)
                f = item.font(col)
                f.setBold(est["negrita"] or m["resaltado"] == 1)
                f.setItalic(est["cursiva"])
                item.setFont(col, f)
            if m["resaltado"] == 1:
                item.setForeground(3, QBrush(QColor(estilos.RESALTADO_TEXTO)))
            if tipo == "nota" and m["contenido"]:
                item.setToolTip(3, m["contenido"])
            elif m["archivo"]:
                item.setToolTip(3, m["archivo"])
            self.tree.addTopLevelItem(item)
            if seleccionado and str(m["id"]) == seleccionado:
                self.tree.setCurrentItem(item)
        if not seleccionado:
            self.tree.scrollToBottom()
        self._actualizar_detalle()

    def _pintar_leyenda(self):
        while self.leyenda.count():
            w = self.leyenda.takeAt(0).widget()
            if w:
                w.hide(); w.setParent(None); w.deleteLater()
        for origen in estilos.ORIGENES:
            est = estilos.estilo_origen(origen)
            chip = QLabel(origen)
            chip.setToolTip(estilos.DESCRIPCION_ORIGEN.get(origen, ""))
            chip.setStyleSheet(f"background-color: {est['fondo']}; color: {est['texto']}; border: 1px solid {estilos.BORDE};"
                               f"border-radius: 9px; padding: 2px 8px; font-size: 8pt;"
                               f"font-weight: {'700' if est['negrita'] else '400'};"
                               f"font-style: {'italic' if est['cursiva'] else 'normal'};")
            self.leyenda.addWidget(chip)

    def refrescar_partes(self):
        self.tree_partes.clear()
        for p in partes.listar(self.id_exp):
            contacto = " · ".join(x for x in (p.get("telefono"), p.get("email")) if x)
            rol = p["rol"] + ("  (principal)" if p.get("principal") else "")
            item = QTreeWidgetItem([rol, p["nombre"], p.get("documento") or "", p.get("domicilio_constituido") or p.get("domicilio_real") or "",
                                    p.get("domicilio_electronico") or "", contacto, str(p["id"])])
            f = item.font(1)
            f.setBold(True)
            item.setFont(1, f)
            for r in p["representantes"]:
                c = " · ".join(x for x in (r.get("telefono"), r.get("email")) if x)
                hijo = QTreeWidgetItem([r.get("caracter") or "Letrado/a", r["nombre"], f"Mat. {r['matricula']}" if r.get("matricula") else "",
                                        r.get("domicilio_constituido") or "", r.get("domicilio_electronico") or "", c, str(p["id"])])
                for col in range(6):
                    hijo.setForeground(col, QBrush(QColor(estilos.TEXTO_SUAVE)))
                item.addChild(hijo)
            self.tree_partes.addTopLevelItem(item)
            item.setExpanded(True)

    def refrescar_liquidaciones(self):
        self.tree_liq.clear()
        for l in liquidaciones.listar(self.id_exp):
            item = QTreeWidgetItem([l["fecha"] or "", l["titulo"] or "Liquidación", liquidaciones.moneda(l["total"]), str(l["id"])])
            item.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tree_liq.addTopLevelItem(item)

    def _id_seleccionado(self):
        item = self.tree.currentItem() if hasattr(self, "tree") else None
        return item.text(4) if item else None

    def _mov_seleccionado(self, avisar=True):
        id_mov = self._id_seleccionado()
        if not id_mov:
            if avisar:
                QMessageBox.information(self, "Seleccioná un movimiento", "Primero elegí un movimiento de la lista.")
            return None
        return base_datos.obtener_movimiento(id_mov)

    def _actualizar_detalle(self):
        m = self._mov_seleccionado(avisar=False)
        if not m:
            self.detalle.setText("Seleccioná un movimiento para ver su detalle.")
            return
        if m["tipo"] == "nota":
            self.detalle.setText(f"Nota: {m['contenido'] or m['titulo']}")
        elif m["tipo"] == "etapa":
            self.detalle.setText(f"Separador de etapa desde el {m['fecha']}.")
        elif m["tipo"] == "liquidacion":
            self.detalle.setText("Liquidación guardada. Doble clic para abrirla, actualizarla o exportarla.")
        elif m["archivo"]:
            existe = "" if os.path.exists(m["archivo"]) else "   (no se encuentra el archivo)"
            self.detalle.setText(f"Archivo: {m['archivo']}{existe}")
        else:
            self.detalle.setText(f"{m['origen']} · {m['fecha']} · escrito del editor interno")

    # ==========================================
    # ACCIONES SOBRE MOVIMIENTOS
    # ==========================================
    def abrir_mov(self, item):
        if not item:
            return
        m = base_datos.obtener_movimiento(item.text(4))
        if not m:
            return
        if m["tipo"] == "nota":
            if DialogoNota(self.id_exp, m, self).exec():
                self.refrescar_movimientos()
            return
        if m["tipo"] == "etapa":
            if DialogoEtapa(self.id_exp, m, self).exec():
                self.refrescar_todo()
            return
        if m["tipo"] == "liquidacion":
            id_liq = liquidaciones.id_por_movimiento(m["id"])
            if id_liq and DialogoLiquidacion(self.id_exp, self.caratula, id_liq, self).exec():
                self.refrescar_movimientos()
                self.refrescar_liquidaciones()
            return
        if m["archivo"]:
            if os.path.exists(m["archivo"]):
                if not abrir_en_sistema(m["archivo"]):
                    QMessageBox.warning(self, "No se pudo abrir", "No hay un programa instalado para abrir este tipo de archivo.")
            else:
                QMessageBox.warning(self, "Archivo no encontrado",
                                    f"No se encontró el archivo:\n{m['archivo']}\n\n"
                                    "Puede haber sido movido o renombrado desde el Explorador.")
            return
        self.lanzar_editor(str(m["id"]))

    def exportar_pdf(self):
        """PDF del escrito elegido: Word → PDF con Word o LibreOffice; editor interno → PDF con membrete."""
        m = self._mov_seleccionado()
        if not m:
            return
        if m["tipo"] == "liquidacion":
            id_liq = liquidaciones.id_por_movimiento(m["id"])
            if id_liq:
                dlg = DialogoLiquidacion(self.id_exp, self.caratula, id_liq, self)
                dlg.exportar_pdf()
            return
        archivo = m.get("archivo") or ""
        if archivo.lower().endswith((".docx", ".doc", ".odt", ".rtf")):
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                ok, resultado = pdf_export.docx_a_pdf(archivo)
            finally:
                QApplication.restoreOverrideCursor()
            if ok:
                abrir_en_sistema(resultado)
            else:
                QMessageBox.warning(self, "No se pudo convertir", resultado)
            return
        if archivo.lower().endswith(".pdf"):
            abrir_en_sistema(archivo)
            return
        if m["tipo"] == "escrito":
            carpeta = generador_docx.carpeta_expediente(self.id_exp, self.caratula)
            fecha = (m["fecha"] or "").split("/")
            prefijo = f"{fecha[2]}-{fecha[1]}-{fecha[0]}" if len(fecha) == 3 else ""
            ruta = os.path.join(carpeta, f"{prefijo} - {generador_docx._limpiar_nombre(m['titulo'])}.pdf".strip(" -"))
            import rutas
            css = QUrl.fromLocalFile(os.path.join(rutas.ASSETS, "quill", "quill.snow.css")).toString()
            documento = armar_html_impresion(m["contenido"] or "", base_datos.obtener_perfil(), css)

            def listo(ok, r):
                if ok:
                    abrir_en_sistema(r)
                else:
                    QMessageBox.critical(self, "Error", "No se pudo generar el PDF.")
            pdf_export.html_a_pdf(documento, ruta, listo)
            return
        QMessageBox.information(self, "Exportar PDF", "Este movimiento no es un escrito: no hay nada para exportar.")

    def editar_datos(self):
        m = self._mov_seleccionado()
        if not m:
            return
        if m["tipo"] == "etapa":
            ok = DialogoEtapa(self.id_exp, m, self).exec()
        else:
            ok = DialogoEditarMovimiento(m, self).exec()
        if ok:
            self.refrescar_movimientos()

    def resaltar_mov(self):
        m = self._mov_seleccionado()
        if m:
            base_datos.actualizar_movimiento(m["id"], resaltado=0 if m["resaltado"] == 1 else 1)
            self.refrescar_movimientos()

    def borrar_mov(self):
        if self.pestanas.currentIndex() != 0:
            return
        m = self._mov_seleccionado()
        if not m:
            return
        aviso = f"¿Quitar este movimiento del expediente?\n\n{m['titulo']}"
        if m["archivo"]:
            aviso += "\n\n(El archivo NO se borra: queda en la carpeta del expediente.)"
        if m["tipo"] == "liquidacion":
            aviso += "\n\n(La liquidación también se borra.)"
        if QMessageBox.question(self, "Borrar movimiento", aviso,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = base_datos.conectar()
            conn.execute("DELETE FROM movimientos WHERE id=?", (m["id"],))
            if m["tipo"] == "liquidacion":
                conn.execute("DELETE FROM liquidaciones WHERE id_mov=?", (m["id"],))
            conn.commit(); conn.close()
            self.refrescar_movimientos()
            self.refrescar_liquidaciones()

    def nueva_nota(self):
        if DialogoNota(self.id_exp, parent=self).exec():
            self.refrescar_movimientos()

    def nueva_etapa(self):
        if DialogoEtapa(self.id_exp, parent=self).exec():
            self.refrescar_todo()

    def adjuntar(self, rutas=None):
        if DialogoAdjunto(self.id_exp, self.caratula, rutas, self).exec():
            self.refrescar_movimientos()

    def configurar_colores(self):
        if DialogoColores(self).exec():
            self._pintar_leyenda()
            self.pintar_lista()

    def editar_etiquetas(self):
        if DialogoEtiquetas(self.id_exp, self).exec():
            self._pintar_encabezado()

    def _editar_ficha(self):
        if self.editar_ficha:
            self.editar_ficha(self.id_exp)
        self.refrescar_todo()

    def nuevo_escrito_word(self):
        dlg = DialogoEscritoWord(self.id_exp, self.caratula, self)
        if dlg.exec() and dlg.ruta_generada:
            self.refrescar_movimientos()
            abierto = abrir_en_sistema(dlg.ruta_generada)
            if dlg.faltantes:
                QMessageBox.information(self, "Datos para completar",
                    "El escrito se generó, pero estos datos no estaban cargados y quedaron marcados "
                    "como /// variable /// para completarlos en Word:\n\n• " + "\n• ".join(dlg.faltantes))
            if not abierto:
                QMessageBox.warning(self, "No se pudo abrir",
                    "El escrito se guardó, pero no hay un programa para abrir .docx.\n"
                    "Instale Microsoft Word o LibreOffice (gratuito).")

    def lanzar_editor(self, id_mov=None):
        self.editor_abierto = EditorProfesional(self.id_exp, id_mov, callback_actualizar=self.refrescar_movimientos)
        self.editor_abierto.show()

    # ==========================================
    # PARTES
    # ==========================================
    def _parte_elegida(self):
        item = self.tree_partes.currentItem()
        if not item:
            QMessageBox.information(self, "Elegí una parte", "Primero elegí una parte de la lista.")
            return None
        id_p = int(item.text(6))
        return next((p for p in partes.listar(self.id_exp) if p["id"] == id_p), None)

    def agregar_parte(self, rol=None):
        conn = base_datos.conectar()
        fila = conn.execute("SELECT COALESCE(cliente_rol,'Actor/a') FROM expedientes WHERE id=?", (self.id_exp,)).fetchone()
        conn.close()
        sugerido = rol or ("Demandado/a" if (fila and fila[0] == "Actor/a") else "Actor/a")
        if DialogoParte(self.id_exp, None, sugerido, self).exec():
            self.refrescar_partes()

    def editar_parte(self):
        p = self._parte_elegida()
        if p and DialogoParte(self.id_exp, p, p["rol"], self).exec():
            self.refrescar_partes()
            self._pintar_encabezado()

    def quitar_parte(self):
        p = self._parte_elegida()
        if p and QMessageBox.question(self, "Quitar parte", f"¿Quitar a {p['nombre']} y sus letrados de este expediente?") \
                == QMessageBox.StandardButton.Yes:
            partes.borrar_parte(p["id"])
            self.refrescar_partes()

    def copiar_parte(self):
        p = self._parte_elegida()
        if not p:
            return
        lineas = [f"{p['nombre']} ({p['rol']})"]
        for k, t in (("documento", "CUIT/DNI"), ("domicilio_real", "Domicilio real"),
                     ("domicilio_constituido", "Domicilio constituido"), ("domicilio_electronico", "Domicilio electrónico")):
            if p.get(k):
                lineas.append(f"{t}: {p[k]}")
        for r in p["representantes"]:
            lineas.append(f"{r.get('caracter') or 'Letrado/a'}: {r['nombre']}" + (f", Mat. {r['matricula']}" if r.get("matricula") else "")
                          + (f", dom. electrónico {r['domicilio_electronico']}" if r.get("domicilio_electronico") else ""))
        QApplication.clipboard().setText("\n".join(lineas))

    # ==========================================
    # LIQUIDACIONES
    # ==========================================
    def nueva_liquidacion(self):
        if DialogoLiquidacion(self.id_exp, self.caratula, None, self).exec():
            self.refrescar_movimientos()
            self.refrescar_liquidaciones()
            self.pestanas.setCurrentIndex(2)

    def _liq_elegida(self):
        item = self.tree_liq.currentItem()
        if not item:
            QMessageBox.information(self, "Elegí una liquidación", "Primero elegí una liquidación de la lista.")
            return None
        return int(item.text(3))

    def abrir_liquidacion(self):
        id_liq = self._liq_elegida()
        if id_liq and DialogoLiquidacion(self.id_exp, self.caratula, id_liq, self).exec():
            self.refrescar_movimientos()
            self.refrescar_liquidaciones()

    def duplicar_liquidacion(self):
        id_liq = self._liq_elegida()
        if not id_liq:
            return
        original = liquidaciones.obtener(id_liq)
        from datetime import date
        datos = dict(original["datos"], fecha_calculo=date.today().strftime("%d/%m/%Y"))
        filas, total = liquidaciones.calcular(datos.get("filas") or [], datos["fecha_calculo"])
        nuevo = liquidaciones.guardar(self.id_exp, f"{original['titulo']} (actualizada)", datos, total)
        self.refrescar_movimientos()
        self.refrescar_liquidaciones()
        if DialogoLiquidacion(self.id_exp, self.caratula, nuevo, self).exec():
            self.refrescar_movimientos()
            self.refrescar_liquidaciones()
