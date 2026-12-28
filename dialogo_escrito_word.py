"""Ventana para elegir una plantilla Word y generar el escrito del expediente."""
import os
import traceback

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
                             QPushButton, QLabel, QLineEdit, QComboBox, QMessageBox, QFormLayout)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices

import base_datos
import estilos
import generador_docx
import rutas

EN_BLANCO = "__en_blanco__"


class DialogoEscritoWord(QDialog):
    def __init__(self, id_exp, caratula, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.caratula = caratula
        self.ruta_generada = None
        self.faltantes = []

        self.setWindowTitle("Nuevo escrito")
        self.resize(620, 460)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(f"<b>Expediente:</b> {caratula}"))
        layout.addWidget(QLabel("Elegí la plantilla (doble clic o Enter para generar):"))

        self.lista = QListWidget()
        self.lista.setToolTip("Plantillas guardadas en Documentos\\IUSer\\Plantillas Word.\n"
                              "Podés editarlas en Word y agregar nuevas: aparecen acá automáticamente.")
        self.lista.currentItemChanged.connect(self._al_elegir)
        self.lista.itemDoubleClicked.connect(lambda _: self.generar())
        layout.addWidget(self.lista)

        self.lbl_variables = QLabel("")
        self.lbl_variables.setWordWrap(True)
        layout.addWidget(self.lbl_variables)

        form = QFormLayout()
        self.ent_titulo = QLineEdit()
        self.ent_titulo.setPlaceholderText("Ej.: Contesta traslado de la liquidación")
        self.ent_titulo.setToolTip("Cómo se va a ver este escrito en el expediente (y el nombre del archivo).\n"
                                   "Por defecto es el nombre de la plantilla: escribí el que quieras.")
        self.ent_titulo.textEdited.connect(lambda _: setattr(self, "_titulo_editado", True))
        self._titulo_editado = False
        from dialogo_movimiento import combo_origen
        self.cmb_origen = combo_origen("Actor/a")
        form.addRow("Nombre del movimiento:", self.ent_titulo)
        form.addRow("Origen:", self.cmb_origen)
        layout.addLayout(form)

        botones = QHBoxLayout()
        btn_plantillas = QPushButton("Carpeta de plantillas")
        btn_plantillas.setToolTip("Abre la carpeta para editar o agregar plantillas en Word.")
        btn_plantillas.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(rutas.CARPETA_PLANTILLAS_WORD)))
        btn_recargar = QPushButton("↻")
        btn_recargar.setToolTip("Volver a leer la carpeta de plantillas (si agregaste una nueva).")
        btn_recargar.setFixedWidth(40)
        btn_recargar.clicked.connect(self.cargar_plantillas)
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.setToolTip("Cerrar sin generar nada (Esc).")
        btn_cancelar.clicked.connect(self.reject)
        self.btn_generar = QPushButton("Generar y abrir")
        self.btn_generar.setToolTip("Crea el .docx con los datos del expediente, lo registra como movimiento y lo abre (Enter).")
        estilos.variante(self.btn_generar, "primario")
        self.btn_generar.setDefault(True)  # Enter = aceptar ; Esc = cancelar (comportamiento de QDialog)
        self.btn_generar.clicked.connect(self.generar)
        botones.addWidget(btn_plantillas)
        botones.addWidget(btn_recargar)
        botones.addStretch()
        botones.addWidget(btn_cancelar)
        botones.addWidget(self.btn_generar)
        layout.addLayout(botones)

        self.cargar_plantillas()

    def cargar_plantillas(self):
        self.lista.clear()
        generador_docx.instalar_plantillas_de_fabrica()
        for nombre, ruta in generador_docx.listar_plantillas():
            item = QListWidgetItem(nombre)
            item.setData(Qt.ItemDataRole.UserRole, ruta)
            item.setToolTip(ruta)
            self.lista.addItem(item)
        blanco = QListWidgetItem("Documento en blanco")
        blanco.setData(Qt.ItemDataRole.UserRole, EN_BLANCO)
        blanco.setToolTip("Un documento Word vacío, guardado en la carpeta del expediente.")
        self.lista.addItem(blanco)
        self.lista.setCurrentRow(0)
        self.lista.setFocus()
        self.ent_titulo.selectAll()

    def _al_elegir(self, item, _anterior=None):
        if not item:
            return
        ruta = item.data(Qt.ItemDataRole.UserRole)
        if ruta == EN_BLANCO:
            if not self._titulo_editado:
                self.ent_titulo.setText("Escrito")
            self.lbl_variables.setText("")
            return
        if not self._titulo_editado:
            self.ent_titulo.setText(os.path.splitext(os.path.basename(ruta))[0])
        try:
            usadas = generador_docx.variables_de_plantilla(ruta)
            ctx = base_datos.obtener_contexto(self.id_exp)
            sin_dato = [v for v in usadas if v not in ctx]
            texto = "Usa: " + (", ".join(usadas) if usadas else "ninguna variable")
            if sin_dato:
                texto += f"<br><span style='color:#b26a00'>Sin dato cargado: {', '.join(sin_dato)}</span>"
            self.lbl_variables.setText(texto)
        except Exception as e:
            self.lbl_variables.setText(f"<span style='color:#c62828'>No se pudo leer la plantilla: {e}</span>")

    def generar(self):
        item = self.lista.currentItem()
        if not item:
            return
        titulo = self.ent_titulo.text().strip() or "Escrito"
        ruta = item.data(Qt.ItemDataRole.UserRole)
        try:
            ruta_salida, faltantes = generador_docx.generar_escrito(
                None if ruta == EN_BLANCO else ruta, self.id_exp, self.caratula, titulo,
                base_datos.obtener_contexto(self.id_exp))
            base_datos.registrar_escrito_word(self.id_exp, titulo, ruta_salida, self.cmb_origen.currentText())
        except PermissionError:
            QMessageBox.critical(self, "Archivo en uso",
                                 "No se pudo leer la plantilla o guardar el escrito.\n"
                                 "Cerrá la plantilla en Word e intentá de nuevo.")
            return
        except Exception:
            QMessageBox.critical(self, "Error", f"No se pudo generar el escrito:\n\n{traceback.format_exc()}")
            return
        self.ruta_generada = ruta_salida
        self.faltantes = faltantes
        self.accept()
