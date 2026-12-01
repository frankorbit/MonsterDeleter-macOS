"""Small native vector effects, independent of system emoji fonts."""
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient
from PyQt6.QtWidgets import QWidget


class Poop(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize(42, 42)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self.width() / 64, self.height() / 64)
        shape = QPainterPath()
        shape.moveTo(12, 59)
        shape.cubicTo(0, 58, 2, 45, 14, 41)
        shape.cubicTo(5, 36, 12, 25, 23, 24)
        shape.cubicTo(17, 17, 33, 17, 30, 3)
        shape.cubicTo(48, 8, 47, 20, 42, 25)
        shape.cubicTo(56, 25, 60, 35, 51, 41)
        shape.cubicTo(64, 44, 65, 58, 53, 59)
        shape.closeSubpath()
        gradient = QLinearGradient(0, 3, 0, 60)
        gradient.setColorAt(0, QColor('#b97b48'))
        gradient.setColorAt(1, QColor('#784321'))
        p.setPen(QPen(QColor('#673719'), 1.5))
        p.setBrush(gradient)
        p.drawPath(shape)
        p.setPen(QPen(QColor('#673719'), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for y, left, right in [(25, 23, 42), (41, 14, 51)]:
            p.drawLine(left, y, right, y)
        p.setPen(Qt.PenStyle.NoPen)
        for x in (22, 38):
            p.setBrush(QColor('white'))
            p.drawEllipse(QRectF(x - 5, 32, 10, 12))
            p.setBrush(QColor('#251a15'))
            p.drawEllipse(QRectF(x - 2, 36, 4, 6))
        p.setPen(QPen(QColor('white'), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        smile = QPainterPath()
        smile.moveTo(23, 48)
        smile.quadTo(31, 55, 40, 48)
        p.drawPath(smile)
