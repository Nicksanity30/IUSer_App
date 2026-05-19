import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLineEdit, QTreeWidget, QTreeWidgetItem, 
                             QLabel, QFrame, QSplitter, QDialog, QFormLayout, 
                             QComboBox, QTabWidget, QCalendarWidget, QScrollArea, 
                             QMessageBox, QMenuBar, QCheckBox, QTabBar, QListWidget, 
                             QGridLayout, QHeaderView, QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, QUrl, QSettings, QTimer
from PyQt6.QtGui import QFont, QColor, QAction, QDesktopServices, QPixmap, QPainter, QPen, QIcon

# Importaciones de tu arquitectura
import base_datos
from folder_view import VentanaCarpeta
from agenda_view import VentanaAgenda
from datetime import datetime

# === PALETA DE COLORES BRANDING IUSER (RESTAURADA A LA ORIGINAL) ===
PANTONE_BASE = "#1A365D"        
PANTONE_MEDIO = "#2B4C7E"       
PANTONE_CLARO = "#E2E8F0"       
PANTONE_ACENTO = "#4299E1"      

BG_BLANCO = "#ffffff"           
BG_POSTIT = "#FFFDE7"           
SELECCION_AZUL = "#b3e5fc"      

# === BASE DE DATOS JUDICIAL INTEGRADA (NEUQUÉN) ===
ESTRUCTURA_JUDICIAL = {
    "NEUQUÉN": {
        "CÁMARAS DE APELACIONES": [
            "CÁMARA DE APELACIONES EN LO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA - SALA I",
            "CÁMARA DE APELACIONES EN LO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA - SALA II",
            "CÁMARA DE APELACIONES EN LO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA - SALA III"
        ],
        "JUZGADOS CIVILES, COMERCIALES Y DE MINERÍA": [
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 1",
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 2",
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 3",
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 4",
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 5",
            "JUZGADO CIVIL, COMERCIAL Y DE MINERÍA N° 6"
        ],
        "JUZGADOS DE JUICIOS EJECUTIVOS": [
            "JUZGADO EN LO SUCESORIO Y DE JUICIOS EJECUTIVOS N° 1",
            "JUZGADO EN LO SUCESORIO Y DE JUICIOS EJECUTIVOS N° 2",
            "JUZGADO EN LO SUCESORIO Y DE JUICIOS EJECUTIVOS N° 3"
        ],
        "JUZGADOS LABORALES": [
            "JUZGADO LABORAL N° 1", "JUZGADO LABORAL N° 2", "JUZGADO LABORAL N° 3", "JUZGADO LABORAL N° 4"
        ],
        "JUZGADOS DE FAMILIA": [
            "JUZGADO DE FAMILIA N° 1", "JUZGADO DE FAMILIA N° 2", "JUZGADO DE FAMILIA N° 3", 
            "JUZGADO DE FAMILIA N° 4", "JUZGADO DE FAMILIA N° 5", "JUZGADO DE FAMILIA N° 6"
        ],
        "JUZGADOS PROCESAL ADMINISTRATIVOS": [
            "JUZGADO PROCESAL ADMINISTRATIVO N° 1", "JUZGADO PROCESAL ADMINISTRATIVO N° 2"
        ]
    },
    "CUTRAL CO": {
        "CÁMARAS DE APELACIONES": ["CÁMARA DE APELACIONES EN LO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA"],
        "JUZGADOS CIVILES, COMERCIALES, LABORALES, DE MINERÍA Y FAMILIA": [
            "JUZGADO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA N° 1",
            "JUZGADO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA N° 2"
        ],
        "JUZGADOS DE FAMILIA": ["JUZGADO DE FAMILIA N° 1"]
    },
    "ZAPALA": {
        "CÁMARAS DE APELACIONES": ["CÁMARA DE APELACIONES EN LO CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA"],
        "JUZGADOS CIVILES, COMERCIALES, LABORALES, DE MINERÍA Y FAMILIA": [
            "JUZGADO CIVIL, COMERCIAL, LABORAL Y DE MINERÍA N° 1",
            "JUZGADO CIVIL, COMERCIAL, LABORAL Y DE MINERÍA N° 2"
        ],
        "JUZGADOS DE FAMILIA": ["JUZGADO DE FAMILIA N° 1"]
    },
    "SAN MARTÍN DE LOS ANDES": {
        "CÁMARAS DE APELACIONES": ["CÁMARA DE APELACIONES CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA"],
        "JUZGADOS CIVILES, COMERCIALES, LABORALES, DE MINERÍA Y FAMILIA": [
            "JUZGADO CIVIL, COMERCIAL, LABORAL Y DE MINERÍA N° 1"
        ],
        "JUZGADOS DE FAMILIA": ["JUZGADO DE FAMILIA N° 1"]
    },
    "JUNÍN DE LOS ANDES": {
        "JUZGADOS CIVILES, COMERCIALES, LABORALES, DE MINERÍA Y FAMILIA": ["JUZGADO CIVIL, COMERCIAL, LABORAL Y DE MINERÍA N° 1"],
        "JUZGADOS DE FAMILIA": ["JUZGADO DE FAMILIA N° 1"]
    },
    "VILLA LA ANGOSTURA": {
        "JUZGADOS MULTIFUEROS": ["JUZGADO CIVIL, COMERCIAL, LABORAL Y DE FAMILIA N° 1"]
    },
    "CHOS MALAL": {
        "CÁMARAS DE APELACIONES": ["CÁMARA DE APELACIONES CIVIL, COMERCIAL, LABORAL, DE MINERÍA Y FAMILIA"],
        "JUZGADOS CIVILES, COMERCIALES, LABORALES, DE MINERÍA Y FAMILIA": ["JUZGADO CIVIL, COMERCIAL, LABORAL Y DE MINERÍA N° 1"],
        "JUZGADOS DE FAMILIA": ["JUZGADO DE FAMILIA N° 1"]
    },
    "RINCÓN DE LOS SAUCES": {
        "JUZGADOS MULTIFUEROS": ["JUZGADO CIVIL, COMERCIAL, LABORAL Y DE FAMILIA N° 1"]
    },
    "OTRO (Completar manualmente)": {}
}

