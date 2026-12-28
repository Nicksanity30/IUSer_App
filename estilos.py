"""
Identidad visual de IUSer — estilo "escritorio jurídico".

Mezcla de dos ideas:
  - Editorial: fondo claro, líneas finas grises, títulos con serifa (Lora), casi sin color.
  - Paleta C: el celeste queda como único acento (selección, menú activo, vencimientos).
El color fuerte se reserva para lo que tiene significado (origen de los movimientos, estados).

TODO el aspecto sale de acá. En las ventanas no se escriben colores: se marca el rol del control:
    estilos.variante(boton, "primario" | "suave" | "exito" | "peligro" | "alerta" | "enlace" | "icono" | "nav")
    estilos.rol(label, "display" | "titulo" | "subtitulo" | "seccion" | "ayuda" | "kpi")
    marco.setObjectName("tarjeta")
"""
import os

# ==========================================
# PALETA
# ==========================================
FONDO = "#FAFAF8"           # gris perla: fondo general
SUPERFICIE = "#FFFFFF"      # tarjetas, tablas, editores
LAVADO = "#F4F4F2"          # superficie apenas marcada (hover, píldoras neutras)
TINTA = "#1C2430"           # acción principal (botón lleno), títulos fuertes
TINTA_HOVER = "#0E141C"

CELESTE_SUAVE = "#E3EEF7"   # acento: menú activo, selección suave
CELESTE = "#A9C7E3"
CELESTE_MEDIO = "#7FA8CF"   # foco de campos
AZUL = "#3E5F82"            # links, textos de acento
AZUL_OSCURO = "#2C4766"
ARENA = "#E8D5C4"
ARENA_SUAVE = "#F6EEE6"
ARENA_TEXTO = "#7A5A40"

TEXTO = "#1F1F1F"
TEXTO_SUAVE = "#6B6B6B"
TEXTO_DESHABILITADO = "#A8A8A4"
BORDE = "#E6E6E3"           # líneas finas
BORDE_FUERTE = "#D4D4CF"    # contorno de controles y tarjetas
CABECERA = "#F7F7F5"
ALTERNADA = "#FAFAF9"
SELECCION = "#DCE9F5"
HOVER_FILA = "#F1F5FA"

EXITO_FONDO, EXITO_TEXTO, EXITO_BORDE = "#E7F1EA", "#3F6F52", "#C9DFCF"
PELIGRO_FONDO, PELIGRO_TEXTO, PELIGRO_BORDE = "#F9E7E5", "#A3433C", "#EDC9C4"
ALERTA_FONDO, ALERTA_TEXTO, ALERTA_BORDE = "#FBF1DC", "#8A6116", "#EEDDB5"

# Agenda: tareas cumplidas en verde muy clarito, tono crema
CUMPLIDA_FONDO, CUMPLIDA_TEXTO = "#EEF3E6", "#7C8B74"
DIA_CON_TAREAS = "#F3DFC9"
RESALTADO_FONDO, RESALTADO_TEXTO = "#FBF1DC", "#8A4B16"

# Estados del expediente: (fondo, texto, borde)
ESTADOS = ["En trámite", "En prueba", "Audiencia", "Para sentencia", "Con sentencia", "Paralizado", "Archivado"]
ESTADO_COLORES = {
    "En trámite":     ("#FFFFFF", "#3A3A3A", "#CFCFCB"),
    "En prueba":      ("#E1F1F0", "#2F625E", "#BEDDDA"),
    "Audiencia":      ("#ECE8F6", "#4B3F72", "#D6CEEC"),
    "Para sentencia": ("#FBF1DC", "#8A6116", "#EEDDB5"),
    "Con sentencia":  ("#F4F4F2", "#5C5C5C", "#E0E0DC"),
    "Paralizado":     ("#F6EEE6", "#7A5A40", "#E8D5C4"),
    "Archivado":      ("#F4F4F2", "#9A9A96", "#E6E6E3"),
    "Vence plazo":    ("#E3EEF7", "#2C4766", "#A9C7E3"),   # se calcula solo, no se elige
}

