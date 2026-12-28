"""
Ventanas para cargar y editar movimientos del expediente:
- DialogoNota: nota interna / recordatorio.
- DialogoAdjunto: proveídos escaneados, PDF, imágenes y documental.
- DialogoEditarMovimiento: cambiar fecha, origen o nombre de cualquier movimiento.
- DialogoColores: elegir color y formato de cada origen (Juzgado, Actor/a, ...).

En todas: Enter acepta, Esc cancela, y cada control explica qué hace al pasar el mouse.
"""
import os

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
                             QTextEdit, QComboBox, QDateEdit, QPushButton, QListWidget, QListWidgetItem,
                             QFileDialog, QMessageBox, QCheckBox, QGridLayout, QFrame, QWidget)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QShortcut, QKeySequence, QColor, QPixmap, QIcon

import base_datos
import estilos
import generador_docx


def combo_origen(actual=None, incluir_interno=True):
    cmb = QComboBox()
    for o in estilos.ORIGENES:
        if o == "Interno" and not incluir_interno:
            continue
        cmb.addItem(icono_origen(o), o)
        cmb.setItemData(cmb.count() - 1, estilos.DESCRIPCION_ORIGEN.get(o, ""), Qt.ItemDataRole.ToolTipRole)
    if actual:
        i = cmb.findText(actual)
        cmb.setCurrentIndex(i if i >= 0 else cmb.findText("Otros"))
    cmb.setToolTip("Quién origina el movimiento. Define el color con que se ve en el expediente.")
    return cmb


def icono_origen(origen, lado=12):
    """Cuadradito con el color del origen (para combos y leyendas)."""
    est = estilos.estilo_origen(origen)
    pix = QPixmap(lado, lado)
    pix.fill(QColor(est["fondo"]))
    from PyQt6.QtGui import QPainter, QPen
    p = QPainter(pix)
    p.setPen(QPen(QColor(est["texto"]), 1))
    p.drawRect(0, 0, lado - 1, lado - 1)
    p.end()
    return QIcon(pix)


def campo_fecha(ddmmaaaa=None):
    f = QDateEdit()
    f.setCalendarPopup(True)
    f.setDisplayFormat("dd/MM/yyyy")
    fecha = QDate.fromString(ddmmaaaa, "dd/MM/yyyy") if ddmmaaaa else QDate.currentDate()
    f.setDate(fecha if fecha.isValid() else QDate.currentDate())
    f.setToolTip("Fecha del movimiento (por ejemplo, la fecha del proveído). Ordena el expediente.")
    return f


def _botonera(dialogo, texto_aceptar, al_aceptar):
    fila = QHBoxLayout()
    fila.addStretch()
    cancelar = QPushButton("Cancelar")
    cancelar.setToolTip("Cerrar sin guardar (Esc)")
    cancelar.clicked.connect(dialogo.reject)
    aceptar = QPushButton(texto_aceptar)
    aceptar.setToolTip("Guardar (Enter)")
    estilos.variante(aceptar, "primario")
    aceptar.setDefault(True)
    aceptar.clicked.connect(al_aceptar)
    fila.addWidget(cancelar)
    fila.addWidget(aceptar)
    return fila