# === VENTANA: CONFIGURACIÓN DE USUARIO ===
class VentanaPerfil(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración del Perfil Profesional")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.resize(450, 400)
        self.setStyleSheet(f"background-color: {BG_BLANCO};")
        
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
        
        btn_guardar = QPushButton("💾 GUARDAR CAMBIOS")
        btn_guardar.setStyleSheet(f"background-color: {PANTONE_BASE}; color: white; padding: 10px; font-weight: bold; border-radius: 4px;")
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
        self.setStyleSheet(f"background-color: {BG_BLANCO};")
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

        btn_guardar = QPushButton("💾 GUARDAR ENLACES")
        btn_guardar.setStyleSheet(f"background-color: {PANTONE_MEDIO}; color: white; padding: 10px; font-weight: bold; border-radius: 4px;")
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
class CalendarioAnilladoWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet(f"background-color: {BG_BLANCO}; border-radius: 6px;")
        
        sombra = QGraphicsDropShadowEffect(self)
        sombra.setBlurRadius(12)
        sombra.setXOffset(3)
        sombra.setYOffset(5)
        sombra.setColor(QColor(0, 0, 0, 90))
        self.setGraphicsEffect(sombra)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 20, 5, 5) 
        layout.setSpacing(0)

        self.calendar = QCalendarWidget(self)
        self.calendar.setGridVisible(True)
        layout.addWidget(self.calendar)

        self.calendar.setStyleSheet(f"""
            QCalendarWidget QWidget {{ alternate-background-color: {BG_BLANCO}; }} 
            #qt_calendar_navigationbar {{ background-color: {BG_BLANCO}; border: none; }}
            QCalendarWidget QToolButton {{ color: {PANTONE_BASE}; background-color: transparent; font-size: 11pt; font-weight: bold; padding-right: 15px; }}
            QCalendarWidget QToolButton:hover {{ background-color: {PANTONE_CLARO}; border-radius: 4px; }}
            QCalendarWidget QSpinBox {{ color: {PANTONE_BASE}; background-color: transparent; font-weight: bold; font-size: 11pt; padding-right: 15px; }}
            QCalendarWidget QHeaderView {{ background-color: {PANTONE_CLARO}; color: {PANTONE_BASE}; font-weight: bold; font-size: 8pt; border: none; border-bottom: 2px solid {PANTONE_MEDIO}; }}
            QCalendarWidget QHeaderView::section {{ background-color: {PANTONE_CLARO}; color: {PANTONE_BASE}; border: none; padding: 4px; }}
            QCalendarWidget QAbstractItemView:enabled {{ font-size: 8pt; background-color: {BG_BLANCO}; selection-background-color: {SELECCION_AZUL}; selection-color: black; border: none; }}
        """)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#999999"), 1.5)
        painter.setPen(pen)
        ancho = self.width()
        for x in range(15, ancho - 15, 20):
            painter.setBrush(QColor("#e0e0e0"))
            painter.drawRoundedRect(x, 2, 6, 18, 3, 3)
            painter.setBrush(QColor("#222222"))
            painter.drawEllipse(x + 1, 14, 4, 4)

