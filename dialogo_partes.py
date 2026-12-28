"""
Carga rápida de una parte y sus letrados.
Al escribir el nombre de alguien que ya apareció en otra causa (una aseguradora, un banco,
el estudio contrario), IUSer ofrece completarlo con los datos de la última vez.
"""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox,
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QCompleter, QMessageBox,
                             QCheckBox, QAbstractItemView)
from PyQt6.QtCore import Qt

import estilos
import partes

COLS_REPR = [("nombre", "Letrado/a"), ("caracter", "Carácter"), ("matricula", "Matrícula"),
             ("domicilio_constituido", "Dom. constituido"), ("domicilio_electronico", "Dom. electrónico"),
             ("telefono", "Teléfono"), ("email", "Email")]


def completador(nombres):
    c = QCompleter(nombres)
    c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    c.setFilterMode(Qt.MatchFlag.MatchContains)
    return c


def campo_cuit():
    """Campo de CUIT/DNI que se valida mientras se escribe."""
    w = QLineEdit()
    w.setPlaceholderText("CUIT, CUIL o DNI")

    def validar():
        ok, msg = partes.validar_cuit(w.text())
        if ok:
            w.setStyleSheet("")
            w.setToolTip(msg or "CUIT, CUIL o DNI")
        else:
            w.setStyleSheet(f"border: 1px solid {estilos.PELIGRO_TEXTO}; background: {estilos.PELIGRO_FONDO};")
            w.setToolTip(msg)
    w.textChanged.connect(lambda _: validar())
    w.editingFinished.connect(lambda: w.setText(partes.formatear_cuit(w.text())) if partes.validar_cuit(w.text())[0] else None)
    return w


