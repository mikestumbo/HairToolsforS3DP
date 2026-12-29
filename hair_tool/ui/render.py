import math
import random
from importlib import import_module

from ..grooming.models import (
    BUNCH_SPACING,
    GroomSettings,
    HairCurve,
)
from ..grooming.strip_rules import FRAME_UNITS, strip_window

QtCore = import_module("PySide6.QtCore")
QtGui = import_module("PySide6.QtGui")

# Fixed scale: the view always shows FRAME_UNITS hair units, so Length only
# makes hair taller and Thickness only makes it fatter.


def fixed_transform(width: int, height: int) -> tuple[float, float, float]:
    """Return (scale, offset_x, offset_y) with the root at bottom centre."""
    return min(width, height) / FRAME_UNITS, width * 0.5, height * 0.95


def draw_curves(
    painter: QtGui.QPainter,
    curves: list[HairCurve],
    width: int,
    height: int,
    color: QtGui.QColor,
    width_scale: float = 1.0,
) -> None:
    """Draw tapered strands; pen width follows each segment's thickness."""
    scale, offset_x, offset_y = fixed_transform(width, height)

    def to_screen(point) -> QtCore.QPointF:
        return QtCore.QPointF(
            offset_x + point.x * scale, offset_y - point.y * scale
        )

    for curve in curves:
        for index in range(len(curve.points) - 1):
            pen = QtGui.QPen(color)
            pen.setWidthF(
                max(0.6, curve.radii[index] * scale * width_scale)
            )
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(
                to_screen(curve.points[index]),
                to_screen(curve.points[index + 1]),
            )


# (width factor, gray): narrower passes are brighter, giving a round profile.
_PROFILE_PASSES = ((1.0, 70), (0.75, 130), (0.5, 195), (0.28, 255))


def render_alpha(
    curves: list[HairCurve],
    size: int = 512,
    flip: bool = False,
) -> QtGui.QImage:
    """Render strands as a brush alpha with a soft, rounded cross-section.

    Roots are drawn at the bottom; flip=True mirrors it so roots are on top.
    """
    image = QtGui.QImage(size, size, QtGui.QImage.Format.Format_RGB32)
    image.fill(QtGui.QColor("#000000"))
    drawable = [c for c in curves if len(c.points) >= 2]
    if not drawable:
        return image

    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    # Lighten keeps the brightest value where strands overlap.
    painter.setCompositionMode(
        QtGui.QPainter.CompositionMode.CompositionMode_Lighten
    )
    for width_factor, gray in _PROFILE_PASSES:
        draw_curves(
            painter,
            drawable,
            size,
            size,
            QtGui.QColor(gray, gray, gray),
            width_scale=width_factor,
        )
    painter.end()
    return image.mirrored(False, True) if flip else image


# Whole wave periods fit inside the strip window.
_STRIP_PERIODS = {"straight": 0, "wavy": 1, "curled": 3}
_STRIP_AMPLITUDE = {"straight": 0.0, "wavy": 0.6, "curled": 1.4}
_STRIP_STEPS = 96
# Share of the window faded at each end so overlapping stamps blend.
_STRIP_FADE = 0.3


def render_strip_alpha(
    settings: GroomSettings,
    size: int = 512,
) -> QtGui.QImage:
    """Render a strand strip to stamp along Painter's Path tool.

    Painter centres each stamp on a path point, so the strands fill only a
    window in the middle of the stamp (sized by Length) with soft ends. A
    short window starts the stroke close to the first point; Spacing must be
    smaller than the window for the stamps to join into one line. Taper does
    not apply to a strip.
    """
    scale = size / FRAME_UNITS
    window = strip_window(settings.length)
    top = size * (1.0 - window) * 0.5
    span = size * window
    strand_width = settings.thickness * scale
    count = settings.density
    spacing = min(strand_width * BUNCH_SPACING, size * 0.9 / count)
    centre = (count - 1) * 0.5
    periods = _STRIP_PERIODS[settings.curl]
    amplitude = _STRIP_AMPLITUDE[settings.curl] * spacing

    # Each strand: (x, wave amplitude, wave periods, phase, pen width).
    strands = [
        (size * 0.5 + (i - centre) * spacing, amplitude, periods,
         i * 0.73, strand_width)
        for i in range(count)
    ]
    reach = count * spacing * 0.5 + spacing
    for i in range(settings.flyaways):
        rng = random.Random(1000 + i)
        strands.append((
            size * 0.5 + rng.uniform(-reach, reach),
            spacing * rng.uniform(0.5, 1.5),
            rng.choice((1, 2)),
            rng.uniform(0.0, 2.0 * math.pi),
            settings.flyaway_base_thickness() * scale,
        ))

    image = QtGui.QImage(size, size, QtGui.QImage.Format.Format_RGB32)
    image.fill(QtGui.QColor("#000000"))
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setCompositionMode(
        QtGui.QPainter.CompositionMode.CompositionMode_Lighten
    )
    for width_factor, gray in _PROFILE_PASSES:
        pen = QtGui.QPen(QtGui.QColor(gray, gray, gray))
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        for x, wave, wave_periods, phase, width in strands:
            pen.setWidthF(max(0.6, width * width_factor))
            painter.setPen(pen)
            line = QtGui.QPolygonF([
                QtCore.QPointF(
                    x + wave * math.sin(
                        2.0 * math.pi * wave_periods * step / _STRIP_STEPS
                        + phase
                    ),
                    top + step * span / _STRIP_STEPS,
                )
                for step in range(_STRIP_STEPS + 1)
            ])
            painter.drawPolyline(line)

    # Fade both ends of the window to black; anything outside stays black.
    fade = QtGui.QLinearGradient(0.0, top, 0.0, top + span)
    fade.setColorAt(0.0, QtGui.QColor(0, 0, 0))
    fade.setColorAt(_STRIP_FADE, QtGui.QColor(255, 255, 255))
    fade.setColorAt(1.0 - _STRIP_FADE, QtGui.QColor(255, 255, 255))
    fade.setColorAt(1.0, QtGui.QColor(0, 0, 0))
    painter.setCompositionMode(
        QtGui.QPainter.CompositionMode.CompositionMode_Multiply
    )
    painter.fillRect(image.rect(), QtGui.QBrush(fade))
    painter.end()
    return image
