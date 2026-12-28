"""
Ficha del expediente: la carga inicial, con sus formalidades.

- Partes principales con CUIT/DNI validado, objeto del juicio y armado automático de la carátula.
- Juzgado elegido de la guía oficial (localidad → fuero → organismo).
- A quién representamos (define quién es "cliente" y quién "contraparte" en las plantillas).
- Carga rápida de la contraparte y su letrado, con autocompletado de causas anteriores.
- Estado, próximo paso, responsable y etiquetas.
"""
from datetime import date

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox,
                             QPushButton, QTabWidget, QWidget, QDateEdit, QMessageBox, QListWidget, QListWidgetItem,
                             QGroupBox)
from PyQt6.QtCore import Qt, QDate

import base_datos
import estilos
import juzgados
import listados
import partes
import usuarios
from dialogo_partes import campo_cuit, completador

OBJETOS_FRECUENTES = [
    "DAÑOS Y PERJUICIOS", "COBRO DE PESOS", "COBRO EJECUTIVO", "APREMIO", "DESPIDO", "ACCIDENTE DE TRABAJO",
    "ALIMENTOS", "CUIDADO PERSONAL", "RÉGIMEN DE COMUNICACIÓN", "DIVORCIO", "SUCESIÓN AB INTESTATO",
    "SUCESIÓN TESTAMENTARIA", "DESALOJO", "AMPARO", "ACCIÓN DE AMPARO", "EJECUCIÓN DE HONORARIOS",
    "EJECUCIÓN DE SENTENCIA", "USUCAPIÓN", "CONSIGNACIÓN", "BENEFICIO DE LITIGAR SIN GASTOS",
    "MEDIDA CAUTELAR", "INCIDENTE", "DAÑOS Y PERJUICIOS (ACCIDENTE DE TRÁNSITO)", "CUMPLIMIENTO DE CONTRATO",
]


