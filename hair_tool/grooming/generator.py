import math
import random

from .models import (
    BUNCH_SPACING,
    GroomSettings,
    HairCurve,
    Point3,
)


_CURL_AMPLITUDE = {
    "straight": 0.0,
    "wavy": 0.18,
    "curled": 0.48,
}


def _normalize(point: Point3) -> Point3:
    magnitude = math.sqrt(point.x**2 + point.y**2 + point.z**2)
    if magnitude == 0:
        return Point3(0.0, 1.0, 0.0)
    return Point3(
        point.x / magnitude,
        point.y / magnitude,
        point.z / magnitude,
    )


def _side_vector(direction: Point3) -> Point3:
    side = Point3(direction.z, 0.0, -direction.x)
    if math.sqrt(side.x**2 + side.z**2) < 1e-6:
        return Point3(1.0, 0.0, 0.0)
    return side


def _curl_shape(curl: str, progress: float, phase: float) -> float:
    shape = math.sin(progress * math.pi * 2.0 + phase)
    if curl == "curled":
        shape *= math.sin(progress * math.pi)
    return shape


def generate_strand(
    origin: Point3,
    settings: GroomSettings,
    index: int = 0,
    segments: int = 12,
) -> HairCurve:
    if segments < 2:
        raise ValueError("segments must be at least two")

    direction = _normalize(settings.direction)
    side = _side_vector(direction)

    amplitude = _CURL_AMPLITUDE[settings.curl]
    phase = index * 0.73
    points: list[Point3] = []
    radii: list[float] = []

    for segment in range(segments):
        progress = segment / (segments - 1)
        curl_offset = _curl_shape(settings.curl, progress, phase)

        offset = amplitude * settings.length * curl_offset
        point = Point3(
            origin.x
            + direction.x * settings.length * progress
            + side.x * offset,
            origin.y
            + direction.y * settings.length * progress
            + side.y * offset,
            origin.z
            + direction.z * settings.length * progress
            + side.z * offset,
        )
        radius = settings.thickness * (1.0 - settings.taper * progress)

        points.append(point)
        radii.append(radius)

    return HairCurve(name=f"strand-{index}", points=points, radii=radii)


def generate_bunch(origin: Point3, settings: GroomSettings) -> list[HairCurve]:
    side = _side_vector(_normalize(settings.direction))
    spacing = settings.thickness * BUNCH_SPACING
    centre = (settings.density - 1) * 0.5

    curves = []
    for index in range(settings.density):
        offset = (index - centre) * spacing
        root = Point3(
            origin.x + side.x * offset,
            origin.y + side.y * offset,
            origin.z + side.z * offset,
        )
        curves.append(generate_strand(root, settings, index=index))
    return curves


_FLYAWAY_SEGMENTS = 10


def _flyaway_damage(
    settings: GroomSettings,
    index: int,
) -> tuple[float, float]:
    """Return (cut, kink): where the hair snaps and how sharply it bends.

    An undamaged hair is (1.0, 0.0). A separate generator decides this, so
    raising the broken share only breaks more hairs and never reshuffles
    the others.
    """
    rng = random.Random(5000 + index)
    roll = rng.random()
    cut = rng.uniform(0.3, 0.7)
    kink = rng.choice((-1.0, 1.0)) * rng.uniform(0.3, 0.8)
    if roll < settings.flyaway_base_broken():
        return cut, kink
    return 1.0, 0.0


