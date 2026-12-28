"""
Planilla de liquidación (tipo Excel) de un expediente.
Se recalcula sola al escribir. Se guarda en el expediente como movimiento y se puede
copiar como tabla (para pegar en Word), exportar a Word o a PDF.
"""
import os
from datetime import date

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QTableWidget,
                             QTableWidgetItem, QComboBox, QPushButton, QMessageBox, QHeaderView, QApplication,
                             QMenu, QAbstractItemView)
from PyQt6.QtCore import Qt, QMimeData, QUrl
from PyQt6.QtGui import QColor, QBrush, QDesktopServices, QShortcut, QKeySequence

import estilos
import generador_docx
import liquidaciones as L
import pdf_export

COL_N, COL_RUBRO, COL_TIPO, COL_BASE, COL_TASA, COL_DESDE, COL_HASTA, COL_NOTA, COL_IMPORTE = range(9)
ENCABEZADOS = ["N°", "Rubro", "Tipo", "Base o fórmula", "Tasa %", "Desde", "Hasta", "Detalle (opcional)", "Importe"]
AYUDAS = {
    COL_BASE: "Un importe (1.500.000,50) o una fórmula que empiece con = (por ejemplo =F1+F2 o =SUMA(F1:F3))",
    COL_TASA: "Para Interés: tasa anual. Para Porcentaje: el porcentaje a aplicar",
    COL_DESDE: "Fecha desde (dd/mm/aaaa), para intereses",
    COL_HASTA: "Fecha hasta (dd/mm/aaaa). Vacío = fecha de la liquidación",
    COL_NOTA: "Texto que reemplaza al detalle automático en el escrito",
}


