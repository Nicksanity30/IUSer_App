import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTreeWidget, QTreeWidgetItem, QLabel, QFrame, QMessageBox)
from PyQt6.QtGui import QFont, QColor, QShortcut, QKeySequence, QDesktopServices
from PyQt6.QtCore import QUrl
import base_datos
import estilos
import generador_docx
import traceback
from text_editor import EditorProfesional
from dialogo_escrito_word import DialogoEscritoWord


def abrir_en_sistema(ruta):
    """Abre un archivo o carpeta con el programa predeterminado (Word, LibreOffice, Explorador)."""
    return QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))

class VentanaCarpeta(QWidget):
    def __init__(self, id_exp, info_exp, callback_cerrar=None):
        super().__init__()
        try:
            self.id_exp = id_exp
            self.caratula = str(info_exp[0] or "Sin Carátula")
            self.callback_cerrar = callback_cerrar
            self.setWindowTitle(f"Carpeta: {info_exp[1]}")
            self.resize(950, 600)

            # Atajo de Salida: Al tocar 'Esc' vuelve a la pestaña anterior (cierra carpeta)
            atajo_esc = QShortcut(QKeySequence("Esc"), self)
            atajo_esc.activated.connect(self.close)

            self.editor_abierto = None
            layout = QVBoxLayout(self)

            layout.setContentsMargins(14, 14, 14, 14)
            layout.setSpacing(10)

            f_azul = QFrame()
            f_azul.setObjectName("tarjeta")
            l_azul = QVBoxLayout(f_azul)
            l_azul.setContentsMargins(16, 12, 16, 12)

            lbl_caratula = QLabel(str(info_exp[0] or "Sin Carátula"))
            lbl_caratula.setWordWrap(True)
            estilos.rol(lbl_caratula, "titulo")
            l_azul.addWidget(lbl_caratula)

            lbl_nro = QLabel(f"Expediente N° {info_exp[1] or 'S/N'}")
            estilos.rol(lbl_nro, "subtitulo")
            l_azul.addWidget(lbl_nro)
            layout.addWidget(f_azul)

            self.tree = QTreeWidget()
            self.tree.setHeaderLabels(["Fecha", "Origen", "Título", "ID"])
            self.tree.hideColumn(3)
            self.tree.setColumnWidth(0, 100)
            self.tree.setColumnWidth(1, 110)
            self.tree.setRootIsDecorated(False)
            self.tree.setAlternatingRowColors(True)
            self.tree.setToolTip("Doble clic en un movimiento para ver o editar su escrito.\n"
                                 "Los escritos Word (📝) se abren en Word o LibreOffice.")
            self.tree.itemDoubleClicked.connect(self.editar_mov)
            layout.addWidget(self.tree)

            f_botones = QHBoxLayout()
            btn_nuevo = QPushButton("Escrito interno")
            btn_nuevo.setToolTip("Inicia el editor de textos para cargar un nuevo escrito o proveído.")
            estilos.variante(btn_nuevo, "suave")
            btn_nuevo.clicked.connect(lambda: self.lanzar_editor())
            
            btn_resaltar = QPushButton("Resaltar")
            btn_resaltar.setToolTip("Destaca el movimiento seleccionado (o lo vuelve a la normalidad).")
            estilos.variante(btn_resaltar, "alerta")
            btn_resaltar.clicked.connect(self.resaltar_mov)
            
            btn_borrar = QPushButton("Borrar")
            btn_borrar.setToolTip("Elimina definitivamente el movimiento seleccionado.")
            estilos.variante(btn_borrar, "peligro")
            btn_borrar.clicked.connect(self.borrar_mov)

            btn_word = QPushButton("Nuevo escrito Word")
            btn_word.setToolTip("Genera un escrito .docx desde una plantilla Word, con los datos del expediente ya completados, y lo abre en Word.")
            estilos.variante(btn_word, "primario")
            btn_word.clicked.connect(self.nuevo_escrito_word)

            btn_carpeta = QPushButton("Abrir carpeta")
            btn_carpeta.setToolTip("Abre en el Explorador la carpeta donde se guardan los escritos y documentos de este expediente.")
            btn_carpeta.clicked.connect(lambda: abrir_en_sistema(generador_docx.carpeta_expediente(self.id_exp, self.caratula)))

            # acciones del movimiento seleccionado a la izquierda, crear a la derecha
            f_botones.addWidget(btn_resaltar)
            f_botones.addWidget(btn_borrar)
            f_botones.addStretch()
            f_botones.addWidget(btn_carpeta)
            f_botones.addWidget(btn_nuevo)
            f_botones.addWidget(btn_word)
            layout.addLayout(f_botones)

            self.refrescar_movimientos()
            
        except Exception as e:
            error_msg = traceback.format_exc()
            QMessageBox.critical(self, "Error Crítico", f"Falló al abrir la carpeta:\n\n{error_msg}")

    def closeEvent(self, event):
        if self.callback_cerrar:
            self.callback_cerrar(self.id_exp)
        super().closeEvent(event)

    def refrescar_movimientos(self):
        try:
            self.tree.clear()
            conn = base_datos.conectar(); cursor = conn.cursor()
            cursor.execute("SELECT id, fecha, origen, titulo, resaltado, archivo FROM movimientos WHERE id_exp=? ORDER BY id ASC", (self.id_exp,))
            for fila in cursor.fetchall():
                val_fecha = str(fila[1] if fila[1] is not None else "")
                val_origen = str(fila[2] if fila[2] is not None else "Otros")
                val_titulo = str(fila[3] if fila[3] is not None else "Sin Título")
                if fila[5]: val_titulo = "📝 " + val_titulo
                val_id = str(fila[0])
                item = QTreeWidgetItem([val_fecha, val_origen, val_titulo, val_id])
                if fila[4] == 1: 
                    for col in range(3): item.setBackground(col, QColor(estilos.RESALTADO_FONDO)); item.setForeground(col, QColor(estilos.RESALTADO_TEXTO)); font = item.font(col); font.setBold(True); item.setFont(col, font)
                self.tree.addTopLevelItem(item)
            conn.close()
        except Exception as e:
            error_msg = traceback.format_exc()
            QMessageBox.critical(self, "Error de Base de Datos", f"No se pudieron cargar los movimientos:\n\n{error_msg}")

    def resaltar_mov(self):
        item = self.tree.currentItem()
        if item:
            id_mov = item.text(3)
            conn = base_datos.conectar()
            estado = conn.execute("SELECT resaltado FROM movimientos WHERE id=?", (id_mov,)).fetchone()[0]
            conn.execute("UPDATE movimientos SET resaltado=? WHERE id=?", (0 if estado == 1 else 1, id_mov))
            conn.commit(); conn.close()
            self.refrescar_movimientos()

    def borrar_mov(self):
        item = self.tree.currentItem()
        if item:
            aviso = '¿Eliminar movimiento?'
            if item.text(2).startswith("📝"):
                aviso += "\n\n(El archivo Word NO se borra: queda en la carpeta del expediente.)"
            reply = QMessageBox.question(self, 'Borrar', aviso, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                conn = base_datos.conectar(); conn.execute("DELETE FROM movimientos WHERE id=?", (item.text(3),)); conn.commit(); conn.close()
                self.refrescar_movimientos()

    def editar_mov(self, item, column):
        conn = base_datos.conectar()
        fila = conn.execute("SELECT archivo FROM movimientos WHERE id=?", (item.text(3),)).fetchone()
        conn.close()
        archivo = fila[0] if fila else None
        if archivo:
            if os.path.exists(archivo):
                abrir_en_sistema(archivo)
            else:
                QMessageBox.warning(self, "Archivo no encontrado",
                                    f"No se encontró el escrito Word:\n{archivo}\n\n"
                                    "Puede haber sido movido o renombrado desde el Explorador.")
            return
        self.lanzar_editor(item.text(3))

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