# === VENTANA PRINCIPAL ===
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IUSer - Gestión Jurídica Profesional")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.setMinimumSize(1100, 750)
        self.showMaximized()
        
        self.setStyleSheet(f"QMainWindow {{ background-color: {PANTONE_BASE}; }}")
        
        self.settings = QSettings("IUSer", "Preferencias")
        self.inicializar_enlaces_por_defecto()

        self.carpetas_abiertas = {}
        self.agenda_abierta = None
        self.item_previo_con_botones = None

        self.crear_menu_superior()

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.central_widget.setStyleSheet("background-color: transparent;")
        self.layout_principal = QHBoxLayout(self.central_widget)
        self.layout_principal.setContentsMargins(15, 15, 15, 15)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setStyleSheet("QSplitter::handle { background-color: transparent; width: 10px; }")
        self.layout_principal.addWidget(self.splitter)

        self.setup_panel_izquierdo()
        self.setup_panel_derecho()
        self.actualizar_lista()
        
        self.verificar_alertas_hoy()

    # --- DISCLAIMER AL CERRAR EL PROGRAMA ---
    def closeEvent(self, event):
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
            self.settings.setValue("web1_nom", "🏛️ Consulta Web (Jus Neuquén)")
            self.settings.setValue("web1_url", "https://www.jusneuquen.gov.ar/")
            self.settings.setValue("web2_nom", "⚖️ DEXTRA / Ingresos")
            self.settings.setValue("web2_url", "https://dextra.jusneuquen.gov.ar/")
            self.settings.setValue("web3_nom", "AFIP")
            self.settings.setValue("web3_url", "https://www.afip.gob.ar/")
            self.settings.setValue("web4_nom", "Boletín Oficial")
            self.settings.setValue("web4_url", "https://www.boletinoficial.gob.ar/")
            
            self.settings.setValue("cod1_nom", "CPCC\nNeuquén")
            self.settings.setValue("cod1_url", "http://biblioteca.jusneuquen.gov.ar/")
            self.settings.setValue("cod2_nom", "Código\nCivil y Com.")
            self.settings.setValue("cod2_url", "http://servicios.infoleg.gob.ar/infolegInternet/anexos/235000-239999/235975/norma.htm")
            self.settings.setValue("cod3_nom", "Código\nFiscal")
            self.settings.setValue("cod3_url", "https://dprneuquen.gob.ar/")
            self.settings.setValue("cod4_nom", "Const.\nNacional")
            self.settings.setValue("cod4_url", "http://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/804/norma.htm")

    def crear_menu_superior(self):
        barra_menu = self.menuBar()
        barra_menu.setStyleSheet(f"QMenuBar {{ background-color: {BG_BLANCO}; color: {PANTONE_BASE}; font-weight: bold; padding: 3px; border-bottom: 2px solid {PANTONE_ACENTO}; }} QMenuBar::item:selected {{ background-color: {PANTONE_CLARO}; }}")
        
        menu_perfil = barra_menu.addMenu("👤 Mi Perfil")
        act_configurar = QAction("⚙️ Configurar Datos y Membrete...", self)
        act_configurar.triggered.connect(self.abrir_perfil)
        menu_perfil.addAction(act_configurar)
        
        menu_herramientas = barra_menu.addMenu("🛠️ Herramientas Rápidas")
        menu_herramientas.addAction(QAction("Calculadora de Plazos (Próximamente)", self))
        menu_herramientas.addAction(QAction("Repositorio de Plantillas (Próximamente)", self))

        menu_enlaces = barra_menu.addMenu("🔗 Accesos y Enlaces")
        act_editar_enlaces = QAction("⚙️ Configurar Accesos Rápidos...", self)
        act_editar_enlaces.triggered.connect(self.abrir_config_enlaces)
        menu_enlaces.addAction(act_editar_enlaces)

    def abrir_perfil(self):
        dlg = VentanaPerfil(self)
        dlg.exec()

    def abrir_config_enlaces(self):
        dlg = VentanaConfigEnlaces(self)
        if dlg.exec():
            self.actualizar_botones_enlaces()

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
            msg.setStyleSheet(f"QMessageBox {{ background-color: {BG_BLANCO}; }} QLabel {{ color: {PANTONE_BASE}; font-size: 11pt; }} QPushButton {{ background-color: {PANTONE_MEDIO}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;}}")
            msg.exec()

    def setup_panel_izquierdo(self):
        self.panel_izq = QFrame()
        self.panel_izq.setFixedWidth(280)
        self.panel_izq.setStyleSheet("background-color: transparent; border: none;")
        layout = QVBoxLayout(self.panel_izq)
        layout.setContentsMargins(0, 0, 10, 0) 
        layout.setSpacing(15) 

        self.widget_calendario = CalendarioAnilladoWidget()
        self.mini_cal = self.widget_calendario.calendar
        self.mini_cal.selectionChanged.connect(self.actualizar_mini_agenda)
        layout.addWidget(self.widget_calendario)

        lbl_agenda = QLabel("📌 TAREAS DEL DÍA:")
        lbl_agenda.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_agenda.setStyleSheet(f"border: none; color: {PANTONE_CLARO};")
        layout.addWidget(lbl_agenda)

        self.lista_tareas = QListWidget()
        self.lista_tareas.setFixedHeight(90)
        self.lista_tareas.setStyleSheet(f"background-color: {BG_POSTIT}; border: none; border-radius: 4px; font-size: 9pt; color: #333;")
        
        sombra_agenda = QGraphicsDropShadowEffect(self)
        sombra_agenda.setBlurRadius(8)
        sombra_agenda.setXOffset(2)
        sombra_agenda.setYOffset(3)
        sombra_agenda.setColor(QColor(0, 0, 0, 80))
        self.lista_tareas.setGraphicsEffect(sombra_agenda)
        
        self.lista_tareas.doubleClicked.connect(self.abrir_agenda) 
        layout.addWidget(self.lista_tareas)

        btn_agenda = QPushButton("📅 ABRIR AGENDA COMPLETA")
        btn_agenda.setStyleSheet(f"QPushButton {{ background-color: {PANTONE_ACENTO}; color: white; border: none; padding: 6px; font-weight: bold; border-radius: 4px; font-size: 9pt; }} QPushButton:hover {{ background-color: {PANTONE_CLARO}; color: {PANTONE_BASE}; }}")
        btn_agenda.clicked.connect(self.abrir_agenda)
        layout.addWidget(btn_agenda)

        linea = QFrame()
        linea.setFrameShape(QFrame.Shape.HLine)
        linea.setStyleSheet(f"border: 1px solid {PANTONE_MEDIO};") 
        layout.addWidget(linea)

        self.contenedor_enlaces = QWidget()
        self.layout_enlaces = QVBoxLayout(self.contenedor_enlaces)
        self.layout_enlaces.setContentsMargins(0, 0, 0, 0)
        self.layout_enlaces.setSpacing(5)
        layout.addWidget(self.contenedor_enlaces)

        self.actualizar_botones_enlaces()
        
        layout.addStretch()
        self.actualizar_mini_agenda() 
        self.splitter.addWidget(self.panel_izq)

    def actualizar_botones_enlaces(self):
        while self.layout_enlaces.count():
            item = self.layout_enlaces.takeAt(0)
            if item.widget(): item.widget().deleteLater()

        lbl_links = QLabel("🔗 ACCESOS WEB:")
        lbl_links.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_links.setStyleSheet(f"border: none; color: {PANTONE_CLARO};")
        self.layout_enlaces.addWidget(lbl_links)

        for i in range(1, 5):
            nom = self.settings.value(f"web{i}_nom", f"Sitio {i}")
            url = self.settings.value(f"web{i}_url", "https://")
            btn = QPushButton(nom)
            btn.setStyleSheet(f"text-align: left; padding: 6px; background: {BG_BLANCO}; border: none; border-radius: 4px; font-size: 8pt; color: {PANTONE_BASE}; font-weight: bold;")
            btn.clicked.connect(lambda checked, u=url: QDesktopServices.openUrl(QUrl(u)))
            self.layout_enlaces.addWidget(btn)

        lbl_cod = QLabel("📚 CÓDIGOS Y LEYES:")
        lbl_cod.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_cod.setStyleSheet(f"border: none; color: {PANTONE_CLARO}; margin-top: 5px;")
        self.layout_enlaces.addWidget(lbl_cod)

        grid_codigos = QGridLayout()
        grid_codigos.setSpacing(4)
        posiciones = [(0,0), (0,1), (1,0), (1,1)]
        for i in range(1, 5):
            nom = self.settings.value(f"cod{i}_nom", f"Cod {i}")
            url = self.settings.value(f"cod{i}_url", "https://")
            btn_cod = QPushButton(nom)
            btn_cod.setMinimumHeight(45) 
            btn_cod.setStyleSheet(f"background: {PANTONE_CLARO}; border: none; border-radius: 4px; font-size: 8pt; font-weight: bold; color: {PANTONE_BASE};")
            btn_cod.clicked.connect(lambda checked, u=url: QDesktopServices.openUrl(QUrl(u)))
            row, col = posiciones[i-1]
            grid_codigos.addWidget(btn_cod, row, col)

        self.layout_enlaces.addLayout(grid_codigos)

    def actualizar_mini_agenda(self):
        self.lista_tareas.clear()
        fecha_sel = self.mini_cal.selectedDate().toString("dd/MM/yyyy")
        conn = base_datos.conectar()
        try:
            tareas = conn.execute("SELECT hora, descripcion FROM tareas WHERE fecha=? AND completada=0 ORDER BY hora", (fecha_sel,)).fetchall()
            if not tareas:
                self.lista_tareas.addItem("✅ Sin tareas pendientes.")
            else:
                for t in tareas:
                    self.lista_tareas.addItem(f"⏰ {t[0]} hs - {t[1]}")
        except:
            self.lista_tareas.addItem("No hay datos de agenda.")
        finally:
            conn.close()

    def setup_panel_derecho(self):
        self.panel_der = QWidget()
        layout_principal = QVBoxLayout(self.panel_der)
        layout_principal.setContentsMargins(0, 0, 0, 0) 

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.cerrar_pestana)
        
        sombra_fichero = QGraphicsDropShadowEffect(self)
        sombra_fichero.setBlurRadius(15)
        sombra_fichero.setXOffset(5)
        sombra_fichero.setYOffset(5)
        sombra_fichero.setColor(QColor(0, 0, 0, 90))
        self.tabs.setGraphicsEffect(sombra_fichero)

        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid {PANTONE_MEDIO}; background-color: {BG_BLANCO}; border-radius: 6px; top: -1px; }}
            QTabBar::tab {{ background-color: {PANTONE_CLARO}; border: 1px solid {PANTONE_MEDIO}; border-bottom-color: {PANTONE_MEDIO}; border-top-left-radius: 12px; border-top-right-radius: 4px; padding: 8px 16px; margin-right: 3px; color: {PANTONE_BASE}; font-family: 'Segoe UI', Arial; font-size: 10pt; font-weight: bold; }}
            QTabBar::tab:selected {{ background-color: {BG_BLANCO}; border-bottom-color: {BG_BLANCO}; border-top: 3px solid #8B0000; color: black; }}
            QTabBar::tab:hover:!selected {{ background-color: #cbd5e1; }}
        """)
        layout_principal.addWidget(self.tabs)

        self.tab_grilla = QWidget()
        layout_grilla = QVBoxLayout(self.tab_grilla)
        layout_grilla.setContentsMargins(10, 10, 10, 10)

        barra_sup = QHBoxLayout()
        self.btn_nuevo = QPushButton("+ NUEVO EXPEDIENTE")
        self.btn_nuevo.setStyleSheet(f"background-color: {PANTONE_ACENTO}; color: white; border: none; padding: 6px 12px; font-weight: bold; border-radius: 4px;")
        self.btn_nuevo.clicked.connect(self.formulario_expediente)

        # --- BOTÓN PARA BORRADO MULTIPLE (LOTE) ---
        self.btn_borrar_lote = QPushButton("🗑️ BORRAR SELECCIONADOS")
        self.btn_borrar_lote.setStyleSheet(f"background-color: #ef5350; color: white; border: none; padding: 6px 12px; font-weight: bold; border-radius: 4px;")
        self.btn_borrar_lote.clicked.connect(self.borrar_expedientes_seleccionados)
        self.btn_borrar_lote.setToolTip("Eliminar todos los expedientes con la casilla marcada")
        
        self.buscador = QLineEdit()
        self.buscador.setPlaceholderText("🔍 Buscar por carátula o número (Filtro en tiempo real)...")
        self.buscador.setStyleSheet(f"background-color: {PANTONE_CLARO}; color: {PANTONE_BASE}; padding: 6px; border: 1px solid {PANTONE_MEDIO}; border-radius: 4px; font-size: 10pt; font-weight: bold;")
        self.buscador.textChanged.connect(self.actualizar_lista)

        barra_sup.addWidget(self.btn_nuevo)
        barra_sup.addWidget(self.btn_borrar_lote)
        barra_sup.addWidget(self.buscador)
        layout_grilla.addLayout(barra_sup)

        self.tree = QTreeWidget()
        # --- 5 COLUMNAS: AHORA INCLUYE CHECKBOX ---
        self.tree.setColumnCount(5) 
        self.tree.setHeaderLabels(["☑️", "Nro Expediente", "Carátula", "Acciones", "ID"])
        self.tree.setColumnWidth(0, 40)
        self.tree.setColumnWidth(1, 140)
        self.tree.setColumnWidth(2, 450)
        self.tree.setColumnWidth(3, 110) 
        self.tree.hideColumn(4) 
        
        self.tree.setStyleSheet(f"""
            QTreeWidget {{ background-color: {BG_BLANCO}; alternate-background-color: #f8fafc; border: 1px solid #e2e8f0; font-size: 9pt; border-radius: 4px; }}
            QTreeWidget::item {{ height: 28px; }}
            QTreeWidget::item:selected {{ background-color: {PANTONE_CLARO}; color: black; }}
            QHeaderView::section {{ background-color: {PANTONE_CLARO}; color: {PANTONE_BASE}; padding: 4px; border: 1px solid {PANTONE_MEDIO}; font-weight: bold; font-size: 9pt; }}
        """)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(self.abrir_carpeta)
        
        self.tree.itemSelectionChanged.connect(self.manejar_seleccion_cambiada)
        layout_grilla.addWidget(self.tree)

        self.panel_inf = QFrame()
        self.panel_inf.setFixedHeight(70)
        self.panel_inf.setStyleSheet(f"background-color: {PANTONE_CLARO}; border: 1px solid {PANTONE_MEDIO}; border-radius: 4px;")
        layout_inf = QVBoxLayout(self.panel_inf)
        layout_inf.setContentsMargins(5, 5, 5, 5)
        self.lbl_previa = QLabel("Seleccione un expediente para ver detalles...")
        self.lbl_previa.setFont(QFont("Segoe UI", 9))
        self.lbl_previa.setStyleSheet(f"color: {PANTONE_BASE}; font-weight: bold;")
        layout_inf.addWidget(self.lbl_previa)
        layout_grilla.addWidget(self.panel_inf)

        self.tabs.addTab(self.tab_grilla, "🏠 Listado de Causas")
        self.tabs.tabBar().setTabButton(0, QTabBar.ButtonPosition.RightSide, None)
        self.splitter.addWidget(self.panel_der)

    def actualizar_lista(self):
        # Bloqueamos eventos visuales un instante para no colapsar la UI
        self.tree.blockSignals(True)
        self.tree.clear()
        self.item_previo_con_botones = None
        self.tree.blockSignals(False)
        
        filtro = self.buscador.text()
        conn = base_datos.conectar(); cursor = conn.cursor()
        query = "SELECT id, nro_exp, caratula FROM expedientes"
        if filtro: query += f" WHERE caratula LIKE '%{filtro}%' OR nro_exp LIKE '%{filtro}%'"
        cursor.execute(query)
        for fila in cursor.fetchall(): 
            item = QTreeWidgetItem(["", str(fila[1]), str(fila[2]), "", str(fila[0])])
            item.setCheckState(0, Qt.CheckState.Unchecked) # Habilita la casilla
            self.tree.addTopLevelItem(item)
        conn.close()

    def manejar_seleccion_cambiada(self):
        item = self.tree.currentItem()
        
        if self.item_previo_con_botones and self.item_previo_con_botones != item:
            self.tree.removeItemWidget(self.item_previo_con_botones, 3)
            self.item_previo_con_botones = None
            
        if not item:
            self.lbl_previa.setText("Seleccione un expediente para ver detalles...")
            return

        id_exp = item.text(4)
        conn = base_datos.conectar()
        res = conn.execute("SELECT caratula, juzgado FROM expedientes WHERE id=?", (id_exp,)).fetchone()
        conn.close()
        if res: 
            juzgado_db = res[1]
            if " | " in juzgado_db:
                juz_mostrar = juzgado_db.replace(" | ", " - ")
            else:
                juz_mostrar = juzgado_db
            self.lbl_previa.setText(f"<b>EXPEDIENTE:</b> {res[0]}<br><b>JUZGADO:</b> {juz_mostrar}")

        container = QWidget()
        layout_btn = QHBoxLayout(container)
        layout_btn.setContentsMargins(2, 2, 2, 2)
        layout_btn.setSpacing(4)
        layout_btn.setAlignment(Qt.AlignmentFlag.AlignRight)

        btn_editar = QPushButton("✏️")
        btn_editar.setToolTip("Editar Ficha del Expediente")
        btn_editar.setFixedSize(24, 22)
        btn_editar.setStyleSheet(f"background-color: {PANTONE_ACENTO}; color: white; border: none; border-radius: 3px; font-weight: bold;")
        btn_editar.clicked.connect(lambda: self.editar_expediente_seleccionado(item))

        btn_borrar = QPushButton("🗑️")
        btn_borrar.setToolTip("Eliminar Expediente del Sistema")
        btn_borrar.setFixedSize(24, 22)
        btn_borrar.setStyleSheet("background-color: #ef5350; color: white; border: none; border-radius: 3px; font-weight: bold;")
        btn_borrar.clicked.connect(lambda: self.eliminar_expediente_seleccionado(item))

        layout_btn.addWidget(btn_editar)
        layout_btn.addWidget(btn_borrar)
        
        self.tree.setItemWidget(item, 3, container)
        self.item_previo_con_botones = item

    # --- LÓGICA ANTI-CRASH PARA BORRADO INDIVIDUAL ---
    def eliminar_expediente_seleccionado(self, item):
        id_exp = item.text(4)
        caratula = item.text(2)
        
        confirmacion = QMessageBox.question(
            self, "Confirmar Eliminación",
            f"¿Está seguro de que desea eliminar por completo el expediente?\n\n👉 '{caratula}'\n\nEsta acción borrará también todos sus movimientos históricos asociados.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if confirmacion == QMessageBox.StandardButton.Yes:
            # 1. Borramos de base de datos
            conn = base_datos.conectar()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM actuaciones WHERE expediente_id=?", (id_exp,))
            cursor.execute("DELETE FROM expedientes WHERE id=?", (id_exp,))
            conn.commit()
            conn.close()
            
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
            conn = base_datos.conectar()
            cursor = conn.cursor()
            for item in items_a_borrar:
                id_exp = item.text(4)
                cursor.execute("DELETE FROM actuaciones WHERE expediente_id=?", (id_exp,))
                cursor.execute("DELETE FROM expedientes WHERE id=?", (id_exp,))
                
                if str(id_exp) in self.carpetas_abiertas:
                    widget = self.carpetas_abiertas[str(id_exp)]
                    idx = self.tabs.indexOf(widget)
                    if idx != -1: self.tabs.removeTab(idx)
                    del self.carpetas_abiertas[str(id_exp)]
            conn.commit()
            conn.close()
            
            self.item_previo_con_botones = None
            QMessageBox.information(self, "Borrado Exitoso", f"Se eliminaron {len(items_a_borrar)} expedientes correctamente.")
            QTimer.singleShot(50, self.actualizar_lista)

    def abrir_carpeta(self, item, column):
        self.abrir_carpeta_por_id(item.text(4))

    def abrir_carpeta_por_id(self, id_exp):
        id_exp = str(id_exp)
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
            carpeta.setStyleSheet(f"background-color: {BG_BLANCO}; border: none;")
            self.carpetas_abiertas[id_exp] = carpeta
            titulo_pestana = f"📂 {info[0][:15]}..." if len(info[0]) > 15 else f"📂 {info[0]}"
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
        if self.agenda_abierta is None: self.agenda_abierta = VentanaAgenda(callback_abrir_carpeta=self.abrir_carpeta_por_id)
        self.agenda_abierta.show()
        self.agenda_abierta.activateWindow()

    def editar_expediente_seleccionado(self, item):
        id_exp = item.text(4)
        self.formulario_expediente(id_editar=id_exp)

    def formulario_expediente(self, id_editar=None):
        dlg = QDialog(self)
        dlg.setWindowTitle("Ficha de Expediente" if not id_editar else "Editar Ficha de Expediente")
        dlg.setWindowIcon(QIcon("assets/logo.png"))
        dlg.resize(650, 500)
        dlg.setStyleSheet(f"background-color: {BG_BLANCO};")
        layout = QVBoxLayout(dlg)

        tabs = QTabWidget()
        tabs.setStyleSheet(f"QTabBar::tab {{ background: {PANTONE_CLARO}; padding: 8px; border: 1px solid {PANTONE_MEDIO}; }} QTabBar::tab:selected {{ background: {BG_BLANCO}; font-weight: bold; border-bottom: none; }} QWidget {{ background: {BG_BLANCO}; }}")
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
        
        form_gen.addRow("Carátula:", campos['caratula'])
        form_gen.addRow("Nro Expediente:", campos['nro_exp'])
        form_gen.addRow("Ciudad / Circunscripción:", campos['ciudad']) 
        form_gen.addRow("Aplicación / Fuero:", campos['aplicacion'])                   
        form_gen.addRow("Organismo Exacto:", campos['organismo'])
        form_gen.addRow("", campos['juzgado_manual']) 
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

        btn_guardar = QPushButton("💾 GUARDAR FICHA COMPLETA")
        btn_guardar.setStyleSheet(f"background-color: {PANTONE_ACENTO}; color: white; padding: 10px; font-weight: bold; border-radius: 4px;")
        layout.addWidget(btn_guardar)

        if id_editar:
            conn = base_datos.conectar()
            exp = conn.execute("SELECT caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail, monto_reclamo, fecha_inicio FROM expedientes WHERE id=?", (id_editar,)).fetchone()
            conn.close()
            if exp:
                campos['caratula'].setText(exp[0]); campos['nro_exp'].setText(exp[1])
                
                juzgado_db = exp[2]
                if " | " in juzgado_db:
                    partes = juzgado_db.split(" | ")
                    if len(partes) == 3 and partes[0] in ESTRUCTURA_JUDICIAL:
                        campos['ciudad'].setCurrentText(partes[0])
                        campos['aplicacion'].setCurrentText(partes[1])
                        campos['organismo'].setCurrentText(partes[2])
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
            valores = (campos['caratula'].text(), campos['nro_exp'].text(), juzgado_fuero, campos['responsable'].text(), campos['act_nom'].text(), campos['act_cuit'].text(), campos['act_dom'].text(), campos['act_loc'].text(), campos['act_tel'].text(), campos['act_mail'].text(), campos['dem_nom'].text(), campos['dem_cuit'].text(), campos['dem_dom'].text(), campos['dem_loc'].text(), campos['dem_tel'].text(), campos['dem_mail'].text(), campos['monto_reclamo'].text(), campos['fecha_inicio'].text())
            
            if id_editar:
                cursor.execute('''UPDATE expedientes SET caratula=?, nro_exp=?, juzgado=?, responsable=?, act_nom=?, act_cuit=?, act_dom=?, act_loc=?, act_tel=?, act_mail=?, dem_nom=?, dem_cuit=?, dem_dom=?, dem_loc=?, dem_tel=?, dem_mail=?, monto_reclamo=?, fecha_inicio=? WHERE id=?''', valores + (id_editar,))
            else:
                cursor.execute('''INSERT INTO expedientes (caratula, nro_exp, juzgado, responsable, act_nom, act_cuit, act_dom, act_loc, act_tel, act_mail, dem_nom, dem_cuit, dem_dom, dem_loc, dem_tel, dem_mail, monto_reclamo, fecha_inicio) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', valores)
            
            conn.commit(); conn.close()
            self.actualizar_lista()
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