class DialogoParte(QDialog):
    def __init__(self, id_exp, parte=None, rol_sugerido="Demandado/a", parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.parte = parte
        self.setWindowTitle("Editar parte" if parte else "Agregar parte")
        self.resize(900, 600)
        lay = QVBoxLayout(self)

        ayuda = QLabel("Si la parte o sus letrados ya aparecieron en otra causa, empezá a escribir el nombre "
                       "y elegilo de la lista: el resto se completa solo.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)

        form = QFormLayout()
        self.cmb_rol = QComboBox()
        self.cmb_rol.setEditable(True)
        self.cmb_rol.addItems(partes.ROLES)
        self.cmb_rol.setCurrentText((parte or {}).get("rol") or rol_sugerido)
        self.ent_nombre = QLineEdit()
        self.ent_nombre.setPlaceholderText("Apellido, Nombre  /  Razón social")
        self.ent_nombre.setCompleter(completador(partes.nombres_conocidos("parte")))
        self.ent_nombre.completer().activated.connect(self._autocompletar_parte)
        self.ent_doc = campo_cuit()
        self.campos = {}
        for clave, etiqueta, ejemplo in [("domicilio_real", "Domicilio real:", "Calle 123, Localidad"),
                                         ("domicilio_constituido", "Domicilio constituido:", ""),
                                         ("domicilio_electronico", "Domicilio electrónico:", "CUIT del letrado o casilla"),
                                         ("localidad", "Localidad:", ""), ("telefono", "Teléfono:", ""), ("email", "Email:", "")]:
            w = QLineEdit()
            w.setPlaceholderText(ejemplo)
            self.campos[clave] = w
        self.chk_principal = QCheckBox("Parte principal (aparece en la ficha y en la carátula)")
        form.addRow("Rol:", self.cmb_rol)
        form.addRow("Nombre:", self.ent_nombre)
        form.addRow("CUIT / DNI:", self.ent_doc)
        fila = QHBoxLayout()
        fila.addWidget(self.campos["domicilio_real"], 2)
        fila.addWidget(QLabel("Localidad:"))
        fila.addWidget(self.campos["localidad"], 1)
        form.addRow("Domicilio real:", fila)
        form.addRow("Domicilio constituido:", self.campos["domicilio_constituido"])
        form.addRow("Domicilio electrónico:", self.campos["domicilio_electronico"])
        fila = QHBoxLayout()
        fila.addWidget(self.campos["telefono"])
        fila.addWidget(QLabel("Email:"))
        fila.addWidget(self.campos["email"])
        form.addRow("Teléfono:", fila)
        form.addRow("", self.chk_principal)
        lay.addLayout(form)

        lbl = QLabel("LETRADOS / REPRESENTANTES")
        estilos.rol(lbl, "seccion")
        lay.addWidget(lbl)
        self.tabla = QTableWidget(0, len(COLS_REPR))
        self.tabla.setHorizontalHeaderLabels([c[1] for c in COLS_REPR])
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i, ancho in enumerate([0, 150, 90, 170, 130, 100, 150]):
            if ancho:
                self.tabla.setColumnWidth(i, ancho)
        lay.addWidget(self.tabla, 1)

        fila = QHBoxLayout()
        self.ent_buscar_letrado = QLineEdit()
        self.ent_buscar_letrado.setPlaceholderText("Buscar un letrado ya cargado en otra causa...")
        self.ent_buscar_letrado.setCompleter(completador(partes.nombres_conocidos("representante")))
        self.ent_buscar_letrado.completer().activated.connect(self._agregar_letrado_conocido)
        b_nuevo = QPushButton("+ Letrado nuevo")
        b_nuevo.clicked.connect(lambda: self._agregar_fila_repr({"caracter": "Apoderado/a y patrocinante"}, editar=True))
        b_quitar = QPushButton("Quitar letrado")
        b_quitar.clicked.connect(lambda: self.tabla.removeRow(self.tabla.currentRow()) if self.tabla.currentRow() >= 0 else None)
        fila.addWidget(self.ent_buscar_letrado, 1)
        fila.addWidget(b_nuevo)
        fila.addWidget(b_quitar)
        lay.addLayout(fila)

        botones = QHBoxLayout()
        botones.addStretch()
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        guardar = QPushButton("Guardar parte")
        estilos.variante(guardar, "primario")
        guardar.setDefault(True)
        guardar.clicked.connect(self.guardar)
        botones.addWidget(cancelar)
        botones.addWidget(guardar)
        lay.addLayout(botones)

        if parte:
            self._cargar(parte)
        self.ent_nombre.setFocus()

    # ------------------------------------------
    def _cargar(self, datos, con_representantes=True):
        self.ent_nombre.setText(datos.get("nombre") or "")
        self.ent_doc.setText(datos.get("documento") or "")
        for k, w in self.campos.items():
            w.setText(datos.get(k) or "")
        self.chk_principal.setChecked(bool(datos.get("principal")))
        if con_representantes:
            self.tabla.setRowCount(0)
            for r in datos.get("representantes") or []:
                self._agregar_fila_repr(r)

    def _autocompletar_parte(self, nombre):
        previo = partes.ultimo_registro(nombre, "parte")
        if not previo:
            return
        principal = self.chk_principal.isChecked()
        self._cargar(previo)
        self.chk_principal.setChecked(principal)

    def _agregar_fila_repr(self, datos, editar=False):
        fila = self.tabla.rowCount()
        self.tabla.insertRow(fila)
        for col, (clave, _) in enumerate(COLS_REPR):
            if clave == "caracter":
                cmb = QComboBox()
                cmb.setEditable(True)
                cmb.addItems(partes.CARACTERES)
                cmb.setCurrentText(datos.get("caracter") or "Apoderado/a y patrocinante")
                self.tabla.setCellWidget(fila, col, cmb)
            else:
                self.tabla.setItem(fila, col, QTableWidgetItem(datos.get(clave) or ""))
        if editar:
            self.tabla.setCurrentCell(fila, 0)
            self.tabla.editItem(self.tabla.item(fila, 0))

    def _agregar_letrado_conocido(self, nombre):
        datos = partes.ultimo_registro(nombre, "representante")
        if datos:
            self._agregar_fila_repr(datos)
        self.ent_buscar_letrado.clear()

    def _representantes(self):
        salida = []
        for r in range(self.tabla.rowCount()):
            d = {}
            for col, (clave, _) in enumerate(COLS_REPR):
                if clave == "caracter":
                    d[clave] = self.tabla.cellWidget(r, col).currentText()
                else:
                    item = self.tabla.item(r, col)
                    d[clave] = item.text().strip() if item else ""
            if d["nombre"]:
                salida.append(d)
        return salida

    def guardar(self):
        nombre = self.ent_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Falta el nombre", "Escribí el nombre o la razón social de la parte.")
            return
        ok, msg = partes.validar_cuit(self.ent_doc.text())
        if not ok and QMessageBox.question(self, "CUIT dudoso", f"{msg}\n\n¿Guardar igual?") != QMessageBox.StandardButton.Yes:
            return
        datos = {"rol": self.cmb_rol.currentText().strip(), "nombre": nombre,
                 "documento": partes.formatear_cuit(self.ent_doc.text()),
                 "principal": 1 if self.chk_principal.isChecked() else 0, "notas": ""}
        datos.update({k: w.text().strip() for k, w in self.campos.items()})
        partes.guardar_parte(self.id_exp, datos, self._representantes(), (self.parte or {}).get("id"))
        self.accept()
