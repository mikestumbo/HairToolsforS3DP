from importlib import import_module

from ..grooming.models import GroomDocument
from .render import draw_curves

QtCore = import_module("PySide6.QtCore")
QtGui = import_module("PySide6.QtGui")
QtWidgets = import_module("PySide6.QtWidgets")


class GroomPreview(QtWidgets.QWidget):
    """Show an offline preview of freehand groom curves.

    The real 3D viewport adapter will replace this view once Painter exposes
    a public surface-hit and custom-render API.
    """

    def __init__(self) -> None:
        super().__init__()
        self.document = GroomDocument()
        self.strip: QtGui.QImage | None = None
        self.setMinimumHeight(220)
        self.setObjectName("GroomPreview")

    def set_document(self, document: GroomDocument) -> None:
        self.document = document
        self.update()

    def set_strip(self, image: QtGui.QImage | None) -> None:
        """Show a seamless strip alpha instead of the groom curves."""
        self.strip = image
        self.update()

    def paintEvent(self, _event: QtGui.QPaintEvent) -> None:
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QtGui.QColor("#202020"))

        if self.strip is not None:
            self._paint_strip(painter)
            return

        curves = [c for c in self.document.curves if len(c.points) >= 2]
        if not curves:
            painter.setPen(QtGui.QColor("#777777"))
            painter.drawText(
                self.rect(),
                QtCore.Qt.AlignmentFlag.AlignCenter,
                "No groom yet",
            )
            return

        draw_curves(
            painter,
            curves,
            self.width(),
            self.height(),
            QtGui.QColor("#d3c1a2"),
        )

    def _paint_strip(self, painter: QtGui.QPainter) -> None:
        # One stamp, centred; the hair fills a window in its middle.
        tile = min(self.width(), self.height())
        left = (self.width() - tile) // 2
        top = (self.height() - tile) // 2
        painter.drawImage(QtCore.QRect(left, top, tile, tile), self.strip)
