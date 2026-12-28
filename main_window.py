import sys
import os
import html
import logging
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QButtonGroup, QMenu, 
                             QPushButton, QLineEdit, QTreeWidget, QTreeWidgetItem, 
                             QLabel, QFrame, QSplitter, QDialog, QFormLayout, 
                             QComboBox, QTabWidget, QCalendarWidget, QScrollArea, 
                             QMessageBox, QMenuBar, QCheckBox, QTabBar, QListWidget, 
                             QGridLayout, QHeaderView, QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, QUrl, QSettings, QTimer
from PyQt6.QtGui import QTextCharFormat, QFont, QColor, QAction, QDesktopServices, QPixmap, QPainter, QPen, QIcon

# Importaciones de tu arquitectura
import base_datos
import estilos
import rutas
import juzgados
import generador_docx
from folder_view import VentanaCarpeta
from agenda_view import VentanaAgenda
from dialogo_organismos import DialogoOrganismos
from dialogo_movimiento import DialogoColores
from inicio_view import PanelInicio
from widgets import CalendarioAnilladoWidget, etiqueta_estado, separador
from datetime import datetime

# Los colores viven en estilos.py (paleta C: celeste y gris perla)

# === BASE DE DATOS JUDICIAL INTEGRADA (NEUQUÉN) ===
# Organismos precargados desde la Guía Judicial oficial (assets/juzgados.json)
ESTRUCTURA_JUDICIAL = juzgados.estructura()

