"""
Carpeta del expediente: el legajo completo.

Todo lo que pasa en la causa queda en una sola lista ordenada por fecha:
  - Escritos (Word o editor interno)
  - Proveídos, cédulas y documentos del juzgado (archivos adjuntos)
  - Documental (PDF, fotos, planillas...)
  - Notas internas del estudio
Cada origen (Juzgado, Actor/a, Demandado/a, Otros, Interno) tiene su color y formato,
configurables desde el botón "Colores".
"""
import os
import traceback

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
                             QTreeWidgetItem, QLabel, QFrame, QMessageBox, QComboBox, QAbstractItemView,
                             QHeaderView)
from PyQt6.QtGui import QFont, QColor, QShortcut, QKeySequence, QDesktopServices, QBrush
from PyQt6.QtCore import QUrl, Qt

import base_datos
import estilos
import generador_docx
from text_editor import EditorProfesional
from dialogo_escrito_word import DialogoEscritoWord
from dialogo_movimiento import (DialogoNota, DialogoAdjunto, DialogoEditarMovimiento,
                                DialogoColores, icono_origen)

NOMBRE_TIPO = {"escrito": "Escrito", "word": "Escrito Word", "nota": "Nota", "adjunto": "Documento"}
FILTROS = [
    ("Todo el expediente", lambda m: True),
    ("Solo juzgado", lambda m: m["origen"] == "Juzgado"),
    ("Solo nuestra parte y contraria", lambda m: m["origen"] in ("Actor/a", "Demandado/a")),
    ("Solo documentos adjuntos", lambda m: m["tipo"] == "adjunto"),
    ("Solo notas internas", lambda m: m["tipo"] == "nota" or m["origen"] == "Interno"),
    ("Solo resaltados", lambda m: m["resaltado"] == 1),
]


