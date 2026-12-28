import sys
import os
import base64
import json
from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QWidget, QLineEdit, 
                             QComboBox, QPushButton, QHBoxLayout, QMessageBox, QFileDialog, QStatusBar)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtCore import QUrl, Qt, QMarginsF
from PyQt6.QtGui import QPageLayout, QPageSize, QShortcut, QKeySequence
import html as html_lib

import base_datos
import estilos
import rutas
from datetime import datetime

# IMPORTAMOS TUS PLANTILLAS
from template_manager import GestorPlantillas

class ProxyEditorQuill:
    """Esta clase actúa como un 'traductor' entre el GestorPlantillas y Quill"""
    def __init__(self, main_window):
        self.main_window = main_window

    def insertHtml(self, html):
        self.main_window.insertar_html_en_editor(html)

    def setHtml(self, html):
        self.main_window.cargar_html_completo(html)

    def insertPlainText(self, text):
        self.main_window.insertar_texto_en_editor(text)
        
    def append(self, text):
        self.main_window.insertar_texto_en_editor(text)


class EditorProfesional(QMainWindow):
    def __init__(self, id_exp, id_mov=None, callback_actualizar=None):
        super().__init__()
        self.setWindowTitle("Procesador de Textos IUSer Pro (Quill)")
        self.resize(1000, 800)
        
        self.id_exp = id_exp
        self.id_mov = id_mov
        self.callback_actualizar = callback_actualizar

        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        layout_principal = QVBoxLayout(widget_central)

        # --- BARRA SUPERIOR ---
        f_datos = QHBoxLayout()
        self.ent_fecha = QLineEdit(datetime.now().strftime("%d/%m/%Y")); self.ent_fecha.setFixedWidth(100)
        self.cmb_origen = QComboBox(); self.cmb_origen.addItems(estilos.ORIGENES)
        self.cmb_origen.setToolTip("Quién origina el movimiento (define su color en el expediente)")
        self.ent_fecha.setToolTip("Fecha del movimiento (dd/mm/aaaa)")
        self.ent_titulo = QLineEdit(); self.ent_titulo.setPlaceholderText("Nombre del movimiento"); self.ent_titulo.setToolTip("Nombre con que se ve en el expediente")
        
        btn_guardar = QPushButton("Guardar")
        estilos.variante(btn_guardar, "primario")
        btn_guardar.clicked.connect(self.guardar_mov)

        # RECUPERAMOS LOS BOTONES
        self.btn_plantillas = QPushButton("Plantillas")
        self.btn_importar = QPushButton("Importar")
        self.btn_pdf = QPushButton("Generar PDF")
        
        estilo_gris = "background-color: #e0e0e0; color: #333; font-weight: bold; padding: 8px; border: 1px solid #ccc; border-radius: 3px;"
        estilos.variante(self.btn_pdf, "suave")
        
        self.btn_plantillas.clicked.connect(self.abrir_buscador_plantillas)
        self.btn_importar.clicked.connect(self.importar_archivo)
        self.btn_pdf.clicked.connect(self.exportar_a_pdf)

        f_datos.addWidget(self.ent_fecha)
        f_datos.addWidget(self.cmb_origen)
        f_datos.addWidget(self.ent_titulo)
        f_datos.addStretch()
        f_datos.addWidget(self.btn_plantillas)
        f_datos.addWidget(self.btn_importar)
        f_datos.addWidget(self.btn_pdf)
        f_datos.addWidget(btn_guardar)
        layout_principal.addLayout(f_datos)

        # --- EL NAVEGADOR (EDITOR WEB QUILL) ---
        self.web_view = QWebEngineView()
        
        ajustes = self.web_view.settings()
        ajustes.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        ajustes.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        ajustes.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)

        ruta_base = os.path.dirname(os.path.abspath(__file__))
        ruta_html = os.path.join(rutas.ASSETS, "editor.html")
        
        if not os.path.exists(ruta_html):
            QMessageBox.critical(self, "Error Fatal", f"No se encontró el archivo:\n{ruta_html}")
            
        self.web_view.setUrl(QUrl.fromLocalFile(ruta_html))
        layout_principal.addWidget(self.web_view)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        
        self.web_view.loadFinished.connect(self.cargar_datos_al_editor)

        # Ctrl+S guarda, como en cualquier procesador de textos
        QShortcut(QKeySequence("Ctrl+S"), self).activated.connect(self.guardar_mov)
        self._pagina_pdf = None  # se mantiene viva mientras se genera el PDF

    # ==========================================
    # FUNCIONES DE INYECCIÓN JAVASCRIPT SEGURAS
    # ==========================================
    def insertar_html_en_editor(self, html):
        html_seguro = json.dumps(html)
        script = f"""
            var range = quill.getSelection();
            var index = range ? range.index : quill.getLength();
            quill.clipboard.dangerouslyPasteHTML(index, {html_seguro});
        """
        self.web_view.page().runJavaScript(script)

    def cargar_html_completo(self, html):
        # json.dumps escapa comillas, barras y saltos de línea: el contenido llega intacto a JavaScript
        self.web_view.page().runJavaScript(f"setEditorHtml({json.dumps(html or '')});")

    def insertar_texto_en_editor(self, text):
        texto_seguro = json.dumps(text)
        script = f"""
            var range = quill.getSelection();
            var index = range ? range.index : quill.getLength();
            quill.insertText(index, {texto_seguro});
        """
        self.web_view.page().runJavaScript(script)

    # ==========================================
    # ACCIONES DE LOS BOTONES
    # ==========================================
    def abrir_buscador_plantillas(self):
        proxy = ProxyEditorQuill(self)
        dlg = GestorPlantillas(proxy, self.id_exp)
        dlg.exec()

    def importar_archivo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importar Archivo", "", "Archivos Soportados (*.docx *.txt *.png *.jpg *.jpeg)")
        if not path: return
        
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == '.docx':
                try:
                    # mammoth conserva negritas, cursivas, listas y títulos
                    import mammoth
                    with open(path, "rb") as f:
                        html = mammoth.convert_to_html(f).value
                    self.insertar_html_en_editor(html)
                    self.status.showMessage("Archivo Word importado con formato", 3000)
                except ImportError:
                    # Respaldo si mammoth no está instalado: solo texto, un párrafo por línea
                    import docx
                    doc = docx.Document(path)
                    html = "".join(f"<p>{html_lib.escape(p.text)}</p>" if p.text.strip() else "<p><br></p>"
                                   for p in doc.paragraphs)
                    self.insertar_html_en_editor(html)
                    self.status.showMessage("Word importado sin formato (instale 'mammoth' para conservarlo)", 5000)

            elif ext == '.txt':
                with open(path, 'r', encoding='utf-8') as f: 
                    self.insertar_texto_en_editor(f.read())
            
            elif ext in ['.png', '.jpg', '.jpeg']:
                with open(path, "rb") as img_file: 
                    b64 = base64.b64encode(img_file.read()).decode('utf-8')
                self.insertar_html_en_editor(f'<br><img src="data:image/{ext[1:]};base64,{b64}" /><br>')
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo importar: {str(e)}")

    def cargar_datos_al_editor(self, ok):
        if not ok: return
        if self.id_mov:
            conn = base_datos.conectar()
            datos = conn.execute("SELECT fecha, titulo, contenido, origen FROM movimientos WHERE id=?", (self.id_mov,)).fetchone()
            conn.close()
            if datos:
                self.ent_fecha.setText(datos[0])
                self.ent_titulo.setText(datos[1])
                self.cmb_origen.setCurrentText(datos[3] if datos[3] else "Otros")
                
                self.cargar_html_completo(datos[2])

    def guardar_mov(self):
        self.web_view.page().runJavaScript("getEditorHtml();", self._finalizar_guardado)

    def _finalizar_guardado(self, html_content):
        fecha = self.ent_fecha.text()
        titulo = self.ent_titulo.text().strip() or "Escrito"
        origen = self.cmb_origen.currentText()
        
        if html_content is None:
            QMessageBox.critical(self, "Error", "No se pudo leer el contenido del editor. No se guardó nada.")
            return
        if html_content == "<p><br></p>": html_content = ""
            
        conn = base_datos.conectar()
        if self.id_mov:
            conn.execute("UPDATE movimientos SET fecha=?, titulo=?, contenido=?, origen=? WHERE id=?", 
                         (fecha, titulo, html_content, origen, self.id_mov))
        else:
            conn.execute("INSERT INTO movimientos (id_exp, fecha, hora, titulo, contenido, origen, tipo) VALUES (?,?,'00:00',?,?,?,'escrito')",
                         (self.id_exp, fecha, titulo, html_content, origen))
        conn.commit()
        conn.close()
        
        if self.callback_actualizar: self.callback_actualizar()
        self.close()

    # ==========================================
    # EXPORTACIÓN A PDF CON MEMBRETE
    # ==========================================
    def exportar_a_pdf(self):
        nombre_sugerido = "".join(c for c in self.ent_titulo.text() if c.isalnum() or c in " -_").strip() or "escrito"
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar a PDF", f"{nombre_sugerido}.pdf", "PDF Files (*.pdf)")
        if not ruta: return
        if not ruta.lower().endswith(".pdf"): ruta += ".pdf"
        self.status.showMessage("Generando PDF...")
        self.web_view.page().runJavaScript("getEditorHtml();", lambda html: self._generar_pdf(ruta, html or ""))

    def _generar_pdf(self, ruta, contenido):
        documento = armar_html_impresion(contenido, base_datos.obtener_perfil(),
                                         QUrl.fromLocalFile(os.path.join(rutas.ASSETS, "quill", "quill.snow.css")).toString())

        # Página invisible: imprime solo la hoja (sin barra de herramientas ni fondo gris)
        self._pagina_pdf = QWebEnginePage(self)
        # El archivo temporal va a la carpeta temporal de Windows: instalado, la carpeta del
        # programa es de solo lectura.
        import tempfile
        ruta_tmp_dir = tempfile.gettempdir()

        def al_cargar(ok):
            if not ok:
                self.status.showMessage("No se pudo preparar el PDF", 5000)
                try: os.remove(ruta_tmp)
                except OSError: pass
                return
            diseno = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                 QMarginsF(25.0, 15.0, 20.0, 20.0), QPageLayout.Unit.Millimeter)
            self._pagina_pdf.printToPdf(ruta, diseno)

        def al_terminar(ruta_pdf, exito):
            self._pagina_pdf = None
            if exito:
                self.status.showMessage("PDF generado", 4000)
                QMessageBox.information(self, "Éxito", f"PDF generado:\n{ruta_pdf}")
            else:
                QMessageBox.critical(self, "Error", "No se pudo escribir el PDF. ¿Está abierto en otro programa?")

        # Se usa un archivo temporal y no setHtml(), porque setHtml falla con más de 2 MB
        # (pasa fácil si el escrito tiene imágenes pegadas)
        ruta_tmp = os.path.join(ruta_tmp_dir, f"iuser_impresion_{os.getpid()}.html")
        with open(ruta_tmp, "w", encoding="utf-8") as f:
            f.write(documento)

        def al_terminar_y_limpiar(ruta_pdf, exito):
            try: os.remove(ruta_tmp)
            except OSError: pass
            al_terminar(ruta_pdf, exito)

        self._pagina_pdf.loadFinished.connect(al_cargar)
        self._pagina_pdf.pdfPrintingFinished.connect(al_terminar_y_limpiar)
        self._pagina_pdf.setUrl(QUrl.fromLocalFile(ruta_tmp))


