"""
Identidad visual de IUSer — Paleta C: celeste y gris perla.

TODO el aspecto del programa sale de acá. Para cambiar un color, se cambia una sola vez.
En las ventanas no se escriben colores: se marca el "rol" del control, por ejemplo

    estilos.variante(boton, "primario")      # azul lleno: la acción principal de la pantalla
    estilos.variante(boton, "suave")         # celeste: acciones secundarias destacadas
    estilos.variante(boton, "exito" | "peligro" | "alerta")
    estilos.variante(boton, "enlace")        # botón plano tipo link (accesos web)
    estilos.variante(boton, "icono")         # botoncito cuadrado de las filas
    estilos.rol(label, "titulo" | "subtitulo" | "seccion")
    marco.setObjectName("tarjeta")           # recuadro blanco con borde suave
"""

# ==========================================
# PALETA
# ==========================================
FONDO = "#FAFAF8"           # gris perla: fondo general
SUPERFICIE = "#FFFFFF"      # tarjetas, tablas, editores
CELESTE_SUAVE = "#E3EEF7"   # panel lateral, hover, pestañas
CELESTE = "#A9C7E3"         # bordes de foco, detalles
CELESTE_MEDIO = "#7FA8CF"   # foco de campos
AZUL = "#3E5F82"            # acción principal
AZUL_OSCURO = "#2C4766"     # títulos, hover del primario
ARENA = "#E8D5C4"           # acento cálido
ARENA_SUAVE = "#F6EEE6"     # notas tipo post-it
ARENA_TEXTO = "#7A5A40"

TEXTO = "#2B3440"
TEXTO_SUAVE = "#6B7785"
TEXTO_DESHABILITADO = "#A3ACB6"
BORDE = "#E2E6EB"
BORDE_FUERTE = "#CDD5DE"
CABECERA = "#F3F6F9"        # encabezados de tablas
ALTERNADA = "#F7FAFC"       # filas alternadas
SELECCION = "#D5E5F3"
HOVER_FILA = "#EEF4FA"

EXITO_FONDO, EXITO_TEXTO, EXITO_BORDE = "#E7F1EA", "#3F6F52", "#C9DFCF"
PELIGRO_FONDO, PELIGRO_TEXTO, PELIGRO_BORDE = "#F9E7E5", "#A3433C", "#EDC9C4"
ALERTA_FONDO, ALERTA_TEXTO, ALERTA_BORDE = "#FBF1DC", "#8A6116", "#EEDDB5"

# Agenda: tareas cumplidas en verde muy clarito, tono crema
CUMPLIDA_FONDO, CUMPLIDA_TEXTO = "#EEF3E6", "#7C8B74"
# Agenda: días con tareas pendientes en el calendario
DIA_CON_TAREAS = "#F3DFC9"
# Movimiento resaltado en la carpeta
RESALTADO_FONDO, RESALTADO_TEXTO = "#FBF1DC", "#8A4B16"

FUENTE = "Segoe UI"


