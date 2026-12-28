"""
Ventanas de listados:
- DialogoFiltros: armar un listado con cualquier combinación de requisitos y guardarlo.
- DialogoHistorial: los expedientes consultados (oculto en el día a día, pero consultable).
- DialogoEtiquetas: crear etiquetas y asignárselas a un expediente.
- exportar(): el listado en Excel (CSV) o PDF.
"""
import csv
import os
from datetime import date

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout, QLabel, QLineEdit,
                             QComboBox, QPushButton, QListWidget, QListWidgetItem, QSpinBox, QCheckBox, QGroupBox,
                             QInputDialog, QMessageBox, QTreeWidget, QTreeWidgetItem, QFileDialog, QHeaderView,
                             QColorDialog)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QBrush, QDesktopServices, QPixmap, QIcon

import estilos
import juzgados
import listados
import pdf_export
import rutas


def _lista_marcable(valores, marcados=(), datos=None):
    w = QListWidget()
    w.setMinimumHeight(118)
    w.setMaximumHeight(160)
    for i, v in enumerate(valores):
        item = QListWidgetItem(str(v))
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        clave = datos[i] if datos else v
        item.setData(Qt.ItemDataRole.UserRole, clave)
        item.setCheckState(Qt.CheckState.Checked if clave in marcados else Qt.CheckState.Unchecked)
        w.addItem(item)
    return w


def _marcados(w):
    return [w.item(i).data(Qt.ItemDataRole.UserRole) for i in range(w.count())
            if w.item(i).checkState() == Qt.CheckState.Checked]


def icono_color(color, lado=12):
    pix = QPixmap(lado, lado)
    pix.fill(QColor(color))
    return QIcon(pix)