def armar_html_impresion(contenido, perfil, url_css="quill/quill.snow.css"):
    """Arma la hoja final: membrete (si está activado en el perfil) + el escrito con los estilos de Quill."""
    membrete = ""
    if perfil.get("usar_membrete") and perfil.get("nombre"):
        alineacion = {"Izquierda": "left", "Centro": "center"}.get(perfil.get("posicion"), "right")
        e = html_lib.escape
        lineas = [f"<div class='m-nombre'>{e(perfil['nombre'])}</div>"]
        if perfil.get("estudio_nombre"): lineas.append(f"<div>{e(perfil['estudio_nombre'])}</div>")
        if perfil.get("matricula"): lineas.append(f"<div>Abogado/a · Mat. {e(perfil['matricula'])}</div>")
        if perfil.get("domicilio"): lineas.append(f"<div>{e(perfil['domicilio'])}</div>")
        if perfil.get("domicilio_electronico"): lineas.append(f"<div>Domicilio electrónico: {e(perfil['domicilio_electronico'])}</div>")
        contacto = " · ".join(e(x) for x in (perfil.get("telefono"), perfil.get("email")) if x)
        if contacto: lineas.append(f"<div>{contacto}</div>")
        membrete = f"<div class='membrete' style='text-align:{alineacion}'>{''.join(lineas)}</div>"

    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<link href="{url_css}" rel="stylesheet">
<style>
  html, body {{ margin: 0; padding: 0; background: white; }}
  .ql-editor {{ padding: 0; height: auto; overflow: visible; font-family: Arial, sans-serif;
               font-size: 12pt; line-height: 1.5; color: #000; }}
  .ql-font-arial {{ font-family: Arial, sans-serif; }}
  .ql-font-times-new-roman {{ font-family: 'Times New Roman', serif; }}
  .ql-font-courier {{ font-family: 'Courier New', monospace; }}
  .ql-font-georgia {{ font-family: Georgia, serif; }}
  .membrete {{ font-family: Arial, sans-serif; font-size: 9pt; color: #333; line-height: 1.35;
              border-bottom: 1px solid #999; padding-bottom: 6px; margin-bottom: 18px; }}
  .membrete .m-nombre {{ font-size: 11pt; font-weight: bold; color: #000; }}
  p {{ orphans: 3; widows: 3; }}
</style></head>
<body>{membrete}<div class="ql-container ql-snow" style="border:none"><div class="ql-editor">{contenido}</div></div></body></html>"""
