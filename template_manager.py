import base_datos
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget, 
                             QPushButton, QLabel, QMessageBox, QLineEdit, QTextEdit,
                             QListWidgetItem)
from PyQt6.QtCore import Qt
from jinja2 import Environment, Undefined, TemplateSyntaxError
import html as html_lib
from datetime import datetime

class GestorPlantillas(QDialog):
    def __init__(self, editor_proxy=None, id_exp=None):
        super().__init__()
        self.setWindowTitle("Administrador de Plantillas Inteligentes")
        self.resize(800, 500) # Lo hicimos más grande para poder redactar cómodo
        self.editor_proxy = editor_proxy
        self.id_exp = id_exp
        
        self.plantilla_actual_id = None

        layout_principal = QHBoxLayout(self)

        # --- PANEL IZQUIERDO: LISTA DE PLANTILLAS ---
        panel_izq = QVBoxLayout()
        panel_izq.addWidget(QLabel("Tus Plantillas Guardadas:"))
        
        self.lista_plantillas = QListWidget()
        self.lista_plantillas.itemClicked.connect(self.cargar_plantilla_en_editor)
        panel_izq.addWidget(self.lista_plantillas)

        botones_lista = QHBoxLayout()
        btn_nueva = QPushButton("➕ Nueva")
        btn_nueva.clicked.connect(self.limpiar_editor)
        btn_eliminar = QPushButton("🗑️ Eliminar")
        btn_eliminar.setStyleSheet("color: #d32f2f;")
        btn_eliminar.clicked.connect(self.eliminar_plantilla)
        
        botones_lista.addWidget(btn_nueva)
        botones_lista.addWidget(btn_eliminar)
        panel_izq.addLayout(botones_lista)

        # --- PANEL DERECHO: EDITOR DE PLANTILLA ---
        panel_der = QVBoxLayout()
        
        self.ent_nombre = QLineEdit()
        self.ent_nombre.setPlaceholderText("Nombre (ej: Presenta Bono y Tasa)")
        panel_der.addWidget(QLabel("Nombre de la Plantilla:"))
        panel_der.addWidget(self.ent_nombre)

        self.ent_contenido = QTextEdit()
        self.ent_contenido.setPlaceholderText("Escriba aquí el modelo usando las variables:\n/// caratula ///\n/// nro_exp ///\n/// juzgado ///\n/// actor ///\n/// demandado ///\n/// fecha_hoy ///\n/// abogado_nombre ///\n/// abogado_matricula ///")
        panel_der.addWidget(QLabel("Contenido del Escrito:"))
        panel_der.addWidget(self.ent_contenido)

        botones_editor = QHBoxLayout()
        btn_guardar = QPushButton("💾 Guardar Plantilla")
        btn_guardar.setStyleSheet("background-color: #1976d2; color: white; font-weight: bold; padding: 8px; border-radius: 3px;")
        btn_guardar.clicked.connect(self.guardar_plantilla)
        botones_editor.addStretch()
        botones_editor.addWidget(btn_guardar)

        # Botón Insertar (Solo aparece si estamos dentro de un expediente)
        if self.editor_proxy:
            btn_insertar = QPushButton("🚀 Insertar en Escrito")
            btn_insertar.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 8px; border-radius: 3px;")
            btn_insertar.clicked.connect(self.procesar_y_enviar)
            botones_editor.addWidget(btn_insertar)

        panel_der.addLayout(botones_editor)

        # Unimos los dos paneles (1/3 de ancho para la lista, 2/3 para el editor)
        layout_principal.addLayout(panel_izq, 1) 
        layout_principal.addLayout(panel_der, 2) 

        self.cargar_lista()

    # ==========================================
    # LÓGICA DE BASE DE DATOS Y CRUD
    # ==========================================
    def cargar_lista(self):
        self.lista_plantillas.clear()
        conn = base_datos.conectar()
        try:
            plantillas = conn.execute("SELECT id, nombre FROM plantillas ORDER BY nombre COLLATE NOCASE").fetchall()
            for p in plantillas:
                item = QListWidgetItem(p[1] or "(sin nombre)")
                item.setData(Qt.ItemDataRole.UserRole, p[0]) # Escondemos el ID en el item
                self.lista_plantillas.addItem(item)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al cargar: {e}")
        finally:
            conn.close()

    def limpiar_editor(self):
        self.plantilla_actual_id = None
        self.ent_nombre.clear()
        self.ent_contenido.clear()
        self.lista_plantillas.clearSelection()

    def cargar_plantilla_en_editor(self, item):
        self.plantilla_actual_id = item.data(Qt.ItemDataRole.UserRole)
        conn = base_datos.conectar()
        res = conn.execute("SELECT nombre, contenido FROM plantillas WHERE id=?", (self.plantilla_actual_id,)).fetchone()
        conn.close()
        
        if res:
            self.ent_nombre.setText(res[0] or "")
            self.ent_contenido.setPlainText(res[1] or "")

    def guardar_plantilla(self):
        nombre = self.ent_nombre.text().strip()
        contenido = self.ent_contenido.toPlainText().strip()
        
        if not nombre:
            QMessageBox.warning(self, "Atención", "El nombre no puede estar vacío.")
            return

        conn = base_datos.conectar()
        if self.plantilla_actual_id:
            conn.execute("UPDATE plantillas SET nombre=?, contenido=? WHERE id=?", (nombre, contenido, self.plantilla_actual_id))
        else:
            conn.execute("INSERT INTO plantillas (nombre, contenido) VALUES (?, ?)", (nombre, contenido))
        conn.commit()
        conn.close()
        
        QMessageBox.information(self, "Éxito", "Plantilla guardada correctamente.")
        self.cargar_lista()
        self.limpiar_editor()

    def eliminar_plantilla(self):
        if not self.plantilla_actual_id: return
        
        rta = QMessageBox.question(self, "Confirmar", "¿Seguro que desea eliminar esta plantilla?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if rta == QMessageBox.StandardButton.Yes:
            conn = base_datos.conectar()
            conn.execute("DELETE FROM plantillas WHERE id=?", (self.plantilla_actual_id,))
            conn.commit()
            conn.close()
            self.cargar_lista()
            self.limpiar_editor()

    # ==========================================
    # LÓGICA DE INYECCIÓN (JINJA2 -> QUILL)
    # ==========================================
    def procesar_y_enviar(self):
        texto_plantilla = self.ent_contenido.toPlainText()
        if not texto_plantilla.strip():
            QMessageBox.warning(self, "Atención", "El contenido está vacío.")
            return

        try:
            html_final = renderizar_plantilla(texto_plantilla, armar_contexto(self.id_exp))
        except TemplateSyntaxError as e:
            QMessageBox.critical(self, "Error en la plantilla",
                                 f"Revise las variables: cada una debe abrir y cerrar con tres barras.\n"
                                 f"Ejemplo: /// caratula ///\n\nDetalle (línea {e.lineno}): {e.message}")
            return

        self.editor_proxy.insertHtml(html_final)
        self.accept()


# ==========================================
# MOTOR DE PLANTILLAS (sin interfaz: se puede usar y testear por separado)
# ==========================================
class _VariableFaltante(Undefined):
    """Si una variable no existe o está vacía, se deja visible tal cual para completarla a mano."""
    def __str__(self):
        return f"/// {self._undefined_name} ///"


_entorno = Environment(
    variable_start_string="///", variable_end_string="///",
    # Movemos bloques y comentarios a marcas raras para que un '{%' o '{#' en un escrito no rompa nada
    block_start_string="<%%", block_end_string="%%>",
    comment_start_string="<##", comment_end_string="##>",
    undefined=_VariableFaltante, autoescape=True,
)


def armar_contexto(id_exp):
    """Junta los datos del expediente y del perfil profesional en un diccionario de variables."""
    ctx = {"fecha_hoy": datetime.now().strftime("%d/%m/%Y")}
    conn = base_datos.conectar()
    try:
        if id_exp:
            fila = conn.execute(
                "SELECT caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, "
                "dem_nom, dem_cuit, dem_dom, monto_reclamo, fecha_inicio FROM expedientes WHERE id=?",
                (id_exp,)).fetchone()
            if fila:
                claves = ["caratula", "nro_exp", "juzgado", "responsable", "actor", "actor_cuit", "actor_domicilio",
                          "demandado", "demandado_cuit", "demandado_domicilio", "monto_reclamo", "fecha_inicio"]
                ctx.update({k: v for k, v in zip(claves, fila) if v})
    finally:
        conn.close()
    perfil = base_datos.obtener_perfil()
    for clave in ("nombre", "matricula", "telefono", "email", "domicilio"):
        if perfil.get(clave):
            ctx[f"abogado_{clave}"] = perfil[clave]
    return ctx


def renderizar_plantilla(texto, contexto):
    """Reemplaza las /// variables /// y devuelve HTML listo para el editor."""
    es_html = texto.lstrip().startswith("<")
    if not es_html:
        # Texto plano: cada línea pasa a ser un párrafo justificado
        lineas = [html_lib.escape(l) if l.strip() else "<br>" for l in texto.splitlines()]
        texto = "".join(f"<p class='ql-align-justify'>{l}</p>" for l in lineas)
    # En HTML no escapamos el marcado de la plantilla, solo los valores (autoescape)
    return _entorno.from_string(texto).render(**contexto)
