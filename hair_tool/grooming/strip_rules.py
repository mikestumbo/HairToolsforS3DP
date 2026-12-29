"""Choosing Painter brush Spacing for the seamless strip stamp.

The strip's hair fills a window in the middle of the stamp. Painter builds a
stroke from overlapping stamps, and height shading shows ridges unless enough
stamps overlap each point.
"""

import math

# Hair units shown across the stamp; Length / FRAME_UNITS is the hair window.
FRAME_UNITS = 50.0
MIN_WINDOW = 0.04
# Painter's Spacing slider cannot go below this percent.
PAINTER_MIN_SPACING = 5
# Stamps that must overlap each point to keep edge ripples under about 3%,
# measured by simulating overlapping stamps at Spacing 5 to 10.
MIN_OVERLAP = 3.2


def strip_window(length: float) -> float:
    """Fraction of the stamp height that the strip's strands fill."""
    return min(1.0, max(MIN_WINDOW, length / FRAME_UNITS))


def max_spacing_percent(length: float) -> int:
    """Largest Painter Spacing (percent) that keeps the stroke smooth."""
    return int(strip_window(length) * 100 / MIN_OVERLAP + 1e-6)


def min_length() -> int:
    """Shortest Length that can still be smoothed at Painter's minimum."""
    needed = PAINTER_MIN_SPACING * MIN_OVERLAP * FRAME_UNITS / 100
    return math.ceil(needed - 1e-9)


def spacing_advice(length: float) -> tuple[str, bool]:
    """Return (message, achievable) for the given strip Length."""
    percent = round(strip_window(length) * 100)
    spacing = max_spacing_percent(length)
    if spacing < PAINTER_MIN_SPACING:
        return (
            f"Hair fills {percent}% of the stamp, too short for Painter's "
            f"minimum Spacing of {PAINTER_MIN_SPACING}. Raise Length to "
            f"{min_length()} or more to avoid ridges with Height on.",
            False,
        )
    if spacing == PAINTER_MIN_SPACING:
        limit = f"{PAINTER_MIN_SPACING} (Painter's minimum)"
    else:
        limit = f"{spacing} or lower"
    return (
        f"Hair fills {percent}% of the stamp. In Painter set the brush "
        f"Spacing to {limit}.",
        True,
    )