class DialogoFicha(QDialog):
    def __init__(self, id_exp=None, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self._caratula_tocada = bool(id_exp)
        self.estructura = juzgados.estructura()
        self.setWindowTitle("Editar ficha del expediente" if id_exp else "Nuevo expediente")
        self.resize(780, 640)
        lay = QVBoxLayout(self)
        pestanas = QTabWidget()
        lay.addWidget(pestanas)

        # ================= Pestaña 1: datos del juicio =================
        p1 = QWidget()
        f = QFormLayout(p1)
        f.setVerticalSpacing(7)

        self.cmb_rol = QComboBox()
        self.cmb_rol.addItems(["Actor/a", "Demandado/a", "Otro"])
        self.cmb_rol.setToolTip("Define quién es el cliente y quién la contraparte en las plantillas")
        f.addRow("Representamos a:", self.cmb_rol)

        self.ent_actor = QLineEdit()
        self.ent_actor.setPlaceholderText("Apellido, Nombre / Razón social")
        self.ent_actor.setCompleter(completador(partes.nombres_conocidos("parte")))
        self.cuit_actor = campo_cuit()
        fila = QHBoxLayout()
        fila.addWidget(self.ent_actor, 3)
        fila.addWidget(self.cuit_actor, 1)
        f.addRow("Actor/a principal:", fila)

        self.ent_dem = QLineEdit()
        self.ent_dem.setPlaceholderText("Apellido, Nombre / Razón social")
        self.ent_dem.setCompleter(completador(partes.nombres_conocidos("parte")))
        self.cuit_dem = campo_cuit()
        fila = QHBoxLayout()
        fila.addWidget(self.ent_dem, 3)
        fila.addWidget(self.cuit_dem, 1)
        f.addRow("Demandado/a principal:", fila)

        self.ent_objeto = QLineEdit()
        self.ent_objeto.setPlaceholderText("Ej.: DAÑOS Y PERJUICIOS")
        self.ent_objeto.setCompleter(completador(OBJETOS_FRECUENTES))
        f.addRow("Objeto (s/...):", self.ent_objeto)

        self.ent_caratula = QLineEdit()
        self.ent_caratula.setPlaceholderText("Se arma sola con las partes y el objeto")
        self.ent_caratula.textEdited.connect(lambda _: setattr(self, "_caratula_tocada", True))
        b_armar = QPushButton("Armar")
        b_armar.setToolTip("Rearmar la carátula con las partes y el objeto")
        b_armar.clicked.connect(lambda: self._armar_caratula(forzar=True))
        fila = QHBoxLayout()
        fila.addWidget(self.ent_caratula, 1)
        fila.addWidget(b_armar)
        f.addRow("Carátula:", fila)
        for w in (self.ent_actor, self.ent_dem, self.ent_objeto):
            w.textChanged.connect(lambda _: self._armar_caratula())

        self.ent_nro = QLineEdit()
        self.ent_nro.setPlaceholderText("Ej.: EXP 12345/2026")
        self.fecha_inicio = QDateEdit()
        self.fecha_inicio.setCalendarPopup(True)
        self.fecha_inicio.setDisplayFormat("dd/MM/yyyy")
        self.fecha_inicio.setDate(QDate.currentDate())
        fila = QHBoxLayout()
        fila.addWidget(self.ent_nro, 2)
        fila.addWidget(QLabel("Inicio:"))
        fila.addWidget(self.fecha_inicio, 1)
        f.addRow("N° de expediente:", fila)

        # Juzgado
        self.cmb_ciudad = QComboBox()
        self.cmb_ciudad.addItems(list(self.estructura.keys()))
        self.cmb_fuero = QComboBox()
        self.cmb_organismo = QComboBox()
        self.cmb_organismo.setToolTip("Lista oficial de la Guía Judicial de Neuquén")
        self.ent_juzgado_manual = QLineEdit()
        self.ent_juzgado_manual.setPlaceholderText("Escribí el juzgado u organismo")
        self.cmb_ciudad.currentTextChanged.connect(self._cambio_ciudad)
        self.cmb_fuero.currentTextChanged.connect(self._cambio_fuero)
        fila = QHBoxLayout()
        fila.addWidget(self.cmb_ciudad, 1)
        fila.addWidget(self.cmb_fuero, 1)
        f.addRow("Localidad y fuero:", fila)
        f.addRow("Organismo:", self.cmb_organismo)
        f.addRow("", self.ent_juzgado_manual)
        self._cambio_ciudad(self.cmb_ciudad.currentText())

        self.ent_monto = QLineEdit()
        self.ent_monto.setPlaceholderText("Ej.: 1.500.000,00")
        self.cmb_resp = QComboBox()
        self.cmb_resp.setEditable(True)
        nombres = [u["nombre"] for u in usuarios.listar()]
        self.cmb_resp.addItems(nombres)
        actual = usuarios.actual()
        self.cmb_resp.setCurrentText(actual["nombre"] if actual else "")
        fila = QHBoxLayout()
        fila.addWidget(self.ent_monto, 1)
        fila.addWidget(QLabel("Responsable:"))
        fila.addWidget(self.cmb_resp, 1)
        f.addRow("Monto reclamado ($):", fila)
        pestanas.addTab(p1, "Datos del juicio")

        # ================= Pestaña 2: partes (domicilios) y contraparte =================
        p2 = QWidget()
        l2 = QVBoxLayout(p2)
        self.dom = {}
        for rol, titulo in (("Actor/a", "Actor/a principal"), ("Demandado/a", "Demandado/a principal")):
            g = QGroupBox(titulo)
            fg = QFormLayout(g)
            d = {}
            for clave, etiqueta in (("domicilio_real", "Domicilio real:"), ("localidad", "Localidad:"),
                                    ("domicilio_constituido", "Domicilio constituido:"),
                                    ("domicilio_electronico", "Domicilio electrónico:"),
                                    ("telefono", "Teléfono:"), ("email", "Email:")):
                d[clave] = QLineEdit()
                fg.addRow(etiqueta, d[clave])
            self.dom[rol] = d
            l2.addWidget(g)
        g = QGroupBox("Letrado/a de la contraparte")
        fg = QFormLayout(g)
        self.letrado = {}
        for clave, etiqueta in (("nombre", "Nombre:"), ("matricula", "Matrícula:"),
                                ("domicilio_constituido", "Domicilio constituido:"),
                                ("domicilio_electronico", "Domicilio electrónico:")):
            self.letrado[clave] = QLineEdit()
            fg.addRow(etiqueta, self.letrado[clave])
        self.letrado["nombre"].setPlaceholderText("Empezá a escribir: si ya litigó con vos, se completa solo")
        self.letrado["nombre"].setCompleter(completador(partes.nombres_conocidos("representante")))
        self.letrado["nombre"].completer().activated.connect(self._autocompletar_letrado)
        l2.addWidget(g)
        nota = QLabel("Más partes (terceros, citados en garantía) y más letrados: en la carpeta del expediente, pestaña Partes.")
        nota.setWordWrap(True)
        estilos.rol(nota, "ayuda")
        l2.addWidget(nota)
        l2.addStretch()
        pestanas.addTab(p2, "Domicilios y contraparte")
        self.ent_actor.completer().activated.connect(lambda n: self._autocompletar_parte(n, "Actor/a"))
        self.ent_dem.completer().activated.connect(lambda n: self._autocompletar_parte(n, "Demandado/a"))

        # ================= Pestaña 3: situación =================
        p3 = QWidget()
        f3 = QFormLayout(p3)
        self.cmb_estado = QComboBox()
        self.cmb_estado.addItems(estilos.ESTADOS)
        self.cmb_estado.setToolTip("Etapa en la que está la causa. 'Vence plazo' aparece solo cuando hay un vencimiento cercano.")
        self.ent_proximo = QLineEdit()
        self.ent_proximo.setPlaceholderText("Ej.: Pedir apertura a prueba / Reiterar oficio al Banco")
        f3.addRow("Estado procesal:", self.cmb_estado)
        f3.addRow("Próximo paso:", self.ent_proximo)
        self.lista_etq = QListWidget()
        self.lista_etq.setMaximumHeight(170)
        self.lista_etq.setToolTip("Etiquetas libres para armar listados")
        f3.addRow("Etiquetas:", self.lista_etq)
        fila = QHBoxLayout()
        self.ent_etq = QLineEdit()
        self.ent_etq.setPlaceholderText("Nueva etiqueta (Enter)")
        self.ent_etq.returnPressed.connect(self._nueva_etiqueta)
        fila.addWidget(self.ent_etq)
        f3.addRow("", fila)
        pestanas.addTab(p3, "Situación")

        botones = QHBoxLayout()
        botones.addStretch()
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        guardar = QPushButton("Guardar ficha")
        estilos.variante(guardar, "primario")
        guardar.setDefault(True)
        guardar.clicked.connect(self.guardar)
        botones.addWidget(cancelar)
        botones.addWidget(guardar)
        lay.addLayout(botones)

        self._cargar_etiquetas(set(listados.etiquetas_de(id_exp)) if id_exp else set())
        if id_exp:
            self._cargar()
        self.ent_actor.setFocus()

    # ------------------------------------------
    def keyPressEvent(self, e):
        # Enter en la lista de etiquetas o en "nueva etiqueta" no debe guardar la ficha entera
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.ent_etq.hasFocus():
            return
        super().keyPressEvent(e)

    def _cambio_ciudad(self, ciudad):
        self.cmb_fuero.blockSignals(True)
        self.cmb_fuero.clear()
        manual = ciudad.startswith("OTRO")
        self.cmb_fuero.setVisible(not manual)
        self.cmb_organismo.setVisible(not manual)
        self.ent_juzgado_manual.setVisible(manual)
        self.cmb_fuero.addItems(list(self.estructura.get(ciudad, {}).keys()))
        self.cmb_fuero.blockSignals(False)
        self._cambio_fuero(self.cmb_fuero.currentText())

    def _cambio_fuero(self, fuero):
        self.cmb_organismo.clear()
        self.cmb_organismo.addItems(self.estructura.get(self.cmb_ciudad.currentText(), {}).get(fuero, []))

    def _armar_caratula(self, forzar=False):
        if self._caratula_tocada and not forzar:
            return
        self.ent_caratula.setText(partes.armar_caratula([self.ent_actor.text()], [self.ent_dem.text()], self.ent_objeto.text()))
        if forzar:
            self._caratula_tocada = False

    def _autocompletar_parte(self, nombre, rol):
        previo = partes.ultimo_registro(nombre, "parte")
        if not previo:
            return
        (self.cuit_actor if rol == "Actor/a" else self.cuit_dem).setText(previo.get("documento") or "")
        for k, w in self.dom[rol].items():
            if not w.text():
                w.setText(previo.get(k) or "")
        contraria = "Demandado/a" if self.cmb_rol.currentText() == "Actor/a" else "Actor/a"
        if rol == contraria and previo.get("representantes") and not self.letrado["nombre"].text():
            r = previo["representantes"][0]
            for k, w in self.letrado.items():
                w.setText(r.get(k) or "")

    def _autocompletar_letrado(self, nombre):
        r = partes.ultimo_registro(nombre, "representante")
        if r:
            for k, w in self.letrado.items():
                if k != "nombre":
                    w.setText(r.get(k) or "")

    def _cargar_etiquetas(self, marcadas):
        self.lista_etq.clear()
        for e in listados.etiquetas():
            item = QListWidgetItem(e["nombre"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setData(Qt.ItemDataRole.UserRole, e["id"])
            item.setCheckState(Qt.CheckState.Checked if e["id"] in marcadas else Qt.CheckState.Unchecked)
            self.lista_etq.addItem(item)

    def _etiquetas_marcadas(self):
        return {self.lista_etq.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lista_etq.count())
                if self.lista_etq.item(i).checkState() == Qt.CheckState.Checked}

    def _nueva_etiqueta(self):
        nombre = self.ent_etq.text().strip()
        if nombre:
            marcadas = self._etiquetas_marcadas()
            marcadas.add(listados.crear_etiqueta(nombre))
            self.ent_etq.clear()
            self._cargar_etiquetas(marcadas)

    # ------------------------------------------
    def _cargar(self):
        conn = base_datos.conectar()
        try:
            e = conn.execute("SELECT caratula, nro_exp, juzgado, responsable, monto_reclamo, fecha_inicio, "
                             "COALESCE(estado,'En trámite'), proximo_paso, objeto, COALESCE(cliente_rol,'Actor/a') "
                             "FROM expedientes WHERE id=?", (self.id_exp,)).fetchone()
        finally:
            conn.close()
        if not e:
            return
        e = ["" if x is None else str(x) for x in e]
        todas = partes.listar(self.id_exp)

        def principal(rol):
            return next((p for p in todas if p["rol"] == rol and p.get("principal")), None) or \
                   next((p for p in todas if p["rol"] == rol), None)
        for rol, ent, cuit in (("Actor/a", self.ent_actor, self.cuit_actor), ("Demandado/a", self.ent_dem, self.cuit_dem)):
            p = principal(rol)
            if p:
                ent.blockSignals(True)
                ent.setText(p["nombre"])
                ent.blockSignals(False)
                cuit.setText(p.get("documento") or "")
                for k, w in self.dom[rol].items():
                    w.setText(p.get(k) or "")
        self.cmb_rol.setCurrentText(e[9])
        contraria = principal("Demandado/a" if e[9] == "Actor/a" else "Actor/a")
        if contraria and contraria["representantes"]:
            r = contraria["representantes"][0]
            for k, w in self.letrado.items():
                w.setText(r.get(k) or "")
        self.ent_objeto.blockSignals(True)
        self.ent_objeto.setText(e[8])
        self.ent_objeto.blockSignals(False)
        self.ent_caratula.setText(e[0])
        self.ent_nro.setText(e[1])
        fecha = QDate.fromString(e[5], "dd/MM/yyyy")
        if fecha.isValid():
            self.fecha_inicio.setDate(fecha)
        juz = e[2]
        p = [x.strip() for x in juz.split("|")]
        if len(p) == 3 and p[0] in self.estructura and p[2] in self.estructura[p[0]].get(p[1], []):
            self.cmb_ciudad.setCurrentText(p[0])
            self.cmb_fuero.setCurrentText(p[1])
            self.cmb_organismo.setCurrentText(p[2])
        elif juz:
            self.cmb_ciudad.setCurrentText(juzgados.OTRO)
            self.ent_juzgado_manual.setText(juz)
        self.cmb_resp.setCurrentText(e[3])
        self.ent_monto.setText(e[4])
        self.cmb_estado.setCurrentText(e[6])
        self.ent_proximo.setText(e[7])

    def guardar(self):
        caratula = self.ent_caratula.text().strip()
        if not caratula:
            QMessageBox.warning(self, "Falta la carátula", "Completá al menos el actor y el objeto, o escribí la carátula.")
            return
        for nombre, cuit in ((self.ent_actor.text(), self.cuit_actor), (self.ent_dem.text(), self.cuit_dem)):
            ok, msg = partes.validar_cuit(cuit.text())
            if not ok:
                if QMessageBox.question(self, "CUIT dudoso", f"{nombre or 'Parte'}: {msg}\n\n¿Guardar igual?") \
                        != QMessageBox.StandardButton.Yes:
                    return
        nro = self.ent_nro.text().strip()
        if nro:
            conn = base_datos.conectar()
            repetido = conn.execute("SELECT id, caratula FROM expedientes WHERE nro_exp=? COLLATE NOCASE AND id<>?",
                                    (nro, self.id_exp or 0)).fetchone()
            conn.close()
            if repetido and QMessageBox.question(self, "Número repetido",
                                                 f"Ya existe un expediente con el N° {nro}:\n{repetido[1]}\n\n¿Guardar igual?") \
                    != QMessageBox.StandardButton.Yes:
                return
        if self.cmb_ciudad.currentText().startswith("OTRO"):
            juzgado = self.ent_juzgado_manual.text().strip() or "Juzgado sin especificar"
        else:
            juzgado = f"{self.cmb_ciudad.currentText()} | {self.cmb_fuero.currentText()} | {self.cmb_organismo.currentText()}"

        datos = {"caratula": caratula, "nro_exp": nro, "juzgado": juzgado, "responsable": self.cmb_resp.currentText().strip(),
                 "monto_reclamo": self.ent_monto.text().strip(), "fecha_inicio": self.fecha_inicio.date().toString("dd/MM/yyyy"),
                 "estado": self.cmb_estado.currentText(), "proximo_paso": self.ent_proximo.text().strip(),
                 "objeto": self.ent_objeto.text().strip(), "cliente_rol": self.cmb_rol.currentText(),
                 "act_nom": self.ent_actor.text().strip(), "dem_nom": self.ent_dem.text().strip()}
        conn = base_datos.conectar()
        try:
            if self.id_exp:
                conn.execute(f"UPDATE expedientes SET {', '.join(f'{k}=?' for k in datos)} WHERE id=?",
                             (*datos.values(), self.id_exp))
            else:
                cur = conn.execute(f"INSERT INTO expedientes ({', '.join(datos)}) VALUES ({', '.join('?' * len(datos))})",
                                   tuple(datos.values()))
                self.id_exp = cur.lastrowid
            conn.commit()
        finally:
            conn.close()

        for rol, ent, cuit in (("Actor/a", self.ent_actor, self.cuit_actor), ("Demandado/a", self.ent_dem, self.cuit_dem)):
            d = {"nombre": ent.text().strip(), "documento": partes.formatear_cuit(cuit.text())}
            d.update({k: w.text().strip() for k, w in self.dom[rol].items()})
            partes.sincronizar_principal(self.id_exp, rol, d)

        # Letrado de la contraparte: se agrega a la parte contraria principal si todavía no estaba
        nombre_letrado = self.letrado["nombre"].text().strip()
        if nombre_letrado:
            contraria = "Demandado/a" if self.cmb_rol.currentText() == "Actor/a" else "Actor/a"
            p = next((x for x in partes.listar(self.id_exp) if x["rol"] == contraria), None)
            if p:
                reps = [r for r in p["representantes"] if r["nombre"].lower() != nombre_letrado.lower()]
                nuevo = {k: w.text().strip() for k, w in self.letrado.items()}
                nuevo["caracter"] = next((r["caracter"] for r in p["representantes"]
                                          if r["nombre"].lower() == nombre_letrado.lower()), "Apoderado/a y patrocinante")
                partes.guardar_parte(self.id_exp, {}, [nuevo] + reps, p["id"])

        listados.asignar_etiquetas(self.id_exp, sorted(self._etiquetas_marcadas()))
        self.accept()