# ==========================================
# FILTROS
# ==========================================
class DialogoFiltros(QDialog):
    def __init__(self, criterios=None, parent=None, nombre_listado=None, id_listado=None):
        super().__init__(parent)
        self.criterios = dict(criterios or {})
        self.id_listado = id_listado
        self.setWindowTitle("Armar listado de expedientes")
        self.resize(820, 620)
        c = self.criterios
        lay = QVBoxLayout(self)
        ayuda = QLabel("Marcá los requisitos que tienen que cumplir los expedientes. Lo que dejes vacío no filtra. "
                       "Podés guardar la combinación como listado: queda en el menú y se actualiza sola.")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)

        locs_existentes, fueros_existentes, organismos, responsables = listados.valores_existentes()
        estructura = juzgados.estructura()
        localidades = sorted(set(locs_existentes) | {k for k in estructura if not k.startswith("OTRO")})
        fueros = sorted(set(fueros_existentes) | {f for loc in estructura.values() for f in loc})

        grilla = QGridLayout()
        grilla.setHorizontalSpacing(12)

        g1 = QGroupBox("Dónde tramita")
        f1 = QVBoxLayout(g1)
        f1.addWidget(QLabel("Localidad:"))
        self.l_localidades = _lista_marcable(localidades, c.get("localidades") or [])
        f1.addWidget(self.l_localidades)
        f1.addWidget(QLabel("Fuero:"))
        self.l_fueros = _lista_marcable(fueros, c.get("fueros") or [])
        f1.addWidget(self.l_fueros)
        f1.addWidget(QLabel("Juzgado u organismo (contiene):"))
        self.cmb_juzgado = QComboBox()
        self.cmb_juzgado.setEditable(True)
        self.cmb_juzgado.addItems([""] + organismos)
        self.cmb_juzgado.setCurrentText(c.get("juzgado") or "")
        self.cmb_juzgado.setToolTip("Ej.: 'N° 2' o 'LABORAL'. Busca dentro del nombre del juzgado.")
        f1.addWidget(self.cmb_juzgado)
        grilla.addWidget(g1, 0, 0)

        g2 = QGroupBox("Situación")
        f2 = QVBoxLayout(g2)
        f2.addWidget(QLabel("Estado procesal:"))
        self.l_estados = _lista_marcable(estilos.ESTADOS, c.get("estados") or [])
        f2.addWidget(self.l_estados)
        f2.addWidget(QLabel("Etiquetas (alcanza con una):"))
        etqs = listados.etiquetas()
        self.l_etiquetas = _lista_marcable([e["nombre"] for e in etqs], c.get("etiquetas") or [], [e["id"] for e in etqs])
        for i, e in enumerate(etqs):
            self.l_etiquetas.item(i).setIcon(icono_color(e["color"]))
        f2.addWidget(self.l_etiquetas)
        grilla.addWidget(g2, 0, 1)

        g3 = QGroupBox("Más requisitos")
        f3 = QFormLayout(g3)
        self.ent_texto = QLineEdit(c.get("texto") or "")
        self.ent_texto.setPlaceholderText("Parte, letrado, número, carátula...")
        self.cmb_resp = QComboBox()
        self.cmb_resp.setEditable(True)
        self.cmb_resp.addItems([""] + responsables)
        self.cmb_resp.setCurrentText(c.get("responsable") or "")
        self.cmb_rol = QComboBox()
        self.cmb_rol.addItems(["Cualquiera", "Actor/a", "Demandado/a"])
        self.cmb_rol.setCurrentText(c.get("cliente_rol") or "Cualquiera")
        self.sp_sin_mov = QSpinBox()
        self.sp_sin_mov.setRange(0, 3650)
        self.sp_sin_mov.setSuffix(" días")
        self.sp_sin_mov.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.sp_sin_mov.setMaximumWidth(140)
        self.sp_sin_mov.setSpecialValueText("—")
        self.sp_sin_mov.setValue(int(c.get("sin_movimiento_dias") or 0))
        self.sp_sin_mov.setToolTip("Expedientes sin movimientos cargados hace más de estos días (útil para controlar la caducidad de instancia)")
        self.sp_venc = QSpinBox()
        self.sp_venc.setRange(0, 365)
        self.sp_venc.setSuffix(" días")
        self.sp_venc.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.sp_venc.setMaximumWidth(140)
        self.sp_venc.setSpecialValueText("—")
        self.sp_venc.setValue(int(c.get("con_vencimiento_dias") or 0))
        self.ent_desde = QLineEdit(c.get("inicio_desde") or "")
        self.ent_desde.setPlaceholderText("dd/mm/aaaa")
        self.ent_hasta = QLineEdit(c.get("inicio_hasta") or "")
        self.ent_hasta.setPlaceholderText("dd/mm/aaaa")
        fechas = QHBoxLayout()
        fechas.addWidget(self.ent_desde)
        fechas.addWidget(QLabel("a"))
        fechas.addWidget(self.ent_hasta)
        self.chk_archivados = QCheckBox("Incluir archivados")
        self.chk_archivados.setChecked(bool(c.get("incluir_archivados")))
        f3.addRow("Texto:", self.ent_texto)
        f3.addRow("Responsable:", self.cmb_resp)
        f3.addRow("Representamos a:", self.cmb_rol)
        f3.addRow("Sin movimientos hace más de:", self.sp_sin_mov)
        f3.addRow("Con vencimientos en los próximos:", self.sp_venc)
        f3.addRow("Fecha de inicio:", fechas)
        f3.addRow("", self.chk_archivados)
        grilla.addWidget(g3, 1, 0, 1, 2)
        lay.addLayout(grilla, 1)

        self.lbl_cuenta = QLabel()
        estilos.rol(self.lbl_cuenta, "subtitulo")
        lay.addWidget(self.lbl_cuenta)

        botones = QHBoxLayout()
        limpiar = QPushButton("Limpiar todo")
        limpiar.clicked.connect(self.limpiar)
        guardar = QPushButton("Guardar como listado...")
        guardar.setToolTip("Queda en el menú lateral con la cantidad de expedientes que cumplen")
        guardar.clicked.connect(self.guardar_listado)
        botones.addWidget(limpiar)
        botones.addWidget(guardar)
        botones.addStretch()
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        aplicar = QPushButton("Ver expedientes")
        estilos.variante(aplicar, "primario")
        aplicar.setDefault(True)
        aplicar.clicked.connect(self.aplicar)
        botones.addWidget(cancelar)
        botones.addWidget(aplicar)
        lay.addLayout(botones)

        for w in (self.l_localidades, self.l_fueros, self.l_estados, self.l_etiquetas):
            w.itemChanged.connect(lambda _: self._contar())
        for w in (self.ent_texto, self.ent_desde, self.ent_hasta):
            w.textChanged.connect(lambda _: self._contar())
        for w in (self.sp_sin_mov, self.sp_venc):
            w.valueChanged.connect(lambda _: self._contar())
        self.cmb_juzgado.currentTextChanged.connect(lambda _: self._contar())
        self.cmb_resp.currentTextChanged.connect(lambda _: self._contar())
        self.cmb_rol.currentIndexChanged.connect(lambda _: self._contar())
        self.chk_archivados.toggled.connect(lambda _: self._contar())
        self.nombre_listado = nombre_listado
        self._contar()

    def leer(self):
        c = {"texto": self.ent_texto.text().strip(), "localidades": _marcados(self.l_localidades),
             "fueros": _marcados(self.l_fueros), "juzgado": self.cmb_juzgado.currentText().strip(),
             "estados": _marcados(self.l_estados), "etiquetas": _marcados(self.l_etiquetas),
             "responsable": self.cmb_resp.currentText().strip(),
             "cliente_rol": "" if self.cmb_rol.currentIndex() == 0 else self.cmb_rol.currentText(),
             "sin_movimiento_dias": self.sp_sin_mov.value(), "con_vencimiento_dias": self.sp_venc.value(),
             "inicio_desde": self.ent_desde.text().strip(), "inicio_hasta": self.ent_hasta.text().strip(),
             "incluir_archivados": self.chk_archivados.isChecked()}
        return {k: v for k, v in c.items() if v}

    def _contar(self):
        n = len(listados.filtrar(self.leer()))
        self.lbl_cuenta.setText(f"{n} expediente{'s' if n != 1 else ''} cumple{'n' if n != 1 else ''} estos requisitos.")

    def limpiar(self):
        for w in (self.l_localidades, self.l_fueros, self.l_estados, self.l_etiquetas):
            for i in range(w.count()):
                w.item(i).setCheckState(Qt.CheckState.Unchecked)
        for w in (self.ent_texto, self.ent_desde, self.ent_hasta):
            w.clear()
        self.cmb_juzgado.setCurrentText("")
        self.cmb_resp.setCurrentText("")
        self.cmb_rol.setCurrentIndex(0)
        self.sp_sin_mov.setValue(0)
        self.sp_venc.setValue(0)
        self.chk_archivados.setChecked(False)

    def aplicar(self):
        self.criterios = self.leer()
        self.accept()

    def guardar_listado(self):
        sugerido = self.nombre_listado or listados.describir(self.leer())[:60] or "Mi listado"
        nombre, ok = QInputDialog.getText(self, "Guardar listado", "Nombre del listado:", text=sugerido)
        if ok and nombre.strip():
            self.criterios = self.leer()
            self.id_listado = listados.guardar_listado(nombre.strip(), self.criterios, self.id_listado)
            self.nombre_listado = nombre.strip()
            self.accept()


