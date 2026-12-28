"""Componentes visuales reutilizables de IUSer."""
from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QLabel, QCalendarWidget,
                             QGraphicsDropShadowEffect, QWidget)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QTextCharFormat

import estilos


class CalendarioAnilladoWidget(QFrame):
    """Calendario con anillado dibujado arriba, como una agenda de escritorio."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setObjectName("tarjeta")

        sombra = QGraphicsDropShadowEffect(self)
        sombra.setBlurRadius(12)
        sombra.setXOffset(0)
        sombra.setYOffset(2)
        sombra.setColor(QColor(28, 36, 48, 28))
        self.setGraphicsEffect(sombra)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 22, 6, 6)
        layout.setSpacing(0)

        self.calendar = QCalendarWidget(self)
        self.calendar.setGridVisible(False)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        formato_dias = QTextCharFormat()
        formato_dias.setForeground(QColor(estilos.TEXTO_SUAVE))
        formato_dias.setFontWeight(QFont.Weight.DemiBold)
        self.calendar.setHeaderTextFormat(formato_dias)
        layout.addWidget(self.calendar)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(estilos.BORDE_FUERTE), 1.2))
        for x in range(18, self.width() - 15, 22):
            painter.setBrush(QColor(estilos.LAVADO))
            painter.drawRoundedRect(x, 2, 6, 18, 3, 3)
            painter.setBrush(QColor(estilos.TINTA))
            painter.drawEllipse(x + 1, 14, 4, 4)


def etiqueta_estado(estado):
    """Píldora con el estado del expediente (En trámite, Audiencia, Vence plazo...)."""
    fondo, texto, borde = estilos.color_estado(estado)
    lbl = QLabel(estado or "En trámite")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(f"background-color: {fondo}; color: {texto}; border: 1px solid {borde};"
                      f"border-radius: 12px; padding: 0px 12px; font-size: 9pt;")
    lbl.setFixedHeight(24)
    return lbl


class Tarjeta(QFrame):
    """Recuadro blanco con borde fino. Si es clickeable emite `clic`."""
    clic = pyqtSignal()

    def __init__(self, clickeable=False, acento=False, parent=None):
        super().__init__(parent)
        self.setObjectName("tarjeta")
        if acento:
            self.setProperty("tono", "acento")
        if clickeable:
            self.setProperty("clickeable", "true")
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clickeable = clickeable

    def mouseReleaseEvent(self, e):
        if self._clickeable and e.button() == Qt.MouseButton.LeftButton:
            self.clic.emit()
        super().mouseReleaseEvent(e)


def separador():
    linea = QFrame()
    linea.setObjectName("separador")
    linea.setFixedHeight(1)
    return linea
