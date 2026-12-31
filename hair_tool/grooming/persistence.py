import json
from pathlib import Path

from .models import GroomDocument, GroomSettings, HairCurve, Point3


def _settings_to_dict(settings: GroomSettings | None) -> dict | None:
    if settings is None:
        return None
    return {
        "length": settings.length,
        "thickness": settings.thickness,
        "taper": settings.taper,
        "density": settings.density,
        "curl": settings.curl,
        "flyaways": settings.flyaways,
        "flyaway_follow": settings.flyaway_follow,
        "flyaway_length": settings.flyaway_length,
        "flyaway_thickness": settings.flyaway_thickness,
        "flyaway_spread": settings.flyaway_spread,
        "flyaway_taper": settings.flyaway_taper,
        "flyaway_start": settings.flyaway_start,
        "flyaway_broken": settings.flyaway_broken,
        "flyaway_split": settings.flyaway_split,
        "direction": {
            "x": settings.direction.x,
            "y": settings.direction.y,
            "z": settings.direction.z,
        },
    }


def _dict_to_settings(data: dict | None) -> GroomSettings | None:
    if data is None:
        return None
    return GroomSettings(
        length=data["length"],
        thickness=data["thickness"],
        taper=data["taper"],
        density=data["density"],
        curl=data["curl"],
        flyaways=data["flyaways"],
        flyaway_follow=data["flyaway_follow"],
        flyaway_length=data["flyaway_length"],
        flyaway_thickness=data["flyaway_thickness"],
        flyaway_spread=data["flyaway_spread"],
        flyaway_taper=data["flyaway_taper"],
        flyaway_start=data["flyaway_start"],
        flyaway_broken=data["flyaway_broken"],
        flyaway_split=data["flyaway_split"],
        direction=Point3(
            data["direction"]["x"],
            data["direction"]["y"],
            data["direction"]["z"],
        ),
    )


def save_groom(document: GroomDocument, path: str | Path) -> None:
    data = {
        "name": document.name,
        "curves": [
            {
                "name": curve.name,
                "points": [
                    {"x": point.x, "y": point.y, "z": point.z}
                    for point in curve.points
                ],
                "radii": curve.radii,
            }
            for curve in document.curves
        ],
        "settings": _settings_to_dict(document.settings),
    }
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_groom(path: str | Path) -> GroomDocument:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    curves = []
    for curve_data in data["curves"]:
        points = [
            Point3(point["x"], point["y"], point["z"])
            for point in curve_data["points"]
        ]
        curves.append(
            HairCurve(
                name=curve_data["name"],
                points=points,
                radii=curve_data["radii"],
            )
        )
    return GroomDocument(
        name=data["name"],
        curves=curves,
        settings=_dict_to_settings(data.get("settings")),
    )