# ==========================================
# HISTORIAL DE CONSULTAS
# ==========================================
class DialogoHistorial(QDialog):
    def __init__(self, abrir_expediente, parent=None):
        super().__init__(parent)
        self._abrir = abrir_expediente
        self.setWindowTitle("Historial de expedientes consultados")
        self.resize(820, 560)
        lay = QVBoxLayout(self)
        fila = QHBoxLayout()
        self.buscar = QLineEdit()
        self.buscar.setPlaceholderText("Buscar en el historial...")
        self.buscar.setClearButtonEnabled(True)
        self.cmb_periodo = QComboBox()
        self.cmb_periodo.addItems(["Hoy", "Últimos 7 días", "Últimos 30 días", "Todo"])
        self.cmb_periodo.setCurrentIndex(1)
        fila.addWidget(self.buscar, 1)
        fila.addWidget(self.cmb_periodo)
        lay.addLayout(fila)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Fecha y hora", "Expediente", "Carátula", "Usuario", "id"])
        self.tree.hideColumn(4)
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 140)
        self.tree.setColumnWidth(1, 130)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tree.setToolTip("Doble clic para volver a abrir el expediente")
        self.tree.itemDoubleClicked.connect(self._abrir_item)
        lay.addWidget(self.tree, 1)
        nota = QLabel("IUSer anota cada expediente que abrís. Esta lista no aparece en el día a día: solo acá.")
        estilos.rol(nota, "ayuda")
        lay.addWidget(nota)
        self.buscar.textChanged.connect(lambda _: self.cargar())
        self.cmb_periodo.currentIndexChanged.connect(lambda _: self.cargar())
        self.cargar()

    def cargar(self):
        dias = [1, 7, 30, None][self.cmb_periodo.currentIndex()]
        self.tree.clear()
        for h in listados.historial(dias, self.buscar.text().strip()):
            item = QTreeWidgetItem([h["momento"].strftime("%d/%m/%Y %H:%M"), h["nro_exp"], h["caratula"],
                                    h["usuario"], str(h["id_exp"])])
            self.tree.addTopLevelItem(item)

    def _abrir_item(self, item, _col):
        self._abrir(item.text(4))
        self.accept()