def generate_flyaway(
    origin: Point3,
    settings: GroomSettings,
    index: int,
) -> HairCurve:
    """Stray strand that leaves the bunch at an angle with a gentle bend.

    While following the groom it matches the strands' thickness and taper and
    starts at the root. Each index seeds its own generator, so raising the
    flyaway count keeps the existing strays unchanged.
    """
    rng = random.Random(1000 + index)
    direction = _normalize(settings.direction)
    side = _side_vector(direction)

    spacing = settings.thickness * BUNCH_SPACING
    half_width = (settings.density * 0.5 + 0.5) * spacing
    start = rng.random() * settings.flyaway_base_start() * settings.length
    offset = rng.uniform(-half_width, half_width)
    angle = math.radians(settings.flyaway_spread_degrees()) * rng.uniform(
        -1.0, 1.0
    )
    bend = rng.uniform(-0.35, 0.35)
    length = settings.flyaway_base_length() * rng.uniform(0.8, 1.2)

    heading = (
        direction.x * math.cos(angle) + side.x * math.sin(angle),
        direction.y * math.cos(angle) + side.y * math.sin(angle),
        direction.z * math.cos(angle) + side.z * math.sin(angle),
    )
    bend_axis = (
        -direction.x * math.sin(angle) + side.x * math.cos(angle),
        -direction.y * math.sin(angle) + side.y * math.cos(angle),
        -direction.z * math.sin(angle) + side.z * math.cos(angle),
    )

    points: list[Point3] = []
    radii: list[float] = []
    thickness = settings.flyaway_base_thickness()
    taper = settings.flyaway_base_taper()
    cut, kink = _flyaway_damage(settings, index)
    for segment in range(_FLYAWAY_SEGMENTS):
        # A snapped hair stops at `cut` along its full length, so its taper
        # is cut off too and it ends in a blunt stub.
        progress = segment / (_FLYAWAY_SEGMENTS - 1) * cut
        along = length * progress
        sideways = bend * length * progress**2
        sideways += kink * length * max(0.0, progress - cut * 0.6)
        points.append(
            Point3(
                origin.x + direction.x * start + side.x * offset
                + heading[0] * along + bend_axis[0] * sideways,
                origin.y + direction.y * start + side.y * offset
                + heading[1] * along + bend_axis[1] * sideways,
                origin.z + direction.z * start + side.z * offset
                + heading[2] * along + bend_axis[2] * sideways,
            )
        )
        radii.append(thickness * (1.0 - taper * progress))

    return HairCurve(name=f"flyaway-{index}", points=points, radii=radii)


# Where along a split hair (fraction of its points) the tip forks.
_SPLIT_POINT = 0.7
_FORK_POINTS = 6


def _cross(a: Point3, b: Point3) -> Point3:
    return Point3(
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x,
    )


def generate_flyaway_forks(
    settings: GroomSettings,
    index: int,
    main: HairCurve,
) -> list[HairCurve]:
    """Split-end branches for one flyaway: one or two finer tips that diverge.

    Snapped hairs never split. A separate generator picks which hairs split,
    so raising the share only splits more hairs.
    """
    rng = random.Random(9000 + index)
    roll = rng.random()
    fork_count = rng.choice((1, 2))
    angle = math.radians(rng.uniform(10.0, 22.0))
    flip = rng.choice((-1.0, 1.0))
    if roll >= settings.flyaway_base_split():
        return []
    if _flyaway_damage(settings, index)[0] < 1.0:
        return []

    direction = _normalize(settings.direction)
    plane_normal = _cross(direction, _side_vector(direction))
    branch = round(_SPLIT_POINT * (len(main.points) - 1))
    before, after = main.points[branch - 1], main.points[branch + 1]
    tangent = _normalize(
        Point3(after.x - before.x, after.y - before.y, after.z - before.z)
    )
    perpendicular = _normalize(_cross(plane_normal, tangent))
    start = main.points[branch]
    tip = main.points[-1]
    fork_length = math.dist(
        (start.x, start.y, start.z), (tip.x, tip.y, tip.z)
    )
    angles = [flip * angle] if fork_count == 1 else [angle, -angle]

    forks = []
    for number, fork_angle in enumerate(angles, start=1):
        cos, sin = math.cos(fork_angle), math.sin(fork_angle)
        heading = Point3(
            cos * tangent.x + sin * perpendicular.x,
            cos * tangent.y + sin * perpendicular.y,
            cos * tangent.z + sin * perpendicular.z,
        )
        width = main.radii[branch] * 0.8
        points, radii = [], []
        for step in range(_FORK_POINTS):
            progress = step / (_FORK_POINTS - 1)
            points.append(
                Point3(
                    start.x + heading.x * fork_length * progress,
                    start.y + heading.y * fork_length * progress,
                    start.z + heading.z * fork_length * progress,
                )
            )
            radii.append(width * (1.0 - 0.85 * progress))
        forks.append(
            HairCurve(
                name=f"flyaway-{index}-split-{number}",
                points=points,
                radii=radii,
            )
        )
    return forks


def generate_groom(origin: Point3, settings: GroomSettings) -> list[HairCurve]:
    """Main bunch plus the requested flyaways, with any split-end forks."""
    curves = generate_bunch(origin, settings)
    for index in range(settings.flyaways):
        flyaway = generate_flyaway(origin, settings, index)
        curves.append(flyaway)
        curves.extend(generate_flyaway_forks(settings, index, flyaway))
    return curves