# === VENTANA: CONFIGURACIÓN DE USUARIO ===
class VentanaPerfil(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración del Perfil Profesional")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.resize(450, 400)
        
        layout = QVBoxLayout(self)
        lbl_info = QLabel("<b>Complete sus datos para automatizar el Membrete en sus PDFs:</b>")
        layout.addWidget(lbl_info)
        
        form = QFormLayout()
        self.ent_nombre = QLineEdit()
        self.ent_mat = QLineEdit()
        self.ent_tel = QLineEdit()
        self.ent_mail = QLineEdit()
        self.ent_dom = QLineEdit()
        
        form.addRow("Nombre / Estudio:", self.ent_nombre)
        form.addRow("Matrícula:", self.ent_mat)
        form.addRow("Teléfono:", self.ent_tel)
        form.addRow("Email:", self.ent_mail)
        form.addRow("Domicilio Legal:", self.ent_dom)
        layout.addLayout(form)
        
        layout.addWidget(QLabel("<hr><b>Ajustes del Membrete:</b>"))
        
        self.chk_usar = QCheckBox("Incluir membrete automáticamente al exportar a PDF")
        layout.addWidget(self.chk_usar)
        
        f_pos = QHBoxLayout()
        f_pos.addWidget(QLabel("Posición en la hoja:"))
        self.cmb_posicion = QComboBox()
        self.cmb_posicion.addItems(["Izquierda", "Centro", "Derecha"])
        f_pos.addWidget(self.cmb_posicion)
        layout.addLayout(f_pos)
        
        btn_guardar = QPushButton("Guardar cambios")
        estilos.variante(btn_guardar, "primario")
        btn_guardar.clicked.connect(self.guardar_datos)
        layout.addWidget(btn_guardar)
        
        self.cargar_datos()

    def cargar_datos(self):
        conn = base_datos.conectar()
        usr = conn.execute("SELECT nombre, matricula, telefono, email, domicilio, usar_membrete, posicion FROM usuario WHERE id=1").fetchone()
        conn.close()
        if usr:
            self.ent_nombre.setText(usr[0])
            self.ent_mat.setText(usr[1])
            self.ent_tel.setText(usr[2])
            self.ent_mail.setText(usr[3])
            self.ent_dom.setText(usr[4])
            self.chk_usar.setChecked(bool(usr[5]))
            self.cmb_posicion.setCurrentText(usr[6])

    def guardar_datos(self):
        conn = base_datos.conectar()
        conn.execute("UPDATE usuario SET nombre=?, matricula=?, telefono=?, email=?, domicilio=?, usar_membrete=?, posicion=? WHERE id=1",
                     (self.ent_nombre.text(), self.ent_mat.text(), self.ent_tel.text(), self.ent_mail.text(), self.ent_dom.text(), 
                      int(self.chk_usar.isChecked()), self.cmb_posicion.currentText()))
        conn.commit(); conn.close()
        QMessageBox.information(self, "Guardado", "Perfil actualizado correctamente.")
        self.accept()

# === VENTANA: CONFIGURAR ENLACES RÁPIDOS ===
class VentanaConfigEnlaces(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurar Accesos Rápidos")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.resize(500, 450)
        self.settings = QSettings("IUSer", "Preferencias")
        
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs)

        tab_webs = QWidget()
        form_webs = QFormLayout(tab_webs)
        self.webs_inputs = []
        for i in range(1, 5):
            nom = QLineEdit(self.settings.value(f"web{i}_nom", f"Sitio Web {i}"))
            url = QLineEdit(self.settings.value(f"web{i}_url", "https://"))
            form_webs.addRow(f"Nombre Botón {i}:", nom)
            form_webs.addRow(f"URL {i}:", url)
            self.webs_inputs.append((nom, url))
        tabs.addTab(tab_webs, "🌐 Sitios Web")

        tab_codigos = QWidget()
        form_codigos = QFormLayout(tab_codigos)
        self.codigos_inputs = []
        for i in range(1, 5):
            nom = QLineEdit(self.settings.value(f"cod{i}_nom", f"Código {i}"))
            url = QLineEdit(self.settings.value(f"cod{i}_url", "https://"))
            form_codigos.addRow(f"Nombre Código {i}:", nom)
            form_codigos.addRow(f"URL {i}:", url)
            self.codigos_inputs.append((nom, url))
        tabs.addTab(tab_codigos, "📚 Códigos y Leyes")

        btn_guardar = QPushButton("Guardar enlaces")
        estilos.variante(btn_guardar, "primario")
        btn_guardar.clicked.connect(self.guardar_enlaces)
        layout.addWidget(btn_guardar)

    def guardar_enlaces(self):
        for i, (nom, url) in enumerate(self.webs_inputs, 1):
            self.settings.setValue(f"web{i}_nom", nom.text())
            self.settings.setValue(f"web{i}_url", url.text())
        for i, (nom, url) in enumerate(self.codigos_inputs, 1):
            self.settings.setValue(f"cod{i}_nom", nom.text())
            self.settings.setValue(f"cod{i}_url", url.text())
            
        QMessageBox.information(self, "Éxito", "Enlaces actualizados correctamente.")
        self.accept()

# === WIDGET: CALENDARIO CON REMARCO Y ANILLADO ===
# === VENTANA PRINCIPAL ===
class MainWindow(QMainWindow):
    # True en las pruebas automáticas y capturas: no muestra avisos que esperan un clic
    MODO_AUTOMATICO = False

    def __init__(self):
        super().__init__()
        self.setWindowTitle("IUSer - Gestión Jurídica Profesional")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.setMinimumSize(1100, 750)
        self.showMaximized()
        
        
        self.settings = QSettings("IUSer", "Preferencias")
        self.inicializar_enlaces_por_defecto()
        try:
            generador_docx.instalar_plantillas_de_fabrica()
        except Exception:
            logging.getLogger("iuser").exception("No se pudieron copiar las plantillas Word de fábrica")

        self.carpetas_abiertas = {}
        self.agenda_abierta = None
        self.item_previo_con_botones = None

        # Sin barra de menús: todo se navega desde el menú lateral
        self.setMenuBar(None)

        self.central_widget = QWidget()
        self.central_widget.setObjectName("fondo")
        self.setCentralWidget(self.central_widget)
        self.layout_principal = QHBoxLayout(self.central_widget)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.paginas = QStackedWidget()
        self.indice_pagina = {}
        self.construir_barra_lateral()
        self.layout_principal.addWidget(self.paginas, 1)

        # Páginas
        self.panel_inicio = PanelInicio(abrir_expediente=self.abrir_carpeta_por_id, ir_a=self.ir_a,
                                        nuevo_expediente=self.formulario_expediente,
                                        configurar_accesos=self.abrir_config_enlaces)
        self._agregar_pagina("inicio", self.panel_inicio)

        self.setup_panel_derecho()
        self._agregar_pagina("expedientes", self.panel_der)

        self.agenda_abierta = VentanaAgenda(callback_abrir_carpeta=self.abrir_carpeta_por_id, embebida=True)
        self._agregar_pagina("agenda", self.agenda_abierta)

        self.guia = DialogoOrganismos(embebido=True)
        self._agregar_pagina("guia", self.guia)

        for clave, titulo, texto in [
            ("clientes", "Clientes", "Una ficha por cliente vinculada a todas sus causas, con datos de contacto, "
                                     "documentación y su cuenta corriente de honorarios y gastos."),
            ("plazos", "Calculadora de plazos", "Cálculo de vencimientos en días hábiles, con feriados, ferias judiciales "
                                                "y plazo de gracia, que se agregan solos a la agenda."),
            ("honorarios", "Honorarios y liquidaciones", "Cobros, gastos adelantados, recibos y planillas de capital "
                                                         "más intereses listas para el escrito."),
        ]:
            self._agregar_pagina(clave, self._pagina_proximamente(titulo, texto))

        self.actualizar_lista()
        self.ir_a("inicio")
        # El aviso de vencimientos se muestra recién cuando la ventana ya está a la vista
        if not MainWindow.MODO_AUTOMATICO:
            QTimer.singleShot(700, self.verificar_alertas_hoy)

    # ==========================================
    # NAVEGACIÓN
    # ==========================================
    def construir_barra_lateral(self):
        barra = QFrame()
        barra.setObjectName("barraLateral")
        barra.setFixedWidth(200)
        lay = QVBoxLayout(barra)
        lay.setContentsMargins(12, 16, 12, 14)
        lay.setSpacing(2)

        logo = QLabel("IUSer")
        estilos.rol(logo, "logo")
        logo.setContentsMargins(8, 0, 0, 14)
        lay.addWidget(logo)

        self.grupo_nav = QButtonGroup(self)
        self.grupo_nav.setExclusive(True)
        self.botones_nav = {}

        def boton(clave, texto, ayuda, pronto=False, checkable=True, accion=None):
            b = QPushButton(texto + ("   · pronto" if pronto else ""))
            b.setCheckable(checkable)
            b.setToolTip(ayuda)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            if pronto:
                b.setProperty("pronto", "true")
            estilos.variante(b, "nav")
            if checkable:
                self.grupo_nav.addButton(b)
                self.botones_nav[clave] = b
                b.clicked.connect(lambda _=False, c=clave: self.ir_a(c))
            elif accion:
                b.clicked.connect(accion)
            lay.addWidget(b)
            return b

        boton("inicio", "Inicio", "Panorama del día: vencimientos, causas recientes y agenda")
        boton("expedientes", "Expedientes", "Listado completo de causas y carpetas abiertas")
        boton("agenda", "Agenda", "Calendario, tareas y vencimientos")
        boton("plantillas", "Plantillas", "Abrir la carpeta de plantillas Word para editarlas o agregar nuevas",
              checkable=False, accion=lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(rutas.CARPETA_PLANTILLAS_WORD)))
        boton("guia", "Guía judicial", "Domicilios, teléfonos y correos de los organismos judiciales de Neuquén")

        lay.addSpacing(10)
        lay.addWidget(separador())
        lay.addSpacing(10)
        boton("clientes", "Clientes", "Próximamente", pronto=True)
        boton("plazos", "Plazos", "Próximamente: calculadora de plazos procesales", pronto=True)
        boton("honorarios", "Honorarios", "Próximamente", pronto=True)
        lay.addStretch()

        lay.addWidget(separador())
        lay.addSpacing(6)
        self.btn_config = QPushButton("Configuración")
        self.btn_config.setToolTip("Perfil y membrete, accesos rápidos, colores y carpetas")
        estilos.variante(self.btn_config, "nav")
        self.btn_config.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_config.clicked.connect(self.mostrar_menu_configuracion)
        lay.addWidget(self.btn_config)

        perfil = base_datos.obtener_perfil()
        nombre = (perfil.get("nombre") or "").strip()
        self.lbl_usuario = QLabel(nombre or "Completá tu perfil")
        estilos.rol(self.lbl_usuario, "ayuda")
        self.lbl_usuario.setContentsMargins(12, 4, 0, 0)
        self.lbl_usuario.setWordWrap(True)
        lay.addWidget(self.lbl_usuario)

        self.layout_principal.addWidget(barra)

    def _agregar_pagina(self, clave, widget):
        contenedor = widget
        if clave not in ("inicio",):
            # margen uniforme alrededor de cada página
            contenedor = QWidget()
            contenedor.setObjectName("pagina")
            l = QVBoxLayout(contenedor)
            l.setContentsMargins(18, 16, 18, 16)
            l.addWidget(widget)
        self.indice_pagina[clave] = self.paginas.addWidget(contenedor)

    def _pagina_proximamente(self, titulo, texto):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(40, 40, 40, 40)
        lbl_t = QLabel(titulo)
        estilos.rol(lbl_t, "display")
        lbl_x = QLabel(texto + "\n\nEstá en la hoja de ruta de IUSer.")
        lbl_x.setWordWrap(True)
        estilos.rol(lbl_x, "subtitulo")
        l.addWidget(lbl_t)
        l.addWidget(lbl_x)
        l.addStretch()
        return w

    def ir_a(self, clave):
        if clave not in self.indice_pagina:
            return
        if clave == "inicio":
            self.panel_inicio.refrescar()
        elif clave == "agenda":
            self.agenda_abierta.refrescar_tareas()
            self.agenda_abierta.cargar_expedientes_combo()
        self.paginas.setCurrentIndex(self.indice_pagina[clave])
        if clave in self.botones_nav:
            self.botones_nav[clave].setChecked(True)

    def mostrar_menu_configuracion(self):
        menu = QMenu(self)
        menu.addAction("Mi perfil y membrete...", self.abrir_perfil)
        menu.addAction("Accesos rápidos...", self.abrir_config_enlaces)
        menu.addAction("Colores del expediente...", lambda: DialogoColores(self).exec())
        menu.addSeparator()
        for texto, carpeta in [("Carpeta de plantillas Word", rutas.CARPETA_PLANTILLAS_WORD),
                               ("Carpeta de expedientes", rutas.CARPETA_EXPEDIENTES),
                               ("Copias de seguridad", rutas.CARPETA_BACKUPS)]:
            menu.addAction(texto, lambda c=carpeta: QDesktopServices.openUrl(QUrl.fromLocalFile(c)))
        menu.addSeparator()
        menu.addAction("Acerca de IUSer", lambda: QMessageBox.about(
            self, "IUSer", f"IUSer {QApplication.applicationVersion()}\nGestión jurídica local.\n\n"
                           f"Datos: {rutas.DATOS}\nDocumentos: {rutas.DOCUMENTOS}"))
        menu.exec(self.btn_config.mapToGlobal(self.btn_config.rect().topRight()))

    # --- DISCLAIMER AL CERRAR EL PROGRAMA ---
    def closeEvent(self, event):
        if MainWindow.MODO_AUTOMATICO:
            event.accept()
            return
        respuesta = QMessageBox.question(
            self, "Confirmar Salida",
            "¿Está seguro que desea salir de IUSer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No 
        )
        if respuesta == QMessageBox.StandardButton.Yes:
            event.accept() 
        else:
            event.ignore() 

    def inicializar_enlaces_por_defecto(self):
        if not self.settings.contains("web1_nom"):
            self.settings.setValue("web1_nom", "Poder Judicial de Neuquén")
            self.settings.setValue("web1_url", "https://www.jusneuquen.gov.ar/")
            self.settings.setValue("web2_nom", "DEXTRA")
            self.settings.setValue("web2_url", "https://dextra.jusneuquen.gov.ar/")
            self.settings.setValue("web3_nom", "AFIP")
            self.settings.setValue("web3_url", "https://www.afip.gob.ar/")
            self.settings.setValue("web4_nom", "Boletín Oficial")
            self.settings.setValue("web4_url", "https://www.boletinoficial.gob.ar/")
            
            self.settings.setValue("cod1_nom", "CPCyC Neuquén")
            self.settings.setValue("cod1_url", "http://biblioteca.jusneuquen.gov.ar/")
            self.settings.setValue("cod2_nom", "Código Civil y Comercial")
            self.settings.setValue("cod2_url", "http://servicios.infoleg.gob.ar/infolegInternet/anexos/235000-239999/235975/norma.htm")
            self.settings.setValue("cod3_nom", "Código Fiscal")
            self.settings.setValue("cod3_url", "https://dprneuquen.gob.ar/")
            self.settings.setValue("cod4_nom", "Constitución Nacional")
            self.settings.setValue("cod4_url", "http://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/804/norma.htm")

    def abrir_perfil(self):
        dlg = VentanaPerfil(self)
        if dlg.exec():
            nombre = (base_datos.obtener_perfil().get("nombre") or "").strip()
            self.lbl_usuario.setText(nombre or "Completá tu perfil")
            self.panel_inicio.refrescar()

    def abrir_config_enlaces(self):
        dlg = VentanaConfigEnlaces(self)
        if dlg.exec():
            self.panel_inicio.refrescar()

    def verificar_alertas_hoy(self):
        hoy_str = datetime.now().strftime("%d/%m/%Y")
        conn = base_datos.conectar()
        try:
            tareas_hoy = conn.execute("SELECT hora, descripcion FROM tareas WHERE fecha=? AND completada=0", (hoy_str,)).fetchall()
        except:
            tareas_hoy = []
        conn.close()

        if tareas_hoy:
            msg = QMessageBox(self)
            msg.setWindowTitle("Vencimientos de Hoy")
            msg.setWindowIcon(QIcon("assets/logo.png"))
            msg.setIcon(QMessageBox.Icon.Warning)
            texto_html = "<h3>¡Atención! Tienes tareas pendientes para hoy:</h3><ul>"
            for t in tareas_hoy: texto_html += f"<li><b>{t[0]} hs:</b> {t[1]}</li>"
            texto_html += "</ul><br>Revisa 'Mi Agenda' para más detalles."
            msg.setText(texto_html)
            msg.exec()

    def setup_panel_derecho(self):
        self.panel_der = QWidget()
        layout_principal = QVBoxLayout(self.panel_der)
        layout_principal.setContentsMargins(0, 0, 0, 0) 

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.cerrar_pestana)
        
        self.tabs.setDocumentMode(False)

        layout_principal.addWidget(self.tabs)

        self.tab_grilla = QWidget()
        layout_grilla = QVBoxLayout(self.tab_grilla)
        layout_grilla.setContentsMargins(14, 14, 14, 14)
        layout_grilla.setSpacing(10)

        barra_sup = QHBoxLayout()
        self.btn_nuevo = QPushButton("+  Nuevo expediente")
        self.btn_nuevo.setToolTip("Cargar la ficha de un expediente nuevo")
        estilos.variante(self.btn_nuevo, "primario")
        self.btn_nuevo.clicked.connect(self.formulario_expediente)

        # --- BOTÓN PARA BORRADO MULTIPLE (LOTE) ---
        self.btn_borrar_lote = QPushButton("Borrar marcados")
        estilos.variante(self.btn_borrar_lote, "peligro")
        self.btn_borrar_lote.clicked.connect(self.borrar_expedientes_seleccionados)
        self.btn_borrar_lote.setToolTip("Eliminar todos los expedientes con la casilla marcada")
        
        self.buscador = QLineEdit()
        self.buscador.setPlaceholderText("Buscar por carátula, número, actor o demandado...")
        self.buscador.setToolTip("Filtra la lista mientras escribís")
        self.buscador.setClearButtonEnabled(True)
        estilos.rol(self.buscador, "buscador")
        self.buscador.textChanged.connect(self.actualizar_lista)

        self.cmb_estado = QComboBox()
        self.cmb_estado.addItems(["Todos los estados", "Activos (sin archivados)"] + estilos.ESTADOS)
        self.cmb_estado.setToolTip("Filtrar el listado por estado del expediente")
        self.cmb_estado.currentIndexChanged.connect(self.actualizar_lista)

        barra_sup.addWidget(self.buscador, 1)
        barra_sup.addWidget(self.cmb_estado)
        barra_sup.addWidget(self.btn_borrar_lote)
        barra_sup.addWidget(self.btn_nuevo)
        layout_grilla.addLayout(barra_sup)

        self.tree = QTreeWidget()
        # --- 5 COLUMNAS: AHORA INCLUYE CHECKBOX ---
        self.tree.setColumnCount(6)
        self.tree.setHeaderLabels(["", "N° de expediente", "Carátula", "Estado", "", "ID"])
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tree.setColumnWidth(0, 40)
        self.tree.setColumnWidth(1, 140)
        self.tree.setColumnWidth(2, 450)
        self.tree.setColumnWidth(3, 130)
        self.tree.setColumnWidth(4, 80)
        self.tree.hideColumn(5)
        
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(self.abrir_carpeta)
        
        self.tree.itemSelectionChanged.connect(self.manejar_seleccion_cambiada)
        layout_grilla.addWidget(self.tree)

        self.panel_inf = QFrame()
        self.panel_inf.setObjectName("tarjeta")
        self.panel_inf.setFixedHeight(84)
        layout_inf = QVBoxLayout(self.panel_inf)
        layout_inf.setContentsMargins(12, 8, 12, 8)
        self.lbl_previa = QLabel("Seleccione un expediente para ver detalles...")
        estilos.rol(self.lbl_previa, "subtitulo")
        layout_inf.addWidget(self.lbl_previa)
        layout_grilla.addWidget(self.panel_inf)

        self.tabs.addTab(self.tab_grilla, "Listado de causas")
        self.tabs.tabBar().setTabButton(0, QTabBar.ButtonPosition.RightSide, None)

    def actualizar_lista(self):
        # Bloqueamos eventos visuales un instante para no colapsar la UI
        self.tree.blockSignals(True)
        self.tree.clear()
        self.item_previo_con_botones = None
        self.tree.blockSignals(False)
        
        filtro = self.buscador.text().strip()
        idx_estado = self.cmb_estado.currentIndex()
        estado = None if idx_estado <= 0 else ("Activos" if idx_estado == 1 else self.cmb_estado.currentText())
        con_vencimiento = base_datos.expedientes_con_vencimiento(3)
        # Consulta parametrizada: un apóstrofo en el buscador ya no rompe nada
        for fila in base_datos.buscar_expedientes(filtro, estado):
            id_exp, nro, caratula, estado_exp = fila[0], fila[1], fila[2], fila[3]
            visible = "Vence plazo" if id_exp in con_vencimiento else estado_exp
            item = QTreeWidgetItem(["", str(nro or ""), str(caratula or ""), visible, "", str(id_exp)])
            item.setCheckState(0, Qt.CheckState.Unchecked) # Habilita la casilla
            fondo, texto, _borde = estilos.color_estado(visible)
            item.setForeground(3, QColor(texto))
            if visible != "En trámite":
                item.setBackground(3, QColor(fondo))
            if visible == "Archivado":
                for col in (1, 2):
                    item.setForeground(col, QColor(estilos.TEXTO_DESHABILITADO))
            item.setToolTip(3, "Hay un vencimiento en los próximos 3 días" if visible == "Vence plazo" else f"Estado: {visible}")
            self.tree.addTopLevelItem(item)

    def manejar_seleccion_cambiada(self):
        item = self.tree.currentItem()
        
        if self.item_previo_con_botones and self.item_previo_con_botones != item:
            self.tree.removeItemWidget(self.item_previo_con_botones, 4)
            self.item_previo_con_botones = None
            
        if not item:
            self.lbl_previa.setText("Seleccione un expediente para ver detalles...")
            return

        id_exp = item.text(5)
        conn = base_datos.conectar()
        res = conn.execute("SELECT caratula, juzgado, COALESCE(estado,'En trámite'), proximo_paso FROM expedientes WHERE id=?", (id_exp,)).fetchone()
        conn.close()
        if res: 
            juzgado_db = res[1] or ""
            if " | " in juzgado_db:
                juz_mostrar = juzgado_db.replace(" | ", " - ")
            else:
                juz_mostrar = juzgado_db
            partes = [x.strip() for x in juzgado_db.split("|")]
            org = juzgados.buscar(partes[-1], partes[0] if len(partes) > 1 else None)
            contacto = ""
            if org:
                datos = " · ".join(x for x in (org.get("domicilio"), org.get("telefono"), org.get("email")) if x)
                contacto = f"<br><span style='color:{estilos.TEXTO_SUAVE}'>{html.escape(datos)}</span>"
            proximo = f" · <b>Próximo paso:</b> {html.escape(res[3])}" if res[3] else ""
            self.lbl_previa.setText(f"<b>{html.escape(res[0] or '')}</b> &nbsp;<span style='color:{estilos.TEXTO_SUAVE}'>({html.escape(res[2])})</span>"
                                    f"{proximo}<br>{html.escape(juz_mostrar or '')}{contacto}")

        container = QWidget()
        layout_btn = QHBoxLayout(container)
        layout_btn.setContentsMargins(2, 2, 2, 2)
        layout_btn.setSpacing(4)
        layout_btn.setAlignment(Qt.AlignmentFlag.AlignRight)

        btn_editar = QPushButton("✎")
        btn_editar.setToolTip("Editar Ficha del Expediente")
        btn_editar.setFixedSize(28, 24)
        estilos.variante(btn_editar, "icono")
        btn_editar.clicked.connect(lambda: self.editar_expediente_seleccionado(item))

        btn_borrar = QPushButton("✕")
        btn_borrar.setToolTip("Eliminar Expediente del Sistema")
        btn_borrar.setFixedSize(28, 24)
        estilos.variante(btn_borrar, "icono", tono="peligro")
        btn_borrar.clicked.connect(lambda: self.eliminar_expediente_seleccionado(item))

        layout_btn.addWidget(btn_editar)
        layout_btn.addWidget(btn_borrar)
        
        self.tree.setItemWidget(item, 4, container)
        self.item_previo_con_botones = item

    # --- LÓGICA ANTI-CRASH PARA BORRADO INDIVIDUAL ---
    def eliminar_expediente_seleccionado(self, item):
        id_exp = item.text(5)
        caratula = item.text(2)
        
        confirmacion = QMessageBox.question(
            self, "Confirmar Eliminación",
            f"¿Está seguro de que desea eliminar por completo el expediente?\n\n👉 '{caratula}'\n\nEsta acción borrará también todos sus movimientos históricos asociados.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if confirmacion == QMessageBox.StandardButton.Yes:
            # 1. Borramos de base de datos
            base_datos.eliminar_expediente(id_exp)
            
            # 2. Cerramos la pestaña si está abierta
            if str(id_exp) in self.carpetas_abiertas:
                widget = self.carpetas_abiertas[str(id_exp)]
                idx = self.tabs.indexOf(widget)
                if idx != -1: self.tabs.removeTab(idx)
                del self.carpetas_abiertas[str(id_exp)]
                
            # 3. ANTI-CRASH: Limpiamos la variable para que no intente borrar el botón de algo que no existe
            self.item_previo_con_botones = None
            self.lbl_previa.setText("Seleccione un expediente para ver detalles...")
            
            # Mostramos el aviso de éxito
            QMessageBox.information(self, "Eliminado", "El expediente fue removido con éxito.")
            
            # Repintamos la grilla medio segundo después (esto evita el segfault)
            QTimer.singleShot(50, self.actualizar_lista)

    # --- LÓGICA PARA BORRADO LOTE ---
    def borrar_expedientes_seleccionados(self):
        items_a_borrar = []
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.checkState(0) == Qt.CheckState.Checked:
                items_a_borrar.append(item)

        if not items_a_borrar:
            QMessageBox.warning(self, "Sin Selección", "No ha marcado ninguna casilla para borrar.")
            return

        confirmacion = QMessageBox.question(
            self, "Confirmar Borrado Múltiple",
            f"⚠️ ATENCIÓN: Va a eliminar {len(items_a_borrar)} expedientes de forma permanente.\n\n¿Está completamente seguro?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if confirmacion == QMessageBox.StandardButton.Yes:
            for item in items_a_borrar:
                id_exp = item.text(5)
                base_datos.eliminar_expediente(id_exp)
                
                if str(id_exp) in self.carpetas_abiertas:
                    widget = self.carpetas_abiertas[str(id_exp)]
                    idx = self.tabs.indexOf(widget)
                    if idx != -1: self.tabs.removeTab(idx)
                    del self.carpetas_abiertas[str(id_exp)]
            
            self.item_previo_con_botones = None
            QMessageBox.information(self, "Borrado Exitoso", f"Se eliminaron {len(items_a_borrar)} expedientes correctamente.")
            QTimer.singleShot(50, self.actualizar_lista)

    def abrir_carpeta(self, item, column):
        self.abrir_carpeta_por_id(item.text(5))

    def abrir_carpeta_por_id(self, id_exp):
        id_exp = str(id_exp)
        self.ir_a("expedientes")
        if id_exp in self.carpetas_abiertas:
            widget_carpeta = self.carpetas_abiertas[id_exp]
            idx = self.tabs.indexOf(widget_carpeta)
            if idx != -1: self.tabs.setCurrentIndex(idx)
            return
            
        conn = base_datos.conectar()
        info = conn.execute("SELECT caratula, nro_exp FROM expedientes WHERE id=?", (id_exp,)).fetchone()
        conn.close()
        
        if info:
            def al_cerrar_carpeta(id_e):
                if id_e in self.carpetas_abiertas:
                    widget = self.carpetas_abiertas[id_e]
                    idx = self.tabs.indexOf(widget)
                    if idx != -1: self.tabs.removeTab(idx)
                    del self.carpetas_abiertas[id_e]

            carpeta = VentanaCarpeta(id_exp, info, callback_cerrar=al_cerrar_carpeta)
            self.carpetas_abiertas[id_exp] = carpeta
            titulo_pestana = f"{info[0][:22]}…" if len(info[0]) > 22 else f"{info[0]}"
            idx = self.tabs.addTab(carpeta, titulo_pestana)
            self.tabs.setTabToolTip(idx, f"Expediente N°: {info[1]}\nCarátula: {info[0]}")
            self.tabs.setCurrentIndex(idx)

    def cerrar_pestana(self, index):
        if index == 0: return
        widget = self.tabs.widget(index)
        id_a_eliminar = None
        for id_exp, vent in self.carpetas_abiertas.items():
            if vent == widget:
                id_a_eliminar = id_exp
                break
        if id_a_eliminar: del self.carpetas_abiertas[id_a_eliminar]
        self.tabs.removeTab(index)
        widget.deleteLater()

    def abrir_agenda(self):
        self.ir_a("agenda")

    def editar_expediente_seleccionado(self, item):
        id_exp = item.text(5)
        self.formulario_expediente(id_editar=id_exp)

    def formulario_expediente(self, id_editar=None):
        dlg = QDialog(self)
        dlg.setWindowTitle("Ficha de Expediente" if not id_editar else "Editar Ficha de Expediente")
        dlg.setWindowIcon(QIcon("assets/logo.png"))
        dlg.resize(650, 500)
        layout = QVBoxLayout(dlg)

        tabs = QTabWidget()
        layout.addWidget(tabs)

        campos = {}

        tab_gen = QWidget(); form_gen = QFormLayout(tab_gen)
        campos['caratula'] = QLineEdit(); campos['nro_exp'] = QLineEdit()
        
        campos['ciudad'] = QComboBox()
        campos['aplicacion'] = QComboBox()
        campos['organismo'] = QComboBox()
        campos['juzgado_manual'] = QLineEdit()
        campos['juzgado_manual'].setPlaceholderText("Escriba el juzgado manualmente aquí...")
        campos['juzgado_manual'].setVisible(False)

        campos['ciudad'].addItems(ESTRUCTURA_JUDICIAL.keys())

        def actualizar_aplicacion():
            ciudad_sel = campos['ciudad'].currentText()
            campos['aplicacion'].clear()
            campos['organismo'].clear()

            if "OTRO" in ciudad_sel:
                campos['aplicacion'].setVisible(False)
                campos['organismo'].setVisible(False)
                campos['juzgado_manual'].setVisible(True)
            else:
                campos['aplicacion'].setVisible(True)
                campos['organismo'].setVisible(True)
                campos['juzgado_manual'].setVisible(False)
                aplicaciones = ESTRUCTURA_JUDICIAL.get(ciudad_sel, {})
                campos['aplicacion'].addItems(aplicaciones.keys())

        def actualizar_organismo():
            ciudad_sel = campos['ciudad'].currentText()
            app_sel = campos['aplicacion'].currentText()
            campos['organismo'].clear()
            
            if ciudad_sel in ESTRUCTURA_JUDICIAL and app_sel in ESTRUCTURA_JUDICIAL[ciudad_sel]:
                organismos = ESTRUCTURA_JUDICIAL[ciudad_sel][app_sel]
                campos['organismo'].addItems(organismos)

        campos['ciudad'].currentTextChanged.connect(actualizar_aplicacion)
        campos['aplicacion'].currentTextChanged.connect(actualizar_organismo)
        actualizar_aplicacion()

        campos['responsable'] = QLineEdit(); campos['fecha_inicio'] = QLineEdit(); campos['monto_reclamo'] = QLineEdit()
        campos['estado'] = QComboBox(); campos['estado'].addItems(estilos.ESTADOS)
        campos['estado'].setToolTip("Etapa en la que está la causa. 'Vence plazo' no se elige: aparece solo cuando hay un vencimiento cercano en la agenda.")
        campos['proximo_paso'] = QLineEdit()
        campos['proximo_paso'].setPlaceholderText("Ej.: Pedir apertura a prueba / Reiterar oficio al Banco")
        campos['proximo_paso'].setToolTip("Lo próximo que hay que hacer en esta causa. Se muestra en el inicio y en el listado.")
        
        form_gen.addRow("Carátula:", campos['caratula'])
        form_gen.addRow("Nro Expediente:", campos['nro_exp'])
        form_gen.addRow("Ciudad / Circunscripción:", campos['ciudad']) 
        form_gen.addRow("Aplicación / Fuero:", campos['aplicacion'])                   
        form_gen.addRow("Organismo Exacto:", campos['organismo'])
        form_gen.addRow("", campos['juzgado_manual']) 
        form_gen.addRow("Estado:", campos['estado'])
        form_gen.addRow("Próximo paso:", campos['proximo_paso'])
        form_gen.addRow("Responsable/Abogado:", campos['responsable'])
        form_gen.addRow("Fecha de Inicio:", campos['fecha_inicio'])
        form_gen.addRow("Monto de Reclamo ($):", campos['monto_reclamo'])
        tabs.addTab(tab_gen, "General")

        tab_act = QWidget(); form_act = QFormLayout(tab_act)
        campos['act_nom'] = QLineEdit(); campos['act_cuit'] = QLineEdit(); campos['act_dom'] = QLineEdit(); campos['act_loc'] = QLineEdit(); campos['act_tel'] = QLineEdit(); campos['act_mail'] = QLineEdit()
        form_act.addRow("Nombre Completo:", campos['act_nom']); form_act.addRow("DNI / CUIT:", campos['act_cuit']); form_act.addRow("Domicilio:", campos['act_dom']); form_act.addRow("Ciudad/Localidad:", campos['act_loc']); form_act.addRow("Teléfono:", campos['act_tel']); form_act.addRow("E-mail:", campos['act_mail'])
        tabs.addTab(tab_act, "Parte Actora")

        tab_dem = QWidget(); form_dem = QFormLayout(tab_dem)
        campos['dem_nom'] = QLineEdit(); campos['dem_cuit'] = QLineEdit(); campos['dem_dom'] = QLineEdit(); campos['dem_loc'] = QLineEdit(); campos['dem_tel'] = QLineEdit(); campos['dem_mail'] = QLineEdit()
        form_dem.addRow("Nombre Completo:", campos['dem_nom']); form_dem.addRow("DNI / CUIT:", campos['dem_cuit']); form_dem.addRow("Domicilio:", campos['dem_dom']); form_dem.addRow("Ciudad/Localidad:", campos['dem_loc']); form_dem.addRow("Teléfono:", campos['dem_tel']); form_dem.addRow("E-mail:", campos['dem_mail'])
        tabs.addTab(tab_dem, "Parte Demandada")

        btn_guardar = QPushButton("Guardar ficha")
        estilos.variante(btn_guardar, "primario")
        layout.addWidget(btn_guardar)

        if id_editar:
            conn = base_datos.conectar()
            exp = conn.execute("SELECT caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail, monto_reclamo, fecha_inicio, estado, proximo_paso FROM expedientes WHERE id=?", (id_editar,)).fetchone()
            conn.close()
            if exp:
                exp = tuple("" if x is None else str(x) for x in exp)  # setText(None) rompe en PyQt6
                campos['estado'].setCurrentText(exp[18] or "En trámite")
                campos['proximo_paso'].setText(exp[19])
                campos['caratula'].setText(exp[0]); campos['nro_exp'].setText(exp[1])
                
                juzgado_db = exp[2] or ""
                if " | " in juzgado_db:
                    partes = juzgado_db.split(" | ")
                    existe = (len(partes) == 3 and partes[0] in ESTRUCTURA_JUDICIAL
                              and partes[2] in ESTRUCTURA_JUDICIAL[partes[0]].get(partes[1], []))
                    if existe:
                        campos['ciudad'].setCurrentText(partes[0])
                        campos['aplicacion'].setCurrentText(partes[1])
                        campos['organismo'].setCurrentText(partes[2])
                    else:
                        # organismo de una versión anterior de la lista: se conserva como texto
                        campos['ciudad'].setCurrentText(juzgados.OTRO)
                        campos['juzgado_manual'].setText(juzgado_db)
                        campos['juzgado_manual'].setVisible(True)
                else:
                    campos['ciudad'].setCurrentText("OTRO (Completar manualmente)")
                    campos['juzgado_manual'].setText(juzgado_db)
                    campos['juzgado_manual'].setVisible(True)

                campos['responsable'].setText(exp[3]); campos['act_nom'].setText(exp[4]); campos['act_cuit'].setText(exp[5]); campos['act_dom'].setText(exp[6])
                campos['act_loc'].setText(exp[7]); campos['act_tel'].setText(exp[8]); campos['act_mail'].setText(exp[9])
                campos['dem_nom'].setText(exp[10]); campos['dem_cuit'].setText(exp[11]); campos['dem_dom'].setText(exp[12])
                campos['dem_loc'].setText(exp[13]); campos['dem_tel'].setText(exp[14]); campos['dem_mail'].setText(exp[15])
                campos['monto_reclamo'].setText(exp[16]); campos['fecha_inicio'].setText(exp[17])

        def guardar():
            if not campos['caratula'].text(): return
            
            if "OTRO" in campos['ciudad'].currentText():
                juzgado_fuero = campos['juzgado_manual'].text()
                if not juzgado_fuero.strip(): juzgado_fuero = "Juzgado sin especificar"
            else:
                juzgado_fuero = f"{campos['ciudad'].currentText()} | {campos['aplicacion'].currentText()} | {campos['organismo'].currentText()}"
            
            conn = base_datos.conectar(); cursor = conn.cursor()
            valores = (campos['caratula'].text(), campos['nro_exp'].text(), juzgado_fuero, campos['responsable'].text(), campos['act_nom'].text(), campos['act_cuit'].text(), campos['act_dom'].text(), campos['act_loc'].text(), campos['act_tel'].text(), campos['act_mail'].text(), campos['dem_nom'].text(), campos['dem_cuit'].text(), campos['dem_dom'].text(), campos['dem_loc'].text(), campos['dem_tel'].text(), campos['dem_mail'].text(), campos['monto_reclamo'].text(), campos['fecha_inicio'].text(), campos['estado'].currentText(), campos['proximo_paso'].text().strip())
            
            if id_editar:
                cursor.execute('''UPDATE expedientes SET caratula=?, nro_exp=?, juzgado=?, responsable=?, act_nom=?, act_cuit=?, act_dom=?, act_loc=?, act_tel=?, act_mail=?, dem_nom=?, dem_cuit=?, dem_dom=?, dem_loc=?, dem_tel=?, dem_mail=?, monto_reclamo=?, fecha_inicio=?, estado=?, proximo_paso=? WHERE id=?''', valores + (id_editar,))
            else:
                cursor.execute('''INSERT INTO expedientes (caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail, monto_reclamo, fecha_inicio, estado, proximo_paso) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', valores)
            
            conn.commit(); conn.close()
            self.actualizar_lista()
            self.panel_inicio.refrescar()
            dlg.accept()

        btn_guardar.clicked.connect(guardar)
        for widget in campos.values():
            if isinstance(widget, QLineEdit): widget.returnPressed.connect(guardar)
        dlg.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    if os.path.exists('assets/logo.png'):
        app.setWindowIcon(QIcon('assets/logo.png'))
    
    ventana = MainWindow()
    ventana.show()
    sys.exit(app.exec())
