from dataclasses import dataclass, field

MAX_FLYAWAYS = 50
BUNCH_SPACING = 1.6
FLYAWAY_SPREAD_DEGREES = 35.0
MAX_FLYAWAY_START = 0.6

HAIR_COLOR_PRESETS = (
    ("Jet Black", "#0a0908"),
    ("Soft Black", "#1c1715"),
    ("Dark Brown", "#2b1b12"),
    ("Medium Brown", "#4a2f1d"),
    ("Light Brown", "#7a5230"),
    ("Auburn", "#6b2f1d"),
    ("Ginger", "#b5502a"),
    ("Strawberry Blonde", "#c98a5a"),
    ("Dark Blonde", "#a67c3a"),
    ("Golden Blonde", "#d4a85a"),
    ("Platinum Blonde", "#e6dcc2"),
    ("Silver Gray", "#a9a9a9"),
    ("White", "#f0f0f0"),
)


@dataclass(frozen=True)
class Point3:
    x: float
    y: float
    z: float


@dataclass
class GroomSettings:
    length: float = 20.0
    thickness: float = 1.0
    taper: float = 0.75
    density: int = 8
    curl: str = "straight"
    flyaways: int = 0
    flyaway_follow: bool = True
    flyaway_length: float = 20.0
    flyaway_thickness: float = 1.0
    flyaway_spread: float = FLYAWAY_SPREAD_DEGREES
    flyaway_taper: float = 0.75
    flyaway_start: float = 0.0
    flyaway_broken: float = 0.0
    flyaway_split: float = 0.0
    direction: Point3 = field(default_factory=lambda: Point3(0.0, 1.0, 0.0))

    def __post_init__(self) -> None:
        if self.length <= 0:
            raise ValueError("length must be greater than zero")
        if self.thickness <= 0:
            raise ValueError("thickness must be greater than zero")
        if not 0.0 <= self.taper <= 1.0:
            raise ValueError("taper must be between zero and one")
        if self.density < 1:
            raise ValueError("density must be at least one")
        if self.curl not in {"straight", "wavy", "curled"}:
            raise ValueError("curl must be straight, wavy, or curled")
        if not 0 <= self.flyaways <= MAX_FLYAWAYS:
            raise ValueError(f"flyaways must be 0 to {MAX_FLYAWAYS}")
        if self.flyaway_length <= 0:
            raise ValueError("flyaway_length must be greater than zero")
        if self.flyaway_thickness <= 0:
            raise ValueError("flyaway_thickness must be greater than zero")
        if not 0.0 <= self.flyaway_spread <= 90.0:
            raise ValueError("flyaway_spread must be 0 to 90 degrees")
        if not 0.0 <= self.flyaway_taper <= 1.0:
            raise ValueError("flyaway_taper must be between zero and one")
        if not 0.0 <= self.flyaway_start <= MAX_FLYAWAY_START:
            raise ValueError(
                f"flyaway_start must be 0 to {MAX_FLYAWAY_START}"
            )
        if not 0.0 <= self.flyaway_broken <= 1.0:
            raise ValueError("flyaway_broken must be between zero and one")
        if not 0.0 <= self.flyaway_split <= 1.0:
            raise ValueError("flyaway_split must be between zero and one")

    def flyaway_base_length(self) -> float:
        """Strand length while following the groom, else the custom length."""
        return self.length if self.flyaway_follow else self.flyaway_length

    def flyaway_base_thickness(self) -> float:
        """Strand thickness while following the groom, else the custom one."""
        if self.flyaway_follow:
            return self.thickness
        return self.flyaway_thickness

    def flyaway_base_taper(self) -> float:
        return self.taper if self.flyaway_follow else self.flyaway_taper

    def flyaway_base_start(self) -> float:
        """Furthest point up the strand (fraction) a flyaway may start."""
        return 0.0 if self.flyaway_follow else self.flyaway_start

    def flyaway_base_broken(self) -> float:
        """Share of flyaways that are snapped; none while following."""
        return 0.0 if self.flyaway_follow else self.flyaway_broken

    def flyaway_base_split(self) -> float:
        """Share of flyaways with forked tips; none while following."""
        return 0.0 if self.flyaway_follow else self.flyaway_split

    def flyaway_spread_degrees(self) -> float:
        if self.flyaway_follow:
            return FLYAWAY_SPREAD_DEGREES
        return self.flyaway_spread


@dataclass
class HairMaterial:
    """Surface look of the hair; shine, dryness and depth are 0 to 100."""

    color: str = "#3b2a1f"
    shine: int = 50
    dryness: int = 20
    height_depth: int = 40
    use_base_color: bool = True
    use_roughness: bool = True
    use_height: bool = True

    def __post_init__(self) -> None:
        for name in ("shine", "dryness", "height_depth"):
            if not 0 <= getattr(self, name) <= 100:
                raise ValueError(f"{name} must be 0 to 100")
        self.rgb()

    def rgb(self) -> tuple[float, float, float]:
        text = self.color.lstrip("#")
        if len(text) != 6:
            raise ValueError("color must be a #rrggbb hex string")
        return tuple(int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def roughness(self) -> float:
        """Glossy hair is low roughness; dryness pushes it back up."""
        value = 0.25 + 0.55 * (1.0 - self.shine / 100.0)
        value += 0.2 * self.dryness / 100.0
        return min(1.0, max(0.0, value))

    def height(self) -> float:
        return self.height_depth / 100.0


@dataclass
class HairCurve:
    name: str
    points: list[Point3]
    radii: list[float]


@dataclass
class GroomDocument:
    name: str = "Human Hair Groom"
    curves: list[HairCurve] = field(default_factory=list)
    settings: GroomSettings | None = None