# ==========================================
# HOJA DE ESTILOS GLOBAL
# ==========================================
QSS = f"""
/* La fuente se define con app.setFont() para no pisar los tamaños de títulos hechos con setFont() */
QWidget {{ color: {TEXTO}; }}
QMainWindow, QDialog {{ background-color: {FONDO}; }}
QWidget#fondo {{ background-color: {FONDO}; }}
QLabel {{ background: transparent; }}
QLabel[rol="titulo"] {{ font-size: 13pt; font-weight: 600; color: {AZUL_OSCURO}; }}
QLabel[rol="subtitulo"] {{ color: {TEXTO_SUAVE}; }}
QLabel[rol="seccion"] {{ font-size: 8pt; font-weight: 700; color: {TEXTO_SUAVE}; }}
QLabel[rol="ayuda"] {{ font-size: 9pt; color: {TEXTO_SUAVE}; }}

QFrame#tarjeta {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE};
    border-radius: 10px;
}}
QFrame#panelLateral {{
    background-color: {CELESTE_SUAVE};
    border-radius: 12px;
}}
QFrame#separador {{ background-color: {CELESTE}; max-height: 1px; border: none; }}

/* ---------- Menú ---------- */
QMenuBar {{
    background-color: {SUPERFICIE};
    border-bottom: 1px solid {BORDE};
    padding: 2px 6px;
}}
QMenuBar::item {{ background: transparent; padding: 6px 12px; border-radius: 6px; color: {AZUL_OSCURO}; }}
QMenuBar::item:selected {{ background-color: {CELESTE_SUAVE}; }}
QMenu {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE};
    padding: 4px;
}}
QMenu::item {{ padding: 7px 24px 7px 14px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {CELESTE_SUAVE}; color: {AZUL_OSCURO}; }}
QMenu::item:disabled {{ color: {TEXTO_DESHABILITADO}; }}
QMenu::separator {{ height: 1px; background: {BORDE}; margin: 4px 8px; }}

/* ---------- Botones ---------- */
QPushButton {{
    background-color: {SUPERFICIE};
    color: {AZUL};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}}
QPushButton:hover {{ background-color: {CELESTE_SUAVE}; border-color: {CELESTE}; }}
QPushButton:pressed {{ background-color: {SELECCION}; }}
QPushButton:focus {{ border-color: {CELESTE_MEDIO}; }}
QPushButton:disabled {{ color: {TEXTO_DESHABILITADO}; background-color: #F2F4F6; border-color: {BORDE}; }}

QPushButton[variante="primario"] {{ background-color: {AZUL}; color: white; border: 1px solid {AZUL}; }}
QPushButton[variante="primario"]:hover {{ background-color: {AZUL_OSCURO}; border-color: {AZUL_OSCURO}; }}
QPushButton[variante="primario"]:disabled {{ background-color: {CELESTE}; border-color: {CELESTE}; color: white; }}

QPushButton[variante="suave"] {{ background-color: {CELESTE_SUAVE}; color: {AZUL_OSCURO}; border: 1px solid {CELESTE_SUAVE}; }}
QPushButton[variante="suave"]:hover {{ background-color: {SELECCION}; border-color: {CELESTE}; }}

QPushButton[variante="exito"] {{ background-color: {EXITO_FONDO}; color: {EXITO_TEXTO}; border: 1px solid {EXITO_BORDE}; }}
QPushButton[variante="exito"]:hover {{ border-color: {EXITO_TEXTO}; }}
QPushButton[variante="peligro"] {{ background-color: {PELIGRO_FONDO}; color: {PELIGRO_TEXTO}; border: 1px solid {PELIGRO_BORDE}; }}
QPushButton[variante="peligro"]:hover {{ border-color: {PELIGRO_TEXTO}; }}
QPushButton[variante="alerta"] {{ background-color: {ALERTA_FONDO}; color: {ALERTA_TEXTO}; border: 1px solid {ALERTA_BORDE}; }}
QPushButton[variante="alerta"]:hover {{ border-color: {ALERTA_TEXTO}; }}
QPushButton[variante="acento"] {{ background-color: {ARENA}; color: {ARENA_TEXTO}; border: 1px solid {ARENA}; }}

QPushButton[variante="enlace"] {{
    background: transparent; border: none; text-align: left;
    color: {AZUL_OSCURO}; padding: 6px 8px; font-weight: 500;
}}
QPushButton[variante="enlace"]:hover {{ background-color: {SUPERFICIE}; }}
QPushButton[variante="tile"] {{
    background-color: {SUPERFICIE}; color: {AZUL_OSCURO}; border: 1px solid {CELESTE};
    font-size: 9pt; padding: 6px;
}}
QPushButton[variante="tile"]:hover {{ background-color: {SELECCION}; }}
QPushButton[variante="icono"] {{ padding: 0px; border-radius: 5px; font-weight: 400; }}
QPushButton[variante="icono"][tono="peligro"] {{ background-color: {PELIGRO_FONDO}; border-color: {PELIGRO_BORDE}; }}

/* ---------- Campos ---------- */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox {{
    background-color: {SUPERFICIE};
    border: 1px solid {BORDE_FUERTE};
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: {SELECCION};
    selection-color: {TEXTO};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
QDateEdit:focus, QTimeEdit:focus, QSpinBox:focus {{ border: 1px solid {CELESTE_MEDIO}; }}
QLineEdit[rol="buscador"] {{ padding: 7px 12px; background-color: {SUPERFICIE}; font-size: 11pt; }}
QComboBox QAbstractItemView {{
    background-color: {SUPERFICIE}; border: 1px solid {BORDE};
    selection-background-color: {CELESTE_SUAVE}; selection-color: {AZUL_OSCURO};
}}
QCheckBox {{ spacing: 8px; background: transparent; }}

/* ---------- Listas y grillas ---------- */
QTreeWidget, QTreeView, QListWidget, QListView, QTableWidget, QTableView {{
    background-color: {SUPERFICIE};
    alternate-background-color: {ALTERNADA};
    border: 1px solid {BORDE};
    border-radius: 8px;
    outline: 0;
}}
QTreeView::item, QListView::item {{ padding: 4px 4px; min-height: 24px; }}
QTreeView::item:hover, QListView::item:hover {{ background-color: {HOVER_FILA}; }}
QTreeView::item:selected, QListView::item:selected {{ background-color: {SELECCION}; color: {TEXTO}; }}
QListWidget#postit {{
    background-color: {ARENA_SUAVE}; border: 1px solid {ARENA}; border-radius: 8px; font-size: 9pt;
}}
QHeaderView {{ background-color: {CABECERA}; border: none; }}
QHeaderView::section {{
    background-color: {CABECERA};
    color: {TEXTO_SUAVE};
    border: none;
    border-bottom: 1px solid {BORDE};
    border-right: 1px solid {BORDE};
    padding: 6px 8px;
    font-weight: 600;
    font-size: 9pt;
}}

/* ---------- Pestañas ---------- */
QTabWidget::pane {{
    border: 1px solid {BORDE};
    background-color: {SUPERFICIE};
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {TEXTO_SUAVE};
    padding: 8px 18px;
    margin-right: 2px;
    border: 1px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background-color: {SUPERFICIE};
    color: {AZUL_OSCURO};
    border: 1px solid {BORDE};
    border-top: 3px solid {AZUL};
    border-bottom-color: {SUPERFICIE};
}}
QTabBar::tab:hover:!selected {{ background-color: {CELESTE_SUAVE}; color: {AZUL}; }}

/* ---------- Calendario ---------- */
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background-color: {SUPERFICIE}; border: none; }}
QCalendarWidget QToolButton {{
    color: {AZUL_OSCURO}; background: transparent; border: none;
    font-size: 11pt; font-weight: 600; padding: 4px 10px; border-radius: 6px;
}}
QCalendarWidget QToolButton:hover {{ background-color: {CELESTE_SUAVE}; }}
QCalendarWidget QSpinBox {{ border: none; background: transparent; color: {AZUL_OSCURO}; font-weight: 600; }}
QCalendarWidget QAbstractItemView {{
    background-color: {SUPERFICIE};
    selection-background-color: {AZUL};
    selection-color: white;
    font-size: 9pt;
    border: none;
    outline: 0;
}}
QCalendarWidget QAbstractItemView:disabled {{ color: {TEXTO_DESHABILITADO}; }}

/* ---------- Varios ---------- */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDE_FUERTE}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {CELESTE_MEDIO}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDE_FUERTE}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background-color: {AZUL_OSCURO}; color: white; border: none;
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


def rol(widget, nombre):
    widget.setProperty("rol", nombre)
    _repulir(widget)
    return widget


def aplicar(app):
    """Se llama una vez al iniciar, desde main.py."""
    from PyQt6.QtGui import QFont, QPalette, QColor
    app.setStyle("Fusion")  # base moderna y uniforme en todas las versiones de Windows
    app.setFont(QFont(FUENTE, 10))
    paleta = app.palette()
    paleta.setColor(QPalette.ColorRole.Window, QColor(FONDO))
    paleta.setColor(QPalette.ColorRole.Base, QColor(SUPERFICIE))
    paleta.setColor(QPalette.ColorRole.AlternateBase, QColor(ALTERNADA))
    paleta.setColor(QPalette.ColorRole.Highlight, QColor(SELECCION))
    paleta.setColor(QPalette.ColorRole.HighlightedText, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.Text, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.WindowText, QColor(TEXTO))
    paleta.setColor(QPalette.ColorRole.ButtonText, QColor(AZUL))
    paleta.setColor(QPalette.ColorRole.ToolTipBase, QColor(AZUL_OSCURO))
    paleta.setColor(QPalette.ColorRole.ToolTipText, QColor("white"))
    app.setPalette(paleta)
    app.setStyleSheet(QSS)