# ==========================================
# NOTA INTERNA
# ==========================================
class DialogoNota(QDialog):
    def __init__(self, id_exp, movimiento=None, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.mov = movimiento
        self.setWindowTitle("Editar nota" if movimiento else "Nueva nota")
        self.resize(520, 340)
        lay = QVBoxLayout(self)

        ayuda = QLabel("Recordatorios, observaciones o pendientes. Quedan en el historial del expediente "
                       "con su propio color, para distinguirlos de los escritos y proveídos.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)

        self.txt = QTextEdit()
        self.txt.setPlaceholderText("Ej.: Para el próximo escrito, leer nuevamente el escrito presentado más arriba.")
        self.txt.setToolTip("Texto de la nota. Ctrl+Enter guarda.")
        self.txt.setAcceptRichText(False)
        lay.addWidget(self.txt)

        form = QFormLayout()
        self.fecha = campo_fecha(movimiento["fecha"] if movimiento else None)
        self.origen = combo_origen(movimiento["origen"] if movimiento else "Interno")
        form.addRow("Fecha:", self.fecha)
        form.addRow("Origen:", self.origen)
        lay.addLayout(form)
        lay.addLayout(_botonera(self, "Guardar nota", self.guardar))

        if movimiento:
            self.txt.setPlainText(movimiento.get("contenido") or movimiento.get("titulo") or "")
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self.guardar)
        self.txt.setFocus()

    def guardar(self):
        texto = self.txt.toPlainText().strip()
        if not texto:
            QMessageBox.warning(self, "Nota vacía", "Escribí el texto de la nota.")
            return
        titulo = texto.splitlines()[0][:120]
        fecha = self.fecha.date().toString("dd/MM/yyyy")
        if self.mov:
            base_datos.actualizar_movimiento(self.mov["id"], titulo=titulo, contenido=texto,
                                             fecha=fecha, origen=self.origen.currentText())
        else:
            base_datos.crear_movimiento(self.id_exp, "nota", titulo, self.origen.currentText(), fecha, contenido=texto)
        self.accept()


# ==========================================
# ADJUNTAR ARCHIVOS
# ==========================================
class DialogoAdjunto(QDialog):
    def __init__(self, id_exp, caratula, rutas_iniciales=None, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.caratula = caratula
        self.setWindowTitle("Agregar documentos al expediente")
        self.resize(620, 420)
        lay = QVBoxLayout(self)

        ayuda = QLabel("Proveídos, cédulas, documental, fotos o PDF. Se guarda una copia en la carpeta del "
                       "expediente; el archivo original no se toca. También podés arrastrar archivos "
                       "directamente sobre la lista de movimientos.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)

        self.lista = QListWidget()
        self.lista.setToolTip("Archivos a agregar. Doble clic para cambiar el nombre con que se van a ver.")
        self.lista.itemDoubleClicked.connect(self._renombrar)
        lay.addWidget(self.lista)

        fila = QHBoxLayout()
        btn_elegir = QPushButton("Elegir archivos...")
        btn_elegir.setToolTip("Buscar archivos en la computadora")
        btn_elegir.clicked.connect(self.elegir)
        btn_quitar = QPushButton("Quitar")
        btn_quitar.setToolTip("Sacar de la lista el archivo seleccionado")
        btn_quitar.clicked.connect(lambda: self.lista.takeItem(self.lista.currentRow()))
        fila.addWidget(btn_elegir)
        fila.addWidget(btn_quitar)
        fila.addStretch()
        lay.addLayout(fila)

        form = QFormLayout()
        self.nombre = QLineEdit()
        self.nombre.setPlaceholderText("Ej.: Proveído que ordena correr traslado")
        self.nombre.setToolTip("Nombre del movimiento. Si agregás varios archivos y lo dejás vacío, "
                               "cada uno usa su nombre de archivo.")
        self.fecha = campo_fecha()
        self.origen = combo_origen("Juzgado")
        form.addRow("Nombre del movimiento:", self.nombre)
        form.addRow("Fecha:", self.fecha)
        form.addRow("Origen:", self.origen)
        lay.addLayout(form)
        lay.addLayout(_botonera(self, "Agregar al expediente", self.guardar))

        for r in rutas_iniciales or []:
            self._agregar_ruta(r)
        if not rutas_iniciales:
            self.nombre.setFocus()

    def _agregar_ruta(self, ruta):
        if not os.path.isfile(ruta):
            return
        item = QListWidgetItem(f"{os.path.basename(ruta)}   ·   {generador_docx.tipo_de_archivo(ruta)}")
        item.setData(Qt.ItemDataRole.UserRole, ruta)
        item.setToolTip(ruta)
        self.lista.addItem(item)

    def elegir(self):
        rutas_sel, _ = QFileDialog.getOpenFileNames(self, "Elegir documentos", "", generador_docx.EXTENSIONES_ADJUNTO)
        for r in rutas_sel:
            self._agregar_ruta(r)

    def _renombrar(self, item):
        if self.lista.count() == 1:
            self.nombre.setFocus()

    def guardar(self):
        rutas_sel = [self.lista.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lista.count())]
        if not rutas_sel:
            QMessageBox.warning(self, "Sin archivos", "Elegí al menos un archivo.")
            return
        fecha = self.fecha.date().toString("dd/MM/yyyy")
        nombre_comun = self.nombre.text().strip()
        errores = []
        for i, ruta in enumerate(rutas_sel):
            nombre = nombre_comun or os.path.splitext(os.path.basename(ruta))[0]
            if nombre_comun and len(rutas_sel) > 1:
                nombre = f"{nombre_comun} ({i + 1})"
            try:
                copia = generador_docx.adjuntar_archivo(self.id_exp, self.caratula, ruta, nombre, fecha)
                base_datos.crear_movimiento(self.id_exp, "adjunto", nombre, self.origen.currentText(), fecha, archivo=copia)
            except OSError as e:
                errores.append(f"{os.path.basename(ruta)}: {e}")
        if errores:
            QMessageBox.warning(self, "Algunos archivos no se agregaron", "\n".join(errores))
        self.accept()


# ==========================================
# EDITAR DATOS DE CUALQUIER MOVIMIENTO
# ==========================================
class DialogoEditarMovimiento(QDialog):
    def __init__(self, movimiento, parent=None):
        super().__init__(parent)
        self.mov = movimiento
        self.setWindowTitle("Editar movimiento")
        self.resize(480, 200)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.nombre = QLineEdit(movimiento.get("titulo") or "")
        self.nombre.setToolTip("Nombre con que se ve el movimiento en el expediente")
        self.fecha = campo_fecha(movimiento.get("fecha"))
        self.origen = combo_origen(movimiento.get("origen"))
        form.addRow("Nombre del movimiento:", self.nombre)
        form.addRow("Fecha:", self.fecha)
        form.addRow("Origen:", self.origen)
        lay.addLayout(form)
        if movimiento.get("archivo"):
            lbl = QLabel(f"Archivo: {movimiento['archivo']}")
            lbl.setWordWrap(True)
            estilos.rol(lbl, "ayuda")
            lay.addWidget(lbl)
        lay.addLayout(_botonera(self, "Guardar", self.guardar))
        self.nombre.setFocus()
        self.nombre.selectAll()

    def guardar(self):
        nombre = self.nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Falta el nombre", "El movimiento necesita un nombre.")
            return
        base_datos.actualizar_movimiento(self.mov["id"], titulo=nombre,
                                         fecha=self.fecha.date().toString("dd/MM/yyyy"),
                                         origen=self.origen.currentText())
        self.accept()


# ==========================================
# COLORES POR ORIGEN
# ==========================================
class DialogoColores(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Colores del expediente")
        self.resize(640, 460)
        lay = QVBoxLayout(self)
        ayuda = QLabel("Elegí cómo se ve cada origen en el historial del expediente. "
                       "Así el ida y vuelta entre el juzgado y las partes se distingue de un vistazo.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)

        self.estado = {o: estilos.estilo_origen(o) for o in estilos.ORIGENES}
        self.muestras = {}
        self.checks = {}
        grilla = QGridLayout()
        grilla.setHorizontalSpacing(10)
        grilla.setVerticalSpacing(8)
        for fila, origen in enumerate(estilos.ORIGENES):
            muestra = QLabel(f"  {origen}: ejemplo de movimiento  ")
            muestra.setMinimumWidth(230)
            muestra.setToolTip(estilos.DESCRIPCION_ORIGEN.get(origen, ""))
            self.muestras[origen] = muestra
            grilla.addWidget(muestra, fila, 0)

            tonos = QHBoxLayout()
            tonos.setSpacing(3)
            for fondo, texto in estilos.TONOS_SUGERIDOS:
                b = QPushButton()
                b.setFixedSize(20, 20)
                b.setToolTip("Usar este color")
                b.setStyleSheet(f"QPushButton {{ background-color: {fondo}; border: 1px solid {texto}; border-radius: 4px; padding: 0; }}"
                                f"QPushButton:hover {{ border: 2px solid {texto}; }}")
                b.clicked.connect(lambda _=False, o=origen, f=fondo, t=texto: self._color(o, f, t))
                tonos.addWidget(b)
            contenedor = QWidget()
            contenedor.setLayout(tonos)
            grilla.addWidget(contenedor, fila, 1)

            chk_n = QCheckBox("Negrita")
            chk_c = QCheckBox("Cursiva")
            chk_n.setChecked(self.estado[origen]["negrita"])
            chk_c.setChecked(self.estado[origen]["cursiva"])
            chk_n.toggled.connect(lambda v, o=origen: self._formato(o, "negrita", v))
            chk_c.toggled.connect(lambda v, o=origen: self._formato(o, "cursiva", v))
            grilla.addWidget(chk_n, fila, 2)
            grilla.addWidget(chk_c, fila, 3)
            self._pintar(origen)
        lay.addLayout(grilla)
        lay.addStretch()

        fila = QHBoxLayout()
        restablecer = QPushButton("Volver a los colores originales")
        restablecer.setToolTip("Descarta tus cambios y vuelve a la paleta de fábrica")
        restablecer.clicked.connect(self._restablecer)
        fila.addWidget(restablecer)
        fila.addStretch()
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        guardar = QPushButton("Guardar colores")
        estilos.variante(guardar, "primario")
        guardar.setDefault(True)
        guardar.clicked.connect(self.guardar)
        fila.addWidget(cancelar)
        fila.addWidget(guardar)
        lay.addLayout(fila)

    def _pintar(self, origen):
        e = self.estado[origen]
        peso = "700" if e["negrita"] else "400"
        estilo = "italic" if e["cursiva"] else "normal"
        self.muestras[origen].setStyleSheet(
            f"background-color: {e['fondo']}; color: {e['texto']}; font-weight: {peso}; font-style: {estilo};"
            f"border: 1px solid {estilos.BORDE}; border-radius: 6px; padding: 6px;")

    def _color(self, origen, fondo, texto):
        self.estado[origen].update(fondo=fondo, texto=texto)
        self._pintar(origen)

    def _formato(self, origen, clave, valor):
        self.estado[origen][clave] = valor
        self._pintar(origen)

    def _restablecer(self):
        estilos.restablecer_estilos_origen()
        self.accept()

    def guardar(self):
        for origen, est in self.estado.items():
            estilos.guardar_estilo_origen(origen, est)
        self.accept()


# ==========================================
# SEPARADOR DE ETAPA PROCESAL
# ==========================================
ETAPAS_FRECUENTES = ["ETAPA INTRODUCTORIA (DEMANDA Y CONTESTACIÓN)", "AUDIENCIA PRELIMINAR", "ETAPA PROBATORIA",
                     "ALEGATOS", "SENTENCIA DE PRIMERA INSTANCIA", "RECURSOS / SEGUNDA INSTANCIA",
                     "EJECUCIÓN DE SENTENCIA", "MEDIDAS CAUTELARES", "MEDIACIÓN / CONCILIACIÓN", "HONORARIOS"]
ESTADO_SUGERIDO = {"ETAPA PROBATORIA": "En prueba", "AUDIENCIA PRELIMINAR": "Audiencia", "ALEGATOS": "Para sentencia",
                   "SENTENCIA DE PRIMERA INSTANCIA": "Con sentencia"}


class DialogoEtapa(QDialog):
    """Un movimiento sin contenido que marca el comienzo de una etapa del proceso."""
    def __init__(self, id_exp, movimiento=None, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.mov = movimiento
        self.setWindowTitle("Separador de etapa")
        self.resize(500, 220)
        lay = QVBoxLayout(self)
        ayuda = QLabel("Marca dónde empieza una etapa del proceso. Se ve como una franja en la lista de movimientos, "
                       "ordenada por fecha como cualquier otro movimiento.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)
        form = QFormLayout()
        self.cmb = QComboBox()
        self.cmb.setEditable(True)
        self.cmb.addItems(ETAPAS_FRECUENTES)
        self.cmb.setCurrentText((movimiento or {}).get("titulo") or "ETAPA PROBATORIA")
        self.cmb.setToolTip("Elegí una etapa o escribí la tuya")
        self.fecha = campo_fecha((movimiento or {}).get("fecha"))
        self.chk_estado = QCheckBox("Actualizar el estado del expediente")
        self.chk_estado.setToolTip("Por ejemplo: al marcar ETAPA PROBATORIA, el estado pasa a 'En prueba'")
        self.chk_estado.setChecked(not movimiento)
        form.addRow("Etapa:", self.cmb)
        form.addRow("Desde:", self.fecha)
        lay.addLayout(form)
        lay.addWidget(self.chk_estado)
        lay.addLayout(_botonera(self, "Guardar", self.guardar))

    def guardar(self):
        titulo = self.cmb.currentText().strip().upper()
        if not titulo:
            return
        fecha = self.fecha.date().toString("dd/MM/yyyy")
        if self.mov:
            base_datos.actualizar_movimiento(self.mov["id"], titulo=titulo, fecha=fecha)
        else:
            base_datos.crear_movimiento(self.id_exp, "etapa", titulo, "Otros", fecha)
        if self.chk_estado.isChecked() and titulo in ESTADO_SUGERIDO:
            conn = base_datos.conectar()
            conn.execute("UPDATE expedientes SET estado=? WHERE id=?", (ESTADO_SUGERIDO[titulo], self.id_exp))
            conn.commit()
            conn.close()
        self.accept()