FUENTE = "Segoe UI"
SERIF = "Georgia"   # se reemplaza por Lora al iniciar, si la fuente está en assets/fonts


def color_estado(estado):
    return ESTADO_COLORES.get(estado or "En trámite", ESTADO_COLORES["En trámite"])


# ==========================================
# HOJA DE ESTILOS GLOBAL  (__SERIF__ se reemplaza al aplicar)
# ==========================================
QSS = f"""
QWidget {{ color: {TEXTO}; }}
QMainWindow, QDialog {{ background-color: {FONDO}; }}
QWidget#fondo, QWidget#pagina {{ background-color: {FONDO}; }}
QLabel {{ background: transparent; }}
QLabel[rol="display"] {{ font-family: "__SERIF__"; font-size: 19pt; color: {TEXTO}; }}
QLabel[rol="titulo"] {{ font-family: "__SERIF__"; font-size: 14pt; color: {TEXTO}; }}
QLabel[rol="kpi"] {{ font-family: "__SERIF__"; font-size: 20pt; color: {TEXTO}; }}
QLabel[rol="kpi"][tono="acento"] {{ color: {AZUL_OSCURO}; }}
QLabel[rol="logo"] {{ font-family: "__SERIF__"; font-size: 17pt; color: {TINTA}; }}
QLabel[rol="subtitulo"] {{ color: {TEXTO_SUAVE}; }}
QLabel[rol="seccion"] {{ font-size: 8pt; font-weight: 600; color: {TEXTO_SUAVE}; }}
QLabel[rol="ayuda"] {{ font-size: 9pt; color: {TEXTO_SUAVE}; }}
QLabel[rol="link"] {{ color: {AZUL_OSCURO}; text-decoration: underline; }}

QFrame#tarjeta {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 12px;
}}
QFrame#tarjeta[tono="acento"] {{ background-color: #F3F7FB; border-color: {CELESTE}; }}
QFrame#tarjeta:hover[clickeable="true"] {{ border-color: {CELESTE_MEDIO}; }}
QFrame#barraLateral {{
    background-color: {SUPERFICIE};
    border-right: 1px solid {BORDE_FUERTE};
}}
QFrame#barraSuperior {{
    background-color: {SUPERFICIE};
    border-bottom: 1px solid {BORDE_FUERTE};
}}
QFrame#separador {{ background-color: {BORDE}; max-height: 1px; border: none; }}

/* ---------- Menú contextual ---------- */
QMenu {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE_FUERTE};
    padding: 4px;
}}
QMenu::item {{ padding: 7px 24px 7px 14px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {CELESTE_SUAVE}; color: {AZUL_OSCURO}; }}
QMenu::item:disabled {{ color: {TEXTO_DESHABILITADO}; }}
QMenu::separator {{ height: 1px; background: {BORDE}; margin: 4px 8px; }}

/* ---------- Botones ---------- */
QPushButton {{
    background-color: {SUPERFICIE};
    color: {TEXTO};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 500;
}}
QPushButton:hover {{ background-color: {LAVADO}; border-color: #BDBDB8; }}
QPushButton:pressed {{ background-color: {SELECCION}; }}
QPushButton:focus {{ border-color: {CELESTE_MEDIO}; }}
QPushButton:disabled {{ color: {TEXTO_DESHABILITADO}; background-color: {LAVADO}; border-color: {BORDE}; }}

QPushButton[variante="primario"] {{ background-color: {TINTA}; color: white; border: 1px solid {TINTA}; font-weight: 600; }}
QPushButton[variante="primario"]:hover {{ background-color: {TINTA_HOVER}; border-color: {TINTA_HOVER}; }}
QPushButton[variante="primario"]:disabled {{ background-color: #9AA1AA; border-color: #9AA1AA; color: white; }}

QPushButton[variante="suave"] {{ background-color: {CELESTE_SUAVE}; color: {AZUL_OSCURO}; border: 1px solid {CELESTE}; }}
QPushButton[variante="suave"]:hover {{ background-color: {SELECCION}; border-color: {CELESTE_MEDIO}; }}

QPushButton[variante="exito"] {{ background-color: {EXITO_FONDO}; color: {EXITO_TEXTO}; border: 1px solid {EXITO_BORDE}; }}
QPushButton[variante="exito"]:hover {{ border-color: {EXITO_TEXTO}; }}
QPushButton[variante="peligro"] {{ background-color: {SUPERFICIE}; color: {PELIGRO_TEXTO}; border: 1px solid {PELIGRO_BORDE}; }}
QPushButton[variante="peligro"]:hover {{ background-color: {PELIGRO_FONDO}; border-color: {PELIGRO_TEXTO}; }}
QPushButton[variante="alerta"] {{ background-color: {SUPERFICIE}; color: {ALERTA_TEXTO}; border: 1px solid {ALERTA_BORDE}; }}
QPushButton[variante="alerta"]:hover {{ background-color: {ALERTA_FONDO}; border-color: {ALERTA_TEXTO}; }}
QPushButton[variante="acento"] {{ background-color: {ARENA}; color: {ARENA_TEXTO}; border: 1px solid {ARENA}; }}

QPushButton[variante="enlace"] {{
    background: transparent; border: none; text-align: left; padding: 3px 2px;
    color: {AZUL_OSCURO}; font-weight: 500; text-decoration: underline;
}}
QPushButton[variante="enlace"]:hover {{ color: {TINTA}; }}
QPushButton[variante="chip"] {{
    background-color: {SUPERFICIE}; color: {TEXTO}; border: 1px solid {BORDE_FUERTE};
    border-radius: 14px; padding: 5px 12px; font-weight: 400;
}}
QPushButton[variante="chip"]:hover {{ background-color: {CELESTE_SUAVE}; border-color: {CELESTE}; color: {AZUL_OSCURO}; }}
QPushButton[variante="tile"] {{
    background-color: {SUPERFICIE}; color: {TEXTO}; border: 1px solid {BORDE_FUERTE};
    font-size: 9pt; padding: 6px;
}}
QPushButton[variante="tile"]:hover {{ background-color: {CELESTE_SUAVE}; }}
QPushButton[variante="icono"] {{ padding: 0px; border-radius: 6px; font-weight: 400; }}
QPushButton[variante="icono"][tono="peligro"] {{ color: {PELIGRO_TEXTO}; border-color: {PELIGRO_BORDE}; }}

/* Menú lateral */
QPushButton[variante="nav"] {{
    background: transparent; border: 1px solid transparent; border-radius: 8px;
    text-align: left; padding: 8px 12px; color: {TEXTO_SUAVE}; font-weight: 500;
}}
QPushButton[variante="nav"]:hover {{ background-color: {LAVADO}; color: {TEXTO}; }}
QPushButton[variante="nav"]:checked {{ background-color: {CELESTE_SUAVE}; border-color: {CELESTE}; color: {AZUL_OSCURO}; font-weight: 600; }}
QPushButton[variante="nav"][pronto="true"] {{ color: {TEXTO_DESHABILITADO}; }}
/* Barra superior */
QPushButton[variante="topnav"] {{
    background: transparent; border: none; border-bottom: 2px solid transparent; border-radius: 0px;
    padding: 6px 4px 16px 4px; margin: 0px 12px; color: {TEXTO_SUAVE}; font-size: 11pt; font-weight: 400;
}}
QPushButton[variante="topnav"]:hover {{ color: {TEXTO}; background: transparent; }}
QPushButton[variante="topnav"]:checked {{ color: {TINTA}; border-bottom: 2px solid {TINTA}; font-weight: 600; }}
QPushButton[variante="lupa"] {{ border: none; background: transparent; border-radius: 17px; min-width: 34px; min-height: 34px; padding: 0px; }}
QPushButton[variante="lupa"]:hover {{ background-color: {LAVADO}; }}
QPushButton[variante="avatar"] {{
    background-color: {CELESTE_SUAVE}; color: {AZUL_OSCURO}; border: 1px solid {CELESTE};
    border-radius: 18px; padding: 0px; font-weight: 600; font-size: 9pt;
}}
QPushButton[variante="avatar"]:hover {{ border-color: {AZUL}; }}
QPushButton[variante="subnav"] {{
    background: transparent; border: none; border-radius: 6px;
    text-align: left; padding: 4px 12px; color: {TEXTO_SUAVE}; font-size: 9pt;
}}
QPushButton[variante="subnav"]:hover {{ background-color: {LAVADO}; color: {AZUL_OSCURO}; }}

/* ---------- Campos ---------- */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 8px;
    padding: 5px 8px;
    selection-background-color: {SELECCION};
    selection-color: {TEXTO};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
QDateEdit:focus, QTimeEdit:focus, QSpinBox:focus {{ border: 1px solid {CELESTE_MEDIO}; }}
QLineEdit[rol="buscador"] {{ padding: 7px 12px; font-size: 10pt; }}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border: none;
}}
QComboBox::down-arrow, QDateEdit::down-arrow {{ image: url(__ICONOS__/flecha_abajo.svg); width: 12px; height: 12px; }}
QComboBox::down-arrow:on {{ top: 1px; }}
QComboBox QAbstractItemView {{
    background-color: {SUPERFICIE}; border: 1px solid {BORDE_FUERTE};
    selection-background-color: {CELESTE_SUAVE}; selection-color: {AZUL_OSCURO};
}}
QCheckBox {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator {{ width: 15px; height: 15px; border: 1px solid {BORDE_FUERTE}; border-radius: 4px; background: {SUPERFICIE}; }}
QCheckBox::indicator:hover {{ border: 1px solid {CELESTE_MEDIO}; }}
QCheckBox::indicator:checked {{ background: {AZUL_OSCURO}; border: 1px solid {AZUL_OSCURO}; image: url(__ICONOS__/tilde.svg); }}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0px; border: none; }}
QGroupBox {{ border: 1px solid {BORDE}; border-radius: 10px; margin-top: 14px; padding: 10px; background-color: {SUPERFICIE}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {TEXTO_SUAVE}; font-weight: 600; }}

/* ---------- Listas y grillas ---------- */
QTreeWidget, QTreeView, QListWidget, QListView, QTableWidget, QTableView {{
    background-color: {SUPERFICIE};
    alternate-background-color: {ALTERNADA};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 10px;
    outline: 0;
}}
QTreeView::item, QListView::item {{ padding: 4px 4px; min-height: 24px; border-bottom: 1px solid {BORDE}; }}
QTreeView::item:hover, QListView::item:hover {{ background-color: {HOVER_FILA}; }}
QTreeView::item:selected, QListView::item:selected {{ background-color: {SELECCION}; color: {TEXTO}; }}
QListWidget#postit {{
    background-color: {ARENA_SUAVE}; border: 1px solid {ARENA}; border-radius: 10px; font-size: 9pt;
}}
QListWidget#limpia {{ border: none; background: transparent; }}
QListWidget#limpia::item {{ border-bottom: 1px solid {BORDE}; padding: 6px 2px; }}
QHeaderView {{ background-color: {CABECERA}; border: none; }}
QHeaderView::section {{
    background-color: {CABECERA};
    color: {TEXTO_SUAVE};
    border: none;
    border-bottom: 1px solid {BORDE_FUERTE};
    border-right: 1px solid {BORDE};
    padding: 6px 8px;
    font-weight: 600;
    font-size: 9pt;
}}

/* ---------- Pestañas (subrayado editorial) ---------- */
QTabWidget::pane {{
    border: 1px solid {BORDE_FUERTE};
    background-color: {SUPERFICIE};
    border-radius: 12px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {TEXTO_SUAVE};
    padding: 8px 16px;
    margin-right: 4px;
    border: none;
    border-bottom: 2px solid transparent;
    font-weight: 500;
}}
QTabBar::tab:selected {{ color: {TEXTO}; border-bottom: 2px solid {TINTA}; }}
QTabBar::tab:hover:!selected {{ color: {TEXTO}; border-bottom: 2px solid {BORDE_FUERTE}; }}

/* ---------- Calendario ---------- */
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background-color: {SUPERFICIE}; border: none; }}
QCalendarWidget QToolButton {{
    color: {TEXTO}; background: transparent; border: none;
    font-family: "__SERIF__"; font-size: 11pt; padding: 4px 10px; border-radius: 6px;
}}
QCalendarWidget QToolButton:hover {{ background-color: {LAVADO}; }}
QCalendarWidget QSpinBox {{ border: none; background: transparent; color: {TEXTO}; }}
QCalendarWidget QAbstractItemView {{
    background-color: {SUPERFICIE};
    selection-background-color: {TINTA};
    selection-color: white;
    font-size: 9pt;
    border: none;
    outline: 0;
}}
QCalendarWidget QAbstractItemView:disabled {{ color: {TEXTO_DESHABILITADO}; }}

/* ---------- Varios ---------- */
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDE_FUERTE}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #BDBDB8; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDE_FUERTE}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background-color: {TINTA}; color: white; border: none;
    padding: 6px 8px; border-radius: 4px; font-size: 9pt;
}}
QSplitter::handle {{ background: transparent; }}
QStatusBar {{ background-color: {SUPERFICIE}; border-top: 1px solid {BORDE}; color: {TEXTO_SUAVE}; }}
QMessageBox {{ background-color: {FONDO}; }}
QMessageBox QPushButton {{ min-width: 80px; }}
"""


