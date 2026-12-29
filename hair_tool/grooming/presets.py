"""Starting groom settings for each hair category.

Choosing a category fills in Length, Thickness, Taper, Density and Style; the
artist can then adjust anything. Scalp matches the plain defaults.
"""

from dataclasses import dataclass

from .models import GroomSettings


@dataclass(frozen=True)
class CategoryPreset:
    name: str
    length: float
    thickness: float
    taper: float
    density: int
    curl: str

    def to_settings(self) -> GroomSettings:
        return GroomSettings(
            length=self.length,
            thickness=self.thickness,
            taper=self.taper,
            density=self.density,
            curl=self.curl,
        )


_DEFAULTS = GroomSettings()

CATEGORY_PRESETS = (
    CategoryPreset(
        "Scalp",
        _DEFAULTS.length,
        _DEFAULTS.thickness,
        _DEFAULTS.taper,
        _DEFAULTS.density,
        _DEFAULTS.curl,
    ),
    # A single long, fine strand for drawing individual flyaways.
    CategoryPreset("Flyaway", 30.0, 0.35, 0.9, 1, "wavy"),
    CategoryPreset("Facial Hair", 12.0, 1.2, 0.5, 10, "wavy"),
    CategoryPreset("Eyebrow", 8.0, 0.5, 0.6, 12, "straight"),
    CategoryPreset("Eyelash", 10.0, 0.35, 0.8, 6, "wavy"),
)
