"""Guía de organismos judiciales de Neuquén: búsqueda rápida de domicilio, teléfono y correo."""
import os

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTreeWidget, QTreeWidgetItem,
                             QLabel, QPushButton, QComboBox, QApplication, QHeaderView, QMessageBox)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices

import estilos
import juzgados


class DialogoOrganismos(QDialog):
    def __init__(self, parent=None, embebido=False):
        super().__init__(parent)
        self._embebido = embebido
        if embebido:
            # Se muestra como página dentro de la ventana principal, no como ventana aparte
            self.setWindowFlags(Qt.WindowType.Widget)
        self.setWindowTitle("Guía de organismos judiciales")
        self.resize(1000, 600)
        lay = QVBoxLayout(self)

        if embebido:
            titulo = QLabel("Guía judicial")
            estilos.rol(titulo, "display")
            lay.addWidget(titulo)
        fuente = QLabel(f"Fuente: {juzgados.fuente()}. Doble clic copia los datos del organismo.")
        estilos.rol(fuente, "ayuda")
        lay.addWidget(fuente)

        fila = QHBoxLayout()
        self.buscar = QLineEdit()
        self.buscar.setPlaceholderText("Buscar organismo, dirección, teléfono o correo...")
        self.buscar.setClearButtonEnabled(True)
        self.buscar.setToolTip("Filtra mientras escribís")
        estilos.rol(self.buscar, "buscador")
        self.buscar.textChanged.connect(self.filtrar)
        self.localidad = QComboBox()
        self.localidad.addItem("Todas las localidades")
        for loc in dict.fromkeys(o["localidad"] for o in juzgados.organismos()):
            self.localidad.addItem(loc)
        self.localidad.setToolTip("Filtrar por localidad")
        self.localidad.currentIndexChanged.connect(self.filtrar)
        fila.addWidget(self.buscar, 1)
        fila.addWidget(self.localidad)
        lay.addLayout(fila)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Localidad", "Fuero", "Organismo", "Domicilio", "Teléfono", "Correo"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setSortingEnabled(True)
        for col, ancho in enumerate([120, 150, 300, 200, 160]):
            self.tree.setColumnWidth(col, ancho)
        self.tree.header().setStretchLastSection(True)
        self.tree.itemDoubleClicked.connect(self.copiar)
        lay.addWidget(self.tree, 1)

        inferior = QHBoxLayout()
        btn_mail = QPushButton("Escribir correo")
        btn_mail.setToolTip("Abre tu programa de correo con la dirección del organismo seleccionado")
        btn_mail.clicked.connect(self.escribir_correo)
        btn_editar = QPushButton("Corregir la lista...")
        btn_editar.setToolTip("Abre tu copia editable de la guía (juzgados.json). Los cambios se ven al reiniciar IUSer.")
        btn_editar.clicked.connect(self.editar_lista)
        inferior.addWidget(btn_mail)
        inferior.addWidget(btn_editar)
        inferior.addStretch()
        if not embebido:
            cerrar = QPushButton("Cerrar")
            cerrar.clicked.connect(self.accept)
            inferior.addWidget(cerrar)
        lay.addLayout(inferior)

        for o in juzgados.organismos():
            item = QTreeWidgetItem([o["localidad"], o["fuero"], o["nombre"], o.get("domicilio", ""),
                                    o.get("telefono", ""), o.get("email", "")])
            item.setToolTip(2, o["nombre"])
            self.tree.addTopLevelItem(item)
        self.tree.sortItems(0, Qt.SortOrder.AscendingOrder)
        self.buscar.setFocus()

    def reject(self):
        # Esc no debe "cerrar" la guía cuando es una página de la ventana principal
        if not self._embebido:
            super().reject()

    def filtrar(self):
        texto = self.buscar.text().strip().lower()
        loc = self.localidad.currentText() if self.localidad.currentIndex() > 0 else None
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            contenido = " ".join(item.text(c) for c in range(6)).lower()
            visible = (not texto or texto in contenido) and (not loc or item.text(0) == loc)
            item.setHidden(not visible)

    def copiar(self, item, _col=None):
        datos = f"{item.text(2)}\n{item.text(3)} - {item.text(0)}\nTel: {item.text(4)}\n{item.text(5)}".strip()
        QApplication.clipboard().setText(datos)
        QMessageBox.information(self, "Copiado", "Los datos del organismo quedaron copiados.\nPegalos con Ctrl+V.")

    def escribir_correo(self):
        item = self.tree.currentItem()
        if item and item.text(5):
            QDesktopServices.openUrl(QUrl(f"mailto:{item.text(5).split(',')[0].strip()}"))

    def editar_lista(self):
        ruta = juzgados.editar_copia_usuario()
        QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))
