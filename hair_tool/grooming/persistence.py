import json
from pathlib import Path

from .models import GroomDocument, HairCurve, Point3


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
    return GroomDocument(name=data["name"], curves=curves)