# ==========================================
# ETIQUETAS DE UN EXPEDIENTE
# ==========================================
class DialogoEtiquetas(QDialog):
    def __init__(self, id_exp, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.setWindowTitle("Etiquetas del expediente")
        self.resize(420, 460)
        lay = QVBoxLayout(self)
        ayuda = QLabel("Marcá las etiquetas de este expediente. Sirven para armar listados "
                       "(por ejemplo: 'Cobrar honorarios', 'Esperando pericia', 'Cliente moroso').")
        ayuda.setWordWrap(True)
        estilos.rol(ayuda, "ayuda")
        lay.addWidget(ayuda)
        self.lista = QListWidget()
        lay.addWidget(self.lista, 1)
        fila = QHBoxLayout()
        self.ent_nueva = QLineEdit()
        self.ent_nueva.setPlaceholderText("Nueva etiqueta...")
        self.ent_nueva.returnPressed.connect(self.crear)
        b = QPushButton("Crear")
        b.clicked.connect(self.crear)
        b_color = QPushButton("Color...")
        b_color.setToolTip("Cambiar el color de la etiqueta elegida")
        b_color.clicked.connect(self.cambiar_color)
        b_borrar = QPushButton("Borrar")
        b_borrar.setToolTip("Borra la etiqueta de todos los expedientes")
        b_borrar.clicked.connect(self.borrar)
        fila.addWidget(self.ent_nueva, 1)
        fila.addWidget(b)
        fila.addWidget(b_color)
        fila.addWidget(b_borrar)
        lay.addLayout(fila)
        botones = QHBoxLayout()
        botones.addStretch()
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        guardar = QPushButton("Guardar")
        estilos.variante(guardar, "primario")
        guardar.clicked.connect(self.guardar)
        botones.addWidget(cancelar)
        botones.addWidget(guardar)
        lay.addLayout(botones)
        self.cargar(set(listados.etiquetas_de(id_exp)))

    def cargar(self, marcadas):
        self.lista.clear()
        for e in listados.etiquetas():
            item = QListWidgetItem(icono_color(e["color"], 14), e["nombre"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setData(Qt.ItemDataRole.UserRole, e["id"])
            item.setCheckState(Qt.CheckState.Checked if e["id"] in marcadas else Qt.CheckState.Unchecked)
            self.lista.addItem(item)

    def _marcadas(self):
        return set(_marcados(self.lista))

    def crear(self):
        nombre = self.ent_nueva.text().strip()
        if not nombre:
            return
        marcadas = self._marcadas()
        marcadas.add(listados.crear_etiqueta(nombre))
        self.ent_nueva.clear()
        self.cargar(marcadas)

    def cambiar_color(self):
        item = self.lista.currentItem()
        if not item:
            return
        color = QColorDialog.getColor(parent=self, title="Color de la etiqueta")
        if color.isValid():
            import base_datos
            conn = base_datos.conectar()
            conn.execute("UPDATE etiquetas SET color=? WHERE id=?", (color.name(), item.data(Qt.ItemDataRole.UserRole)))
            conn.commit(); conn.close()
            self.cargar(self._marcadas())

    def borrar(self):
        item = self.lista.currentItem()
        if item and QMessageBox.question(self, "Borrar etiqueta",
                                         f"¿Borrar la etiqueta «{item.text()}» de todos los expedientes?") == QMessageBox.StandardButton.Yes:
            marcadas = self._marcadas()
            listados.borrar_etiqueta(item.data(Qt.ItemDataRole.UserRole))
            self.cargar(marcadas)

    def guardar(self):
        listados.asignar_etiquetas(self.id_exp, sorted(self._marcadas()))
        self.accept()


# ==========================================
# EXPORTAR UN LISTADO
# ==========================================
def exportar(parent, filas, titulo):
    """Pregunta formato y guarda el listado en Excel (CSV) o PDF."""
    opciones = ["PDF (para imprimir o enviar)", "Excel (CSV)"]
    eleccion, ok = QInputDialog.getItem(parent, "Exportar listado", "Formato:", opciones, 0, False)
    if not ok:
        return
    nombres = {e["id"]: e["nombre"] for e in listados.etiquetas()}
    base = os.path.join(rutas.BASE_DOCUMENTOS, f"Listado {date.today():%Y-%m-%d}")
    if eleccion.startswith("Excel"):
        ruta, _ = QFileDialog.getSaveFileName(parent, "Guardar listado", base + ".csv", "Excel / CSV (*.csv)")
        if not ruta:
            return
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["N° de expediente", "Carátula", "Estado", "Localidad", "Fuero", "Organismo",
                        "Último movimiento", "Etiquetas", "Próximo paso", "Responsable"])
            for x in filas:
                w.writerow([x["nro_exp"], x["caratula"], x["estado"], x["localidad"], x["fuero"], x["organismo"],
                            x["ultimo_mov"].strftime("%d/%m/%Y") if x["ultimo_mov"] else "",
                            ", ".join(nombres.get(i, "") for i in x["etiquetas"]), x["proximo_paso"], x["responsable"]])
        QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))
        return
    ruta, _ = QFileDialog.getSaveFileName(parent, "Guardar listado", base + ".pdf", "PDF (*.pdf)")
    if not ruta:
        return
    import html as h
    filas_html = "".join(
        f"<tr><td>{h.escape(x['nro_exp'])}</td><td>{h.escape(x['caratula'])}</td><td>{h.escape(x['estado'])}</td>"
        f"<td>{h.escape(x['organismo'])}</td><td>{x['ultimo_mov'].strftime('%d/%m/%Y') if x['ultimo_mov'] else ''}</td>"
        f"<td>{h.escape(x['proximo_paso'])}</td></tr>" for x in filas)
    cuerpo = (f"<h1>{h.escape(titulo)}</h1><p>{len(filas)} expedientes · {date.today():%d/%m/%Y}</p>"
              f"<table><tr><th>Expediente</th><th>Carátula</th><th>Estado</th><th>Organismo</th>"
              f"<th>Últ. mov.</th><th>Próximo paso</th></tr>{filas_html}</table>")

    def listo(ok, r):
        if ok:
            QDesktopServices.openUrl(QUrl.fromLocalFile(r))
        else:
            QMessageBox.critical(parent, "Error", "No se pudo generar el PDF.")
    pdf_export.html_a_pdf(pdf_export.documento_html(cuerpo, titulo), ruta, listo, horizontal=True)