class DialogoLiquidacion(QDialog):
    def __init__(self, id_exp, caratula, id_liq=None, parent=None):
        super().__init__(parent)
        self.id_exp = id_exp
        self.caratula = caratula
        self.id_liq = id_liq
        self._cargando = False
        self.filas_calc, self.total = [], 0.0
        self.setWindowTitle("Liquidación")
        self.resize(1180, 640)

        lay = QVBoxLayout(self)
        cab = QHBoxLayout()
        form = QFormLayout()
        self.ent_titulo = QLineEdit("Liquidación")
        self.ent_titulo.setToolTip("Nombre con que se guarda en el expediente")
        self.ent_fecha = QLineEdit(date.today().strftime("%d/%m/%Y"))
        self.ent_fecha.setToolTip("Fecha a la que se calcula (se usa como 'hasta' en los intereses sin fecha final)")
        self.ent_fecha.setMaximumWidth(120)
        self.ent_notas = QLineEdit()
        self.ent_notas.setPlaceholderText("Ej.: Intereses a tasa activa del Banco Provincia del Neuquén")
        form.addRow("Título:", self.ent_titulo)
        form.addRow("Calculada al:", self.ent_fecha)
        form.addRow("Nota al pie:", self.ent_notas)
        cab.addLayout(form, 1)
        caja_total = QVBoxLayout()
        lbl_t = QLabel("TOTAL")
        estilos.rol(lbl_t, "seccion")
        self.lbl_total = QLabel("$ 0,00")
        estilos.rol(self.lbl_total, "kpi")
        caja_total.addWidget(lbl_t, 0, Qt.AlignmentFlag.AlignRight)
        caja_total.addWidget(self.lbl_total, 0, Qt.AlignmentFlag.AlignRight)
        caja_total.addStretch()
        cab.addLayout(caja_total)
        lay.addLayout(cab)

        self.tabla = QTableWidget(0, len(ENCABEZADOS))
        self.tabla.setHorizontalHeaderLabels(ENCABEZADOS)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        h = self.tabla.horizontalHeader()
        for col, ancho in [(COL_N, 40), (COL_TIPO, 130), (COL_BASE, 170), (COL_TASA, 70), (COL_DESDE, 95),
                           (COL_HASTA, 95), (COL_IMPORTE, 140)]:
            self.tabla.setColumnWidth(col, ancho)
        h.setSectionResizeMode(COL_RUBRO, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(COL_NOTA, QHeaderView.ResizeMode.Stretch)
        for col, ayuda in AYUDAS.items():
            self.tabla.horizontalHeaderItem(col).setToolTip(ayuda)
        self.tabla.itemChanged.connect(self._cambio)
        lay.addWidget(self.tabla, 1)

        self.lbl_ayuda = QLabel("Fórmulas como en Excel: =F1+F2 · =SUMA(F1:F3) · =F4*21% · =REDONDEAR(F5*0,21;2). "
                                "F1 es el importe de la fila 1. Los decimales van con coma.")
        estilos.rol(self.lbl_ayuda, "ayuda")
        lay.addWidget(self.lbl_ayuda)

        filas_btn = QHBoxLayout()
        self.btn_agregar = QPushButton("+ Agregar rubro")
        self.btn_agregar.setToolTip("Agregar una fila al final (Ctrl+Enter)")
        menu = QMenu(self)
        for tipo in L.TIPOS:
            accion = menu.addAction(tipo, lambda t=tipo: self.agregar_fila({"tipo": t}))
            accion.setToolTip(L.AYUDA_TIPOS[tipo])
        menu.addSeparator()
        menu.addAction("Capital + intereses (2 filas)", self._modelo_capital_intereses)
        menu.addAction("Honorarios + IVA (2 filas)", self._modelo_honorarios)
        self.btn_agregar.setMenu(menu)
        filas_btn.addWidget(self.btn_agregar)
        for texto, accion, ayuda in [("Quitar fila", self.quitar_fila, "Borra la fila elegida"),
                                     ("Subir", lambda: self.mover(-1), "Sube la fila elegida"),
                                     ("Bajar", lambda: self.mover(1), "Baja la fila elegida")]:
            b = QPushButton(texto)
            b.setToolTip(ayuda)
            b.clicked.connect(accion)
            filas_btn.addWidget(b)
        filas_btn.addStretch()
        for texto, accion, ayuda in [("Copiar tabla", self.copiar, "Copia la tabla con formato para pegarla en Word (Ctrl+V)"),
                                     ("Exportar Word", self.exportar_word, "Guarda la tabla como .docx en la carpeta del expediente"),
                                     ("Exportar PDF", self.exportar_pdf, "Guarda la liquidación en PDF en la carpeta del expediente")]:
            b = QPushButton(texto)
            b.setToolTip(ayuda)
            b.clicked.connect(accion)
            filas_btn.addWidget(b)
        guardar = QPushButton("Guardar en el expediente")
        guardar.setToolTip("Queda en el historial del expediente y se puede volver a abrir y actualizar")
        estilos.variante(guardar, "primario")
        guardar.clicked.connect(self.guardar)
        filas_btn.addWidget(guardar)
        lay.addLayout(filas_btn)
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(lambda: self.agregar_fila({"tipo": "Monto"}))

        self.ent_fecha.textChanged.connect(lambda _: self.recalcular())
        if id_liq:
            liq = L.obtener(id_liq) or {}
            self.ent_titulo.setText(liq.get("titulo") or "Liquidación")
            d = liq.get("datos") or {}
            self.ent_fecha.setText(d.get("fecha_calculo") or self.ent_fecha.text())
            self.ent_notas.setText(d.get("notas") or "")
            for f in d.get("filas") or []:
                self.agregar_fila(f, recalcular=False)
        else:
            self._modelo_capital_intereses()
        self.recalcular()

    # ------------------------------------------
    def keyPressEvent(self, e):
        # Enter dentro de la planilla no debe cerrar la ventana
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.tabla.hasFocus():
            return
        super().keyPressEvent(e)

    def _modelo_capital_intereses(self):
        n = self.tabla.rowCount() + 1
        self.agregar_fila({"concepto": "Capital", "tipo": "Monto", "base": ""}, recalcular=False)
        self.agregar_fila({"concepto": "Intereses", "tipo": "Interés", "base": f"=F{n}", "tasa": ""})

    def _modelo_honorarios(self):
        n = self.tabla.rowCount() + 1
        base = f"=SUMA(F1:F{n - 1})" if n > 1 else ""
        self.agregar_fila({"concepto": "Honorarios", "tipo": "Porcentaje", "base": base, "tasa": "20"}, recalcular=False)
        self.agregar_fila({"concepto": "IVA sobre honorarios", "tipo": "Porcentaje", "base": f"=F{n}", "tasa": "21"})

    def agregar_fila(self, datos, recalcular=True):
        self._cargando = True
        fila = self.tabla.rowCount()
        self.tabla.insertRow(fila)
        valores = {COL_RUBRO: datos.get("concepto", ""), COL_BASE: datos.get("base", "") or datos.get("formula", ""),
                   COL_TASA: datos.get("tasa", ""), COL_DESDE: datos.get("desde", ""), COL_HASTA: datos.get("hasta", ""),
                   COL_NOTA: datos.get("nota", "")}
        for col in range(len(ENCABEZADOS)):
            if col == COL_TIPO:
                continue
            item = QTableWidgetItem(str(valores.get(col, "")))
            if col in (COL_N, COL_IMPORTE):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if col in (COL_IMPORTE, COL_TASA, COL_BASE):
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if col in AYUDAS:
                item.setToolTip(AYUDAS[col])
            self.tabla.setItem(fila, col, item)
        combo = QComboBox()
        combo.addItems(L.TIPOS)
        for i, t in enumerate(L.TIPOS):
            combo.setItemData(i, L.AYUDA_TIPOS[t], Qt.ItemDataRole.ToolTipRole)
        combo.setCurrentText(datos.get("tipo") or "Monto")
        combo.currentTextChanged.connect(lambda _: self.recalcular())
        self.tabla.setCellWidget(fila, COL_TIPO, combo)
        self._cargando = False
        if recalcular:
            self.recalcular()
            self.tabla.setCurrentCell(fila, COL_RUBRO)
            self.tabla.editItem(self.tabla.item(fila, COL_RUBRO))

    def quitar_fila(self):
        fila = self.tabla.currentRow()
        if fila >= 0:
            self.tabla.removeRow(fila)
            self.recalcular()

    def mover(self, delta):
        fila = self.tabla.currentRow()
        destino = fila + delta
        if fila < 0 or not 0 <= destino < self.tabla.rowCount():
            return
        datos = self.leer_filas()
        datos[fila], datos[destino] = datos[destino], datos[fila]
        self.tabla.setRowCount(0)
        for d in datos:
            self.agregar_fila(d, recalcular=False)
        self.recalcular()
        self.tabla.setCurrentCell(destino, COL_RUBRO)

    def leer_filas(self):
        filas = []
        for r in range(self.tabla.rowCount()):
            texto = lambda c: (self.tabla.item(r, c).text() if self.tabla.item(r, c) else "").strip()
            tipo = self.tabla.cellWidget(r, COL_TIPO).currentText()
            d = {"concepto": texto(COL_RUBRO), "tipo": tipo, "base": texto(COL_BASE), "tasa": texto(COL_TASA),
                 "desde": texto(COL_DESDE), "hasta": texto(COL_HASTA), "nota": texto(COL_NOTA)}
            if tipo == "Fórmula":
                d["formula"] = d["base"]
            filas.append(d)
        return filas

    def _cambio(self, item):
        if not self._cargando and item.column() not in (COL_N, COL_IMPORTE):
            self.recalcular()

    def recalcular(self):
        if self._cargando:
            return
        self._cargando = True
        try:
            self.filas_calc, self.total = L.calcular(self.leer_filas(), self.ent_fecha.text().strip())
            for r, calc in enumerate(self.filas_calc):
                self.tabla.item(r, COL_N).setText(f"F{r + 1}")
                imp = self.tabla.item(r, COL_IMPORTE)
                imp.setText(L.moneda(calc["importe"]))
                es_sub = calc.get("tipo") == "Subtotal"
                if calc["error"]:
                    imp.setBackground(QBrush(QColor(estilos.PELIGRO_FONDO)))
                    imp.setForeground(QBrush(QColor(estilos.PELIGRO_TEXTO)))
                    imp.setToolTip(calc["error"])
                else:
                    imp.setBackground(QBrush(QColor(estilos.LAVADO if es_sub else estilos.SUPERFICIE)))
                    imp.setForeground(QBrush(QColor(estilos.TEXTO)))
                    imp.setToolTip(calc.get("detalle") or "")
                f = imp.font()
                f.setBold(es_sub)
                imp.setFont(f)
            self.lbl_total.setText(L.moneda(self.total))
        finally:
            self._cargando = False

    # ------------------------------------------
    def _datos(self):
        return {"filas": self.leer_filas(), "fecha_calculo": self.ent_fecha.text().strip(),
                "notas": self.ent_notas.text().strip()}

    def _html(self):
        return L.html_tabla(self.ent_titulo.text().strip(), self.filas_calc, self.total,
                            self.ent_fecha.text().strip(), self.ent_notas.text().strip())

    def _hay_errores(self):
        errores = [f"F{i}: {c['error']}" for i, c in enumerate(self.filas_calc, 1) if c["error"]]
        if errores:
            QMessageBox.warning(self, "Revisá la planilla", "Hay filas con errores:\n\n" + "\n".join(errores))
        return bool(errores)

    def copiar(self):
        self.recalcular()
        datos = QMimeData()
        datos.setHtml(self._html())
        texto = "\n".join(f"{c.get('concepto','')}\t{c.get('detalle','')}\t{L.moneda(c['importe'])}" for c in self.filas_calc)
        datos.setText(texto + f"\nTOTAL\t\t{L.moneda(self.total)}")
        QApplication.clipboard().setMimeData(datos)
        QMessageBox.information(self, "Copiada", "La tabla quedó copiada. Pegala en tu escrito de Word con Ctrl+V.")

    def _ruta_salida(self, extension):
        carpeta = generador_docx.carpeta_expediente(self.id_exp, self.caratula)
        base = generador_docx._limpiar_nombre(f"{date.today():%Y-%m-%d} - {self.ent_titulo.text().strip() or 'Liquidacion'}")
        ruta = os.path.join(carpeta, base + extension)
        n = 2
        while os.path.exists(ruta):
            ruta = os.path.join(carpeta, f"{base} ({n}){extension}")
            n += 1
        return ruta

    def exportar_word(self):
        self.recalcular()
        if self._hay_errores():
            return
        ruta = L.guardar_docx(self._ruta_salida(".docx"), self.ent_titulo.text().strip(), self.filas_calc, self.total,
                              self.ent_fecha.text().strip(), self.ent_notas.text().strip())
        QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))

    def exportar_pdf(self):
        self.recalcular()
        if self._hay_errores():
            return
        ruta = self._ruta_salida(".pdf")
        html = pdf_export.documento_html(
            f"<p>{self.caratula}</p>" + self._html(), self.ent_titulo.text().strip())

        def listo(ok, r):
            if ok:
                QDesktopServices.openUrl(QUrl.fromLocalFile(r))
            else:
                QMessageBox.critical(self, "Error", "No se pudo generar el PDF.")
        pdf_export.html_a_pdf(html, ruta, listo)

    def guardar(self):
        self.recalcular()
        if self._hay_errores():
            return
        titulo = self.ent_titulo.text().strip() or "Liquidación"
        self.id_liq = L.guardar(self.id_exp, titulo, self._datos(), self.total, self.id_liq)
        self.accept()
