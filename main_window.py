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
from PyQt6.QtCore import Qt, QUrl, QSettings, QTimer, QSize, QPoint
from PyQt6.QtGui import QShortcut, QKeySequence, QTextCharFormat, QFont, QColor, QAction, QDesktopServices, QPixmap, QPainter, QPen, QIcon

# Importaciones de tu arquitectura
import base_datos
import estilos
import formato
import rutas
import juzgados
import generador_docx
from folder_view import VentanaCarpeta
from agenda_view import VentanaAgenda
from dialogo_organismos import DialogoOrganismos
from dialogo_movimiento import DialogoColores
from inicio_view import PanelInicio
from dialogo_listados import DialogoFiltros, DialogoHistorial, DialogoEtiquetas, exportar as exportar_listado
import listados
import usuarios
from dialogo_ficha import DialogoFicha
from dialogo_usuarios import DialogoPerfil, DialogoEstudio, DialogoElegirUsuario
import partes as partes_mod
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

        # Sin barra de menús: todo se navega desde la barra superior
        self.setMenuBar(None)

        self.central_widget = QWidget()
        self.central_widget.setObjectName("fondo")
        self.setCentralWidget(self.central_widget)
        self.layout_principal = QVBoxLayout(self.central_widget)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.paginas = QStackedWidget()
        self.indice_pagina = {}
        self.construir_barra_superior()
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
        self.pintar_listados_laterales()
        self.ir_a("inicio")
        # El aviso de vencimientos se muestra recién cuando la ventana ya está a la vista
        if not MainWindow.MODO_AUTOMATICO:
            QTimer.singleShot(700, self.verificar_alertas_hoy)

    # ==========================================
    # NAVEGACIÓN
    # ==========================================
    def construir_barra_superior(self):
        barra = QFrame()
        barra.setObjectName("barraSuperior")
        lay = QHBoxLayout(barra)
        lay.setContentsMargins(28, 10, 22, 0)
        lay.setSpacing(4)

        logo = QLabel("IUSer")
        estilos.rol(logo, "logo")
        logo.setToolTip(usuarios.estudio().get("nombre") or "IUSer")
        lay.addWidget(logo, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addSpacing(34)

        self.grupo_nav = QButtonGroup(self)
        self.grupo_nav.setExclusive(True)
        self.botones_nav = {}

        def pestaña(clave, texto, ayuda, accion=None):
            b = QPushButton(texto)
            b.setToolTip(ayuda)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            estilos.variante(b, "topnav")
            if accion is None:
                b.setCheckable(True)
                self.grupo_nav.addButton(b)
                self.botones_nav[clave] = b
                b.clicked.connect(lambda _=False, c=clave: self.ir_a(c))
            else:
                b.clicked.connect(accion)
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignBottom)
            return b

        pestaña("inicio", "Inicio", "Panorama del día: vencimientos, causas recientes y agenda")
        pestaña("expedientes", "Expedientes", "Listado completo de causas y carpetas abiertas")
        pestaña("agenda", "Agenda", "Calendario, tareas y vencimientos")
        pestaña("plantillas", "Plantillas", "Abrir la carpeta de plantillas Word para editarlas o agregar nuevas",
                accion=lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(rutas.CARPETA_PLANTILLAS_WORD)))
        pestaña("guia", "Guía judicial", "Domicilios, teléfonos y correos de los organismos judiciales de Neuquén")
        self.btn_listados = pestaña("listados", "Listados  ▾", "Tus listados guardados, con la cantidad de expedientes "
                                    "de cada uno. Se arman desde Expedientes → Filtros.",
                                    accion=self.mostrar_menu_listados)
        lay.addStretch()

        self.lbl_red = QLabel("Red del estudio")
        self.lbl_red.setToolTip("La base de datos está en la carpeta compartida del estudio")
        estilos.rol(self.lbl_red, "ayuda")
        self.lbl_red.setVisible(rutas.USANDO_COMPARTIDA)
        lay.addWidget(self.lbl_red, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addSpacing(10)

        btn_buscar = QPushButton()
        btn_buscar.setIcon(QIcon(os.path.join(rutas.ASSETS, "iconos", "lupa.svg")))
        btn_buscar.setIconSize(QSize(20, 20))
        btn_buscar.setToolTip("Buscar un expediente (Ctrl+F)")
        btn_buscar.setCursor(Qt.CursorShape.PointingHandCursor)
        estilos.variante(btn_buscar, "lupa")
        btn_buscar.clicked.connect(self.ir_a_buscar)
        lay.addWidget(btn_buscar, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addSpacing(6)

        btn_nuevo = QPushButton("+  Nuevo expediente")
        btn_nuevo.setToolTip("Cargar la ficha de un expediente nuevo")
        btn_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
        estilos.variante(btn_nuevo, "primario")
        btn_nuevo.clicked.connect(lambda: self.formulario_expediente())
        lay.addWidget(btn_nuevo, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addSpacing(10)

        self.btn_config = QPushButton()
        self.btn_config.setFixedSize(36, 36)
        self.btn_config.setCursor(Qt.CursorShape.PointingHandCursor)
        estilos.variante(self.btn_config, "avatar")
        self.btn_config.clicked.connect(self.mostrar_menu_configuracion)
        lay.addWidget(self.btn_config, 0, Qt.AlignmentFlag.AlignVCenter)
        self._pintar_avatar()

        barra.setFixedHeight(64)
        self.layout_principal.addWidget(barra)

    def _pintar_avatar(self):
        nombre = (base_datos.obtener_perfil().get("nombre") or "").strip()
        est = usuarios.estudio().get("nombre") or ""
        self.btn_config.setText(usuarios.iniciales(nombre) if nombre else "?")
        self.btn_config.setToolTip(((nombre or "Completá tu perfil") + (f"\n{est}" if est else ""))
                                   + "\nPerfil, estudio y configuración")

    def _cambiar_mayusculas(self, activo):
        rutas.guardar_config(caratulas_mayusculas=bool(activo))
        formato.olvidar_preferencia()
        self.actualizar_lista()
        self.panel_inicio.refrescar()
        for carpeta in self.carpetas_abiertas.values():
            try:
                carpeta._pintar_encabezado()
            except Exception:
                pass

    def ir_a_buscar(self):
        self.ir_a("expedientes")
        self.buscador.setFocus()
        self.buscador.selectAll()

    def mostrar_menu_listados(self):
        menu = QMenu(self)
        for l in getattr(self, "_listados", []):
            try:
                n = len(listados.filtrar(l["criterios"]))
            except Exception:
                n = "?"
            accion = menu.addAction(f"{l['nombre']}   ({n})")
            accion.setToolTip(listados.describir(l["criterios"]) or l["nombre"])
            accion.triggered.connect(lambda _=False, i=l["id"]: self.aplicar_listado(i))
        menu.addSeparator()
        menu.addAction("Armar un listado con filtros...", self.abrir_filtros)
        menu.addAction("Historial de consultados...", self.abrir_historial)
        menu.setToolTipsVisible(True)
        menu.exec(self.btn_listados.mapToGlobal(self.btn_listados.rect().bottomLeft()))

    def pintar_listados_laterales(self):
        """Los listados ahora se muestran en el menú desplegable de la barra superior."""
        return

    def _agregar_pagina(self, clave, widget):
        contenedor = widget
        if clave not in ("inicio",):
            # margen uniforme alrededor de cada página
            contenedor = QWidget()
            contenedor.setObjectName("pagina")
            l = QVBoxLayout(contenedor)
            l.setContentsMargins(28, 20, 28, 20)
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
            self.cargar_listados(elegir_id=self.cmb_listado.currentData())
        elif clave == "agenda":
            self.agenda_abierta.refrescar_tareas()
            self.agenda_abierta.cargar_expedientes_combo()
        self.paginas.setCurrentIndex(self.indice_pagina[clave])
        if clave in self.botones_nav:
            self.botones_nav[clave].setChecked(True)

    def mostrar_menu_configuracion(self):
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        menu.addAction("Mi perfil, membrete y bienvenida...", self.abrir_perfil)
        menu.addAction("Estudio, integrantes y carpeta compartida...", self.abrir_estudio)
        menu.addAction("Cambiar de usuario...", self.cambiar_usuario)
        menu.addAction("Historial de expedientes consultados...", self.abrir_historial)
        menu.addSeparator()
        menu.addAction("Accesos rápidos...", self.abrir_config_enlaces)
        menu.addAction("Colores del expediente...", lambda: DialogoColores(self).exec())
        acc = menu.addAction("Mostrar carátulas en mayúsculas")
        acc.setCheckable(True)
        acc.setChecked(formato.caratulas_en_mayusculas())
        acc.setToolTip("Solo cambia cómo se ven en pantalla; en los escritos salen tal como las cargaste.")
        acc.toggled.connect(self._cambiar_mayusculas)
        menu.addSeparator()
        for texto, carpeta in [("Carpeta de plantillas Word", rutas.CARPETA_PLANTILLAS_WORD),
                               ("Carpeta de expedientes", rutas.CARPETA_EXPEDIENTES),
                               ("Copias de seguridad", rutas.CARPETA_BACKUPS)]:
            menu.addAction(texto, lambda c=carpeta: QDesktopServices.openUrl(QUrl.fromLocalFile(c)))
        menu.addSeparator()
        menu.addAction("Acerca de IUSer", lambda: QMessageBox.about(
            self, "IUSer", f"IUSer {QApplication.applicationVersion()}\nGestión jurídica local.\n\n"
                           f"Datos: {rutas.DATOS}\nDocumentos: {rutas.DOCUMENTOS}"))
        menu.exec(self.btn_config.mapToGlobal(self.btn_config.rect().bottomRight()) - QPoint(menu.sizeHint().width(), 0))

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

    def _refrescar_usuario(self):
        nombre = (base_datos.obtener_perfil().get("nombre") or "").strip()
        self._pintar_avatar()
        self.panel_inicio.refrescar()

    def abrir_perfil(self):
        u = usuarios.actual()
        if DialogoPerfil(u["id"] if u else None, self).exec():
            self._refrescar_usuario()

    def abrir_estudio(self):
        if DialogoEstudio(self).exec():
            self._refrescar_usuario()

    def cambiar_usuario(self):
        if DialogoElegirUsuario(self).exec():
            self._refrescar_usuario()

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

    # Columnas del listado de causas
    COL_CHK, COL_NRO, COL_CAR, COL_EST, COL_ETQ, COL_ULT, COL_ACC, COL_ID = range(8)

    def setup_panel_derecho(self):
        self.panel_der = QWidget()
        layout_principal = QVBoxLayout(self.panel_der)
        layout_principal.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.cerrar_pestana)
        self.tabs.setDocumentMode(False)
        layout_principal.addWidget(self.tabs)

        self.criterios = {}           # filtros activos del listado
        self.listado_activo = None    # listado guardado elegido (dict) o None

        self.tab_grilla = QWidget()
        layout_grilla = QVBoxLayout(self.tab_grilla)
        layout_grilla.setContentsMargins(14, 14, 14, 14)
        layout_grilla.setSpacing(8)

        barra_sup = QHBoxLayout()
        barra_sup.setSpacing(8)
        self.buscador = QLineEdit()
        self.buscador.setPlaceholderText("Buscar por carátula, número, partes o letrados...")
        self.buscador.setToolTip("Filtra la lista mientras escribís")
        self.buscador.setClearButtonEnabled(True)
        self.buscador.setMinimumWidth(260)
        estilos.rol(self.buscador, "buscador")
        self.buscador.textChanged.connect(self.actualizar_lista)

        self.cmb_listado = QComboBox()
        self.cmb_listado.setMinimumWidth(230)
        self.cmb_listado.setToolTip("Listados guardados: combinaciones de filtros que se actualizan solas")
        self.cmb_listado.currentIndexChanged.connect(self._elegir_listado)

        btn_filtros = QPushButton("Filtros...")
        btn_filtros.setToolTip("Armar un listado: por localidad, juzgado, estado, etiquetas, inactividad...")
        btn_filtros.clicked.connect(self.abrir_filtros)

#        self.btn_nuevo = QPushButton("+  Nuevo expediente")
#        self.btn_nuevo.setToolTip("Cargar la ficha de un expediente nuevo")
#        estilos.variante(self.btn_nuevo, "primario")
#        self.btn_nuevo.clicked.connect(self.formulario_expediente)

        barra_sup.addWidget(self.buscador, 1)
        barra_sup.addWidget(self.cmb_listado)
        barra_sup.addWidget(btn_filtros)
        # "Nuevo expediente" ya está en la barra superior
        layout_grilla.addLayout(barra_sup)

        # Línea con los filtros activos y acciones sobre el listado
        barra_filtros = QHBoxLayout()
        self.lbl_filtros = QLabel("")
        estilos.rol(self.lbl_filtros, "ayuda")
        self.lbl_filtros.setWordWrap(True)
        self.btn_quitar_filtros = QPushButton("Quitar filtros")
        estilos.variante(self.btn_quitar_filtros, "enlace")
        self.btn_quitar_filtros.clicked.connect(self.quitar_filtros)
        btn_exportar = QPushButton("Exportar")
        btn_exportar.setToolTip("Guardar el listado que se ve en PDF o Excel")
        btn_exportar.clicked.connect(self.exportar_listado)
        btn_historial = QPushButton("Historial")
        btn_historial.setToolTip("Expedientes que consultaste (Ctrl+H)")
        btn_historial.clicked.connect(self.abrir_historial)
        self.btn_borrar_lote = QPushButton("Borrar marcados")
        estilos.variante(self.btn_borrar_lote, "peligro")
        self.btn_borrar_lote.clicked.connect(self.borrar_expedientes_seleccionados)
        self.btn_borrar_lote.setToolTip("Eliminar todos los expedientes con la casilla marcada")
        barra_filtros.addWidget(self.lbl_filtros, 1)
        barra_filtros.addWidget(self.btn_quitar_filtros)
        barra_filtros.addWidget(btn_exportar)
        barra_filtros.addWidget(btn_historial)
        barra_filtros.addWidget(self.btn_borrar_lote)
        layout_grilla.addLayout(barra_filtros)
        QShortcut(QKeySequence("Ctrl+H"), self).activated.connect(self.abrir_historial)
        QShortcut(QKeySequence("Ctrl+F"), self).activated.connect(lambda: (self.ir_a("expedientes"), self.tabs.setCurrentIndex(0), self.buscador.setFocus()))

        self.tree = QTreeWidget()
        self.tree.setColumnCount(8)
        self.tree.setHeaderLabels(["", "N° de expediente", "Carátula", "Estado", "Etiquetas", "Últ. mov.", "", "ID"])
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.setSortingEnabled(True)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(self.COL_CAR, QHeaderView.ResizeMode.Stretch)
        for col, ancho in [(self.COL_CHK, 36), (self.COL_NRO, 135), (self.COL_EST, 120), (self.COL_ETQ, 150),
                           (self.COL_ULT, 90), (self.COL_ACC, 72)]:
            self.tree.setColumnWidth(col, ancho)
        self.tree.hideColumn(self.COL_ID)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(self.abrir_carpeta)
        self.tree.itemSelectionChanged.connect(self.manejar_seleccion_cambiada)
        layout_grilla.addWidget(self.tree)

        self.panel_inf = QFrame()
        self.panel_inf.setObjectName("tarjeta")
        self.panel_inf.setFixedHeight(84)
        layout_inf = QVBoxLayout(self.panel_inf)
        layout_inf.setContentsMargins(12, 8, 12, 8)
        self.lbl_previa = QLabel("Seleccioná un expediente para ver sus datos. Doble clic abre la carpeta.")
        estilos.rol(self.lbl_previa, "subtitulo")
        layout_inf.addWidget(self.lbl_previa)
        layout_grilla.addWidget(self.panel_inf)

        self.tabs.addTab(self.tab_grilla, "Listado de causas")
        self.tabs.tabBar().setTabButton(0, QTabBar.ButtonPosition.RightSide, None)
        self.cargar_listados()

    # ------------------------------------------
    # LISTADOS (filtros guardados)
    # ------------------------------------------
    def cargar_listados(self, elegir_id=None):
        self.cmb_listado.blockSignals(True)
        self.cmb_listado.clear()
        self.cmb_listado.addItem("Todos los expedientes", None)
        self._listados = listados.listados()
        for l in self._listados:
            self.cmb_listado.addItem(f"{l['nombre']}  ({len(listados.filtrar(l['criterios']))})", l["id"])
        if elegir_id:
            idx = self.cmb_listado.findData(elegir_id)
            self.cmb_listado.setCurrentIndex(max(idx, 0))
        self.cmb_listado.blockSignals(False)
        if hasattr(self, "panel_listados"):
            self.pintar_listados_laterales()

    def _elegir_listado(self, _indice=None):
        id_l = self.cmb_listado.currentData()
        self.listado_activo = next((l for l in getattr(self, "_listados", []) if l["id"] == id_l), None)
        self.criterios = dict(self.listado_activo["criterios"]) if self.listado_activo else {}
        self.actualizar_lista()

    def aplicar_listado(self, id_listado):
        self.ir_a("expedientes")
        self.tabs.setCurrentIndex(0)
        idx = self.cmb_listado.findData(id_listado)
        if idx >= 0:
            self.cmb_listado.setCurrentIndex(idx)
            self._elegir_listado()

    def abrir_filtros(self):
        dlg = DialogoFiltros(self.criterios, self,
                             nombre_listado=self.listado_activo["nombre"] if self.listado_activo else None,
                             id_listado=self.listado_activo["id"] if self.listado_activo else None)
        if dlg.exec():
            self.criterios = dlg.criterios
            if dlg.id_listado:
                self.cargar_listados(elegir_id=dlg.id_listado)
                self.listado_activo = next((l for l in self._listados if l["id"] == dlg.id_listado), None)
            else:
                self.cmb_listado.blockSignals(True)
                self.cmb_listado.setCurrentIndex(0)
                self.cmb_listado.blockSignals(False)
                self.listado_activo = None
            self.actualizar_lista()

    def quitar_filtros(self):
        self.criterios = {}
        self.listado_activo = None
        self.cmb_listado.blockSignals(True)
        self.cmb_listado.setCurrentIndex(0)
        self.cmb_listado.blockSignals(False)
        self.buscador.clear()
        self.actualizar_lista()

    def exportar_listado(self):
        titulo = self.listado_activo["nombre"] if self.listado_activo else "Listado de expedientes"
        exportar_listado(self, self.filas_visibles, titulo)

    def abrir_historial(self):
        DialogoHistorial(self.abrir_carpeta_por_id, self).exec()

    def actualizar_lista(self):
        self.tree.blockSignals(True)
        self.tree.setSortingEnabled(False)
        self.tree.clear()
        self.item_previo_con_botones = None
        self.tree.blockSignals(False)

        criterios = dict(self.criterios)
        if self.buscador.text().strip():
            criterios["texto"] = self.buscador.text().strip()
        self.filas_visibles = listados.filtrar(criterios)
        nombres_etq = {e["id"]: e for e in listados.etiquetas()}

        for x in self.filas_visibles:
            visible = "Vence plazo" if x["vence"] and x["estado"] != "Archivado" else x["estado"]
            ultimo = x["ultimo_mov"].strftime("%d/%m/%Y") if x["ultimo_mov"] else ""
            etqs = [nombres_etq[i]["nombre"] for i in x["etiquetas"] if i in nombres_etq]
            item = QTreeWidgetItem(["", x["nro_exp"], formato.caratula(x["caratula"]), visible, ", ".join(etqs), ultimo, "", str(x["id"])])
            item.setCheckState(self.COL_CHK, Qt.CheckState.Unchecked)
            fondo, texto, _borde = estilos.color_estado(visible)
            item.setForeground(self.COL_EST, QColor(texto))
            if visible != "En trámite":
                item.setBackground(self.COL_EST, QColor(fondo))
            if visible == "Archivado":
                for col in (self.COL_NRO, self.COL_CAR):
                    item.setForeground(col, QColor(estilos.TEXTO_DESHABILITADO))
            if x["etiquetas"] and x["etiquetas"][0] in nombres_etq:
                item.setBackground(self.COL_ETQ, QColor(nombres_etq[x["etiquetas"][0]]["color"]))
            item.setToolTip(self.COL_EST, "Hay un vencimiento en los próximos 3 días" if visible == "Vence plazo" else f"Estado: {visible}")
            if x["dias_sin_mov"] is not None:
                item.setToolTip(self.COL_ULT, f"Hace {x['dias_sin_mov']} días")
                if x["dias_sin_mov"] > 60 and x["estado"] not in ("Archivado", "Con sentencia"):
                    item.setForeground(self.COL_ULT, QColor(estilos.ALERTA_TEXTO))
            item.setToolTip(self.COL_CAR, x["caratula"])
            self.tree.addTopLevelItem(item)
        self.tree.setSortingEnabled(True)

        descripcion = listados.describir(criterios)
        n = len(self.filas_visibles)
        prefijo = f"{self.listado_activo['nombre']}: " if self.listado_activo else ""
        self.lbl_filtros.setText(f"{n} expediente{'s' if n != 1 else ''}" +
                                 (f"  ·  {prefijo}{descripcion}" if (descripcion or prefijo) else ""))
        self.btn_quitar_filtros.setVisible(bool(criterios or self.listado_activo))

    def manejar_seleccion_cambiada(self):
        item = self.tree.currentItem()

        if self.item_previo_con_botones and self.item_previo_con_botones != item:
            self.tree.removeItemWidget(self.item_previo_con_botones, self.COL_ACC)
            self.item_previo_con_botones = None

        if not item:
            self.lbl_previa.setText("Seleccioná un expediente para ver sus datos. Doble clic abre la carpeta.")
            return

        id_exp = item.text(self.COL_ID)
        conn = base_datos.conectar()
        res = conn.execute("SELECT caratula, juzgado, COALESCE(estado,'En trámite'), proximo_paso FROM expedientes WHERE id=?", (id_exp,)).fetchone()
        conn.close()
        if res:
            juzgado_db = res[1] or ""
            juz_mostrar = juzgado_db.replace(" | ", " - ")
            partes_juz = [x.strip() for x in juzgado_db.split("|")]
            org = juzgados.buscar(partes_juz[-1], partes_juz[0] if len(partes_juz) > 1 else None)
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
        btn_editar.setToolTip("Editar la ficha del expediente")
        btn_editar.setFixedSize(28, 24)
        estilos.variante(btn_editar, "icono")
        btn_editar.clicked.connect(lambda: self.editar_expediente_seleccionado(item))

        btn_borrar = QPushButton("✕")
        btn_borrar.setToolTip("Eliminar el expediente del sistema")
        btn_borrar.setFixedSize(28, 24)
        estilos.variante(btn_borrar, "icono", tono="peligro")
        btn_borrar.clicked.connect(lambda: self.eliminar_expediente_seleccionado(item))

        layout_btn.addWidget(btn_editar)
        layout_btn.addWidget(btn_borrar)

        self.tree.setItemWidget(item, self.COL_ACC, container)
        self.item_previo_con_botones = item

    # --- LÓGICA ANTI-CRASH PARA BORRADO INDIVIDUAL ---
    def eliminar_expediente_seleccionado(self, item):
        id_exp = item.text(self.COL_ID)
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
            if item.checkState(self.COL_CHK) == Qt.CheckState.Checked:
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
                id_exp = item.text(self.COL_ID)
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
        self.abrir_carpeta_por_id(item.text(self.COL_ID))

    def abrir_carpeta_por_id(self, id_exp):
        id_exp = str(id_exp)
        self.ir_a("expedientes")
        try:
            listados.registrar_consulta(id_exp, usuarios.id_actual())
        except Exception:
            logging.getLogger("iuser").exception("No se pudo anotar en el historial")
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

            carpeta = VentanaCarpeta(id_exp, info, callback_cerrar=al_cerrar_carpeta,
                                     editar_ficha=lambda i: self.formulario_expediente(id_editar=i))
            self.carpetas_abiertas[id_exp] = carpeta
            corta = formato.caratula(info[0])
            titulo_pestana = f"{corta[:24]}…" if len(corta) > 24 else corta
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
        id_exp = item.text(self.COL_ID)
        self.formulario_expediente(id_editar=id_exp)

    def formulario_expediente(self, id_editar=None):
        dlg = DialogoFicha(id_editar, self)
        if dlg.exec():
            self.actualizar_lista()
            self.cargar_listados(elegir_id=self.cmb_listado.currentData())
            self.panel_inicio.refrescar()
            # si la carpeta está abierta, se refresca el encabezado y las partes
            carpeta = self.carpetas_abiertas.get(str(dlg.id_exp))
            if carpeta and hasattr(carpeta, "refrescar_todo"):
                carpeta.refrescar_todo()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    if os.path.exists('assets/logo.png'):
        app.setWindowIcon(QIcon('assets/logo.png'))
    
    ventana = MainWindow()
    ventana.show()
    sys.exit(app.exec())