# ==========================================
# AYUDANTES
# ==========================================
def _repulir(widget):
    """Qt no re-aplica el estilo solo cuando cambia una propiedad: hay que pedírselo."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def variante(boton, nombre, tono=None):
    boton.setProperty("variante", nombre)
    if tono:
        boton.setProperty("tono", tono)
    _repulir(boton)
    return boton


def rol(widget, nombre, tono=None):
    widget.setProperty("rol", nombre)
    if tono:
        widget.setProperty("tono", tono)
    _repulir(widget)
    return widget


def fuente_serif(puntos=12):
    from PyQt6.QtGui import QFont
    return QFont(SERIF, puntos)


def _cargar_serif():
    """Registra Lora (assets/fonts) y devuelve la mejor serifa disponible."""
    global SERIF
    from PyQt6.QtGui import QFontDatabase
    import rutas
    # En las pruebas automáticas (sin pantalla) Qt no ve las fuentes de Windows: las cargamos a mano
    from PyQt6.QtGui import QGuiApplication
    import sys
    if sys.platform == "win32" and QGuiApplication.platformName() == "offscreen":
        fuentes_win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        for nombre in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "seguisb.ttf", "seguisym.ttf", "georgia.ttf", "arial.ttf"):
            ruta = os.path.join(fuentes_win, nombre)
            if os.path.exists(ruta):
                QFontDatabase.addApplicationFont(ruta)
    carpeta = os.path.join(rutas.ASSETS, "fonts")
    if os.path.isdir(carpeta):
        for nombre in os.listdir(carpeta):
            if nombre.lower().endswith((".ttf", ".otf")):
                QFontDatabase.addApplicationFont(os.path.join(carpeta, nombre))
    disponibles = set(QFontDatabase.families())
    for candidata in ("Lora", "Georgia", "Cambria", "Times New Roman"):
        if candidata in disponibles:
            SERIF = candidata
            break
    return SERIF


def aplicar(app):
    """Se llama una vez al iniciar, desde main.py."""
    from PyQt6.QtGui import QFont, QPalette, QColor
    app.setStyle("Fusion")  # base moderna y uniforme en todas las versiones de Windows
    app.setFont(QFont(FUENTE, 10))
    serif = _cargar_serif()
    paleta = app.palette()
    paleta.setColor(QPalette.ColorRole.Window, QColor(FONDO))
    paleta.setColor(QPalette.ColorRole.Base, QColor(SUPERFICIE))
    paleta.setColor(QPalette.ColorRole.AlternateBase, QColor(ALTERNADA))
    paleta.setColor(QPalette.ColorRole.Highlight, QColor(SELECCION))
    paleta.setColor(QPalette.ColorRole.HighlightedText, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.Text, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.WindowText, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.ButtonText, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.ToolTipBase, QColor(TINTA))
    paleta.setColor(QPalette.ColorRole.ToolTipText, QColor("white"))
    app.setPalette(paleta)
    import rutas
    iconos = os.path.join(rutas.ASSETS, "iconos").replace("\\", "/")
    app.setStyleSheet(QSS.replace("__SERIF__", serif).replace("__ICONOS__", iconos))


# ==========================================
# COLORES POR ORIGEN DEL MOVIMIENTO (configurables por el usuario)
# Se guardan en QSettings: el usuario los cambia desde la carpeta -> "Colores".
# ==========================================
ORIGENES = ["Juzgado", "Actor/a", "Demandado/a", "Otros", "Interno"]
DESCRIPCION_ORIGEN = {
    "Juzgado": "Proveídos, resoluciones, cédulas y todo lo que viene del tribunal",
    "Actor/a": "Escritos y documentos de la parte actora",
    "Demandado/a": "Escritos y documentos de la parte demandada",
    "Otros": "Terceros, peritos, organismos, oficios",
    "Interno": "Notas y recordatorios del estudio (no forman parte del expediente judicial)",
}
ESTILO_ORIGEN_FABRICA = {
    "Juzgado":     {"fondo": "#ECE8F6", "texto": "#4B3F72", "negrita": True,  "cursiva": False},
    "Actor/a":     {"fondo": "#E3EEF7", "texto": "#2C4766", "negrita": False, "cursiva": False},
    "Demandado/a": {"fondo": "#F6EEE6", "texto": "#7A5A40", "negrita": False, "cursiva": False},
    "Otros":       {"fondo": "#F1F3F5", "texto": "#5E6B78", "negrita": False, "cursiva": False},
    "Interno":     {"fondo": "#FBF6DD", "texto": "#6B5A1E", "negrita": False, "cursiva": True},
}
# Tonos suaves para elegir (todos combinan con la paleta C)
TONOS_SUGERIDOS = [
    ("#E3EEF7", "#2C4766"), ("#D5E5F3", "#24405E"), ("#ECE8F6", "#4B3F72"), ("#F3E6EF", "#6E3B5C"),
    ("#F6EEE6", "#7A5A40"), ("#FBF1DC", "#8A6116"), ("#FBF6DD", "#6B5A1E"), ("#E7F1EA", "#3F6F52"),
    ("#E1F1F0", "#2F625E"), ("#F9E7E5", "#A3433C"), ("#F1F3F5", "#5E6B78"), ("#FFFFFF", "#2B3440"),
]


def _ajustes():
    from PyQt6.QtCore import QSettings
    return QSettings("IUSer", "Preferencias")


def estilo_origen(origen):
    origen = origen if origen in ESTILO_ORIGEN_FABRICA else "Otros"
    base = dict(ESTILO_ORIGEN_FABRICA[origen])
    s = _ajustes()
    for clave in base:
        valor = s.value(f"origen/{origen}/{clave}")
        if valor is not None:
            base[clave] = (str(valor).lower() == "true") if isinstance(base[clave], bool) else str(valor)
    return base


def guardar_estilo_origen(origen, estilo):
    s = _ajustes()
    for clave, valor in estilo.items():
        s.setValue(f"origen/{origen}/{clave}", valor)


def restablecer_estilos_origen():
    s = _ajustes()
    s.remove("origen")