def abrir_en_sistema(ruta):
    """Abre un archivo o carpeta con el programa predeterminado (Word, visor de PDF, Explorador)."""
    return QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))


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
    def __init__(self, id_exp, info_exp, callback_cerrar=None):
        super().__init__()
        try:
            self.id_exp = id_exp
            self.caratula = str(info_exp[0] or "Sin Carátula")
            self.callback_cerrar = callback_cerrar
            self.editor_abierto = None
            self.movimientos = []
            self.setWindowTitle(f"Carpeta: {info_exp[1]}")

            # Esc cierra la carpeta (vuelve a la pestaña anterior)
            QShortcut(QKeySequence("Esc"), self).activated.connect(self.close)
            # Atajos para cargar rápido
            QShortcut(QKeySequence("Ctrl+N"), self).activated.connect(self.nueva_nota)
            QShortcut(QKeySequence("Ctrl+D"), self).activated.connect(self.adjuntar)
            QShortcut(QKeySequence("Delete"), self).activated.connect(self.borrar_mov)

            layout = QVBoxLayout(self)
            layout.setContentsMargins(14, 14, 14, 14)
            layout.setSpacing(10)

            # --- Encabezado con la carátula ---
            cab = QFrame()
            cab.setObjectName("tarjeta")
            l_cab = QVBoxLayout(cab)
            l_cab.setContentsMargins(16, 12, 16, 12)
            lbl_caratula = QLabel(self.caratula)
            lbl_caratula.setWordWrap(True)
            lbl_caratula.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            estilos.rol(lbl_caratula, "titulo")
            lbl_nro = QLabel(f"Expediente N° {info_exp[1] or 'S/N'}")
            estilos.rol(lbl_nro, "subtitulo")
            l_cab.addWidget(lbl_caratula)
            l_cab.addWidget(lbl_nro)
            layout.addWidget(cab)

            # --- Barra: agregar al expediente ---
            barra = QHBoxLayout()
            barra.setSpacing(6)
            lbl_agregar = QLabel("AGREGAR")
            estilos.rol(lbl_agregar, "seccion")
            barra.addWidget(lbl_agregar)

            self.btn_escrito = QPushButton("Nuevo escrito")
            self.btn_escrito.setToolTip("Genera un escrito desde una plantilla, con los datos del expediente "
                                        "ya completos, y lo abre en Word.")
            estilos.variante(self.btn_escrito, "primario")
            self.btn_escrito.clicked.connect(self.nuevo_escrito_word)

            btn_doc = QPushButton("Documento / proveído")
            btn_doc.setToolTip("Agregar proveídos, cédulas, documental, PDF o fotos (Ctrl+D).\n"
                               "También podés arrastrar archivos sobre la lista.")
            estilos.variante(btn_doc, "suave")
            btn_doc.clicked.connect(lambda: self.adjuntar())

            btn_nota = QPushButton("Nota")
            btn_nota.setToolTip("Dejar una nota o recordatorio en el expediente (Ctrl+N)")
            estilos.variante(btn_nota, "suave")
            btn_nota.clicked.connect(self.nueva_nota)

            btn_interno = QPushButton("Escrito rápido")
            btn_interno.setToolTip("Redactar un texto corto con el editor interno de IUSer")
            btn_interno.clicked.connect(lambda: self.lanzar_editor())

            for b in (self.btn_escrito, btn_doc, btn_nota, btn_interno):
                barra.addWidget(b)
            barra.addStretch()

            self.cmb_filtro = QComboBox()
            self.cmb_filtro.addItems([f[0] for f in FILTROS])
            self.cmb_filtro.setToolTip("Mostrar solo una parte del expediente")
            self.cmb_filtro.currentIndexChanged.connect(self.pintar_lista)
            barra.addWidget(self.cmb_filtro)
            layout.addLayout(barra)

            # --- Lista de movimientos ---
            self.tree = ListaMovimientos(self.adjuntar)
            self.tree.setHeaderLabels(["Fecha", "Origen", "Tipo", "Movimiento", "ID"])
            self.tree.hideColumn(4)
            self.tree.setRootIsDecorated(False)
            self.tree.setUniformRowHeights(True)
            self.tree.setColumnWidth(0, 95)
            self.tree.setColumnWidth(1, 125)
            self.tree.setColumnWidth(2, 110)
            self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
            self.tree.header().setStretchLastSection(False)
            self.tree.setToolTip("Doble clic: abrir.  Arrastrá archivos acá para agregarlos al expediente.")
            self.tree.itemDoubleClicked.connect(lambda item, _col: self.abrir_mov(item))
            self.tree.itemSelectionChanged.connect(self._actualizar_detalle)
            layout.addWidget(self.tree, 1)

            # --- Detalle del movimiento seleccionado (texto de la nota, ruta del archivo) ---
            self.detalle = QLabel("")
            self.detalle.setWordWrap(True)
            self.detalle.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            estilos.rol(self.detalle, "ayuda")
            layout.addWidget(self.detalle)

            # --- Barra inferior: acciones sobre el seleccionado + leyenda de colores ---
            inferior = QHBoxLayout()
            btn_abrir = QPushButton("Abrir")
            btn_abrir.setToolTip("Abrir el movimiento seleccionado (doble clic hace lo mismo)")
            btn_abrir.clicked.connect(lambda: self.abrir_mov(self.tree.currentItem()))
            btn_editar = QPushButton("Editar datos")
            btn_editar.setToolTip("Cambiar nombre, fecha u origen del movimiento seleccionado")
            btn_editar.clicked.connect(self.editar_datos)
            btn_resaltar = QPushButton("Resaltar")
            btn_resaltar.setToolTip("Destaca el movimiento seleccionado con ★ (o lo vuelve a la normalidad)")
            estilos.variante(btn_resaltar, "alerta")
            btn_resaltar.clicked.connect(self.resaltar_mov)
            btn_borrar = QPushButton("Borrar")
            btn_borrar.setToolTip("Quitar el movimiento seleccionado del expediente (Supr)")
            estilos.variante(btn_borrar, "peligro")
            btn_borrar.clicked.connect(self.borrar_mov)
            for b in (btn_abrir, btn_editar, btn_resaltar, btn_borrar):
                inferior.addWidget(b)
            inferior.addStretch()

            self.leyenda = QHBoxLayout()
            self.leyenda.setSpacing(10)
            inferior.addLayout(self.leyenda)

            btn_colores = QPushButton("Colores")
            btn_colores.setToolTip("Elegir el color y formato de cada origen (Juzgado, partes, notas...)")
            btn_colores.clicked.connect(self.configurar_colores)
            inferior.addWidget(btn_colores)
            btn_carpeta = QPushButton("Abrir carpeta")
            btn_carpeta.setToolTip("Abre en el Explorador la carpeta con todos los archivos de este expediente")
            btn_carpeta.clicked.connect(lambda: abrir_en_sistema(generador_docx.carpeta_expediente(self.id_exp, self.caratula)))
            inferior.addWidget(btn_carpeta)
            layout.addLayout(inferior)

            self._pintar_leyenda()
            self.refrescar_movimientos()

        except Exception:
            QMessageBox.critical(self, "Error", f"Falló al abrir la carpeta:\n\n{traceback.format_exc()}")

    # ==========================================
    # LISTA
    # ==========================================
    def closeEvent(self, event):
        if self.callback_cerrar:
            self.callback_cerrar(self.id_exp)
        super().closeEvent(event)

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
        cache_estilos = {o: estilos.estilo_origen(o) for o in estilos.ORIGENES}
        for m in self.movimientos:
            if not filtro(m):
                continue
            origen = m["origen"] if m["origen"] in cache_estilos else "Otros"
            est = cache_estilos[origen]
            tipo = m["tipo"] or "escrito"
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
        self.tree.scrollToBottom() if not seleccionado else None
        self._actualizar_detalle()

    def _pintar_leyenda(self):
        while self.leyenda.count():
            w = self.leyenda.takeAt(0).widget()
            if w:
                w.deleteLater()
        for origen in estilos.ORIGENES:
            est = estilos.estilo_origen(origen)
            chip = QLabel(origen)
            chip.setToolTip(estilos.DESCRIPCION_ORIGEN.get(origen, ""))
            chip.setStyleSheet(f"background-color: {est['fondo']}; color: {est['texto']}; border: 1px solid {estilos.BORDE};"
                               f"border-radius: 9px; padding: 2px 8px; font-size: 8pt;"
                               f"font-weight: {'700' if est['negrita'] else '400'};"
                               f"font-style: {'italic' if est['cursiva'] else 'normal'};")
            self.leyenda.addWidget(chip)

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
        elif m["archivo"]:
            existe = "" if os.path.exists(m["archivo"]) else "   (no se encuentra el archivo)"
            self.detalle.setText(f"Archivo: {m['archivo']}{existe}")
        else:
            self.detalle.setText(f"{m['origen']} · {m['fecha']} · escrito del editor interno")

    # ==========================================
    # ACCIONES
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

    def editar_datos(self):
        m = self._mov_seleccionado()
        if m and DialogoEditarMovimiento(m, self).exec():
            self.refrescar_movimientos()

    def resaltar_mov(self):
        m = self._mov_seleccionado()
        if m:
            base_datos.actualizar_movimiento(m["id"], resaltado=0 if m["resaltado"] == 1 else 1)
            self.refrescar_movimientos()

    def borrar_mov(self):
        m = self._mov_seleccionado()
        if not m:
            return
        aviso = f"¿Quitar este movimiento del expediente?\n\n{m['titulo']}"
        if m["archivo"]:
            aviso += "\n\n(El archivo NO se borra: queda en la carpeta del expediente.)"
        if QMessageBox.question(self, "Borrar movimiento", aviso,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            conn = base_datos.conectar()
            conn.execute("DELETE FROM movimientos WHERE id=?", (m["id"],))
            conn.commit(); conn.close()
            self.refrescar_movimientos()

    def nueva_nota(self):
        if DialogoNota(self.id_exp, parent=self).exec():
            self.refrescar_movimientos()

    def adjuntar(self, rutas=None):
        if DialogoAdjunto(self.id_exp, self.caratula, rutas, self).exec():
            self.refrescar_movimientos()

    def configurar_colores(self):
        if DialogoColores(self).exec():
            self._pintar_leyenda()
            self.pintar_lista()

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
