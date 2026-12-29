import time
from importlib import import_module
from pathlib import Path

from ..grooming.models import HairMaterial

QtGui = import_module("PySide6.QtGui")

# Painter's user python folder, three levels above modules/hair_tool/ui.
_ALPHA_DIR = Path(__file__).resolve().parents[3] / "hair_tool_alphas"


def send_alpha_to_painter(image: QtGui.QImage, name: str) -> str:
    """Save the alpha as a PNG and import it into Painter's session shelf.

    Returns the imported resource name. Raises RuntimeError on failure.
    """
    resource = import_module("substance_painter.resource")

    _ALPHA_DIR.mkdir(parents=True, exist_ok=True)
    unique_name = f"{name} {time.strftime('%H%M%S')}"
    path = _ALPHA_DIR / f"{unique_name}.png"
    if not image.save(str(path), "PNG"):
        raise RuntimeError(f"Could not write alpha image to {path}")

    imported = resource.import_session_resource(
        str(path), resource.Usage.ALPHA, unique_name, "Human Hair Tool"
    )
    resource.show_resources_in_ui([imported])
    return unique_name


# Channel labels with ChannelType names to try; the project's shading model
# decides which of the aliases exists in the stack.
_CHANNEL_CANDIDATES = {
    "Base Color": ("BaseColor",),
    "Roughness": ("Roughness", "SpecularRoughness"),
    "Height": ("Height",),
}


def _resolve_channel(textureset, stack, names):
    for name in names:
        channel = getattr(textureset.ChannelType, name, None)
        if channel is not None and stack.has_channel(channel):
            return channel
    return None


def create_hair_layer(material: HairMaterial, name: str) -> tuple[list, list]:
    """Add a fill layer with a black mask and the hair material channels.

    Paint the mask with the hair alpha to reveal the hair. Returns
    (applied channel labels, skipped channel labels). Raises RuntimeError
    when no project is open or no selected channel exists in the stack.
    """
    layerstack = import_module("substance_painter.layerstack")
    project = import_module("substance_painter.project")
    textureset = import_module("substance_painter.textureset")
    colormanagement = import_module("substance_painter.colormanagement")
    Color = colormanagement.Color

    if not (project.is_open() and project.is_in_edition_state()):
        raise RuntimeError("open a project first")

    red, green, blue = material.rgb()
    rough = material.roughness()
    height = material.height()
    requested = {
        "Base Color": (material.use_base_color, Color(red, green, blue)),
        "Roughness": (material.use_roughness, Color(rough, rough, rough)),
        "Height": (material.use_height, Color(height, height, height)),
    }

    stack = textureset.get_active_stack()
    resolved: dict = {}
    skipped: list = []
    for label, (enabled, color) in requested.items():
        if not enabled:
            continue
        channel = _resolve_channel(
            textureset, stack, _CHANNEL_CANDIDATES[label]
        )
        if channel is None:
            skipped.append(label)
        else:
            resolved[label] = (channel, color)
    if not resolved:
        raise RuntimeError(
            "none of the selected channels exist in this project"
        )

    fill = layerstack.insert_fill(
        layerstack.InsertPosition.from_textureset_stack(stack)
    )
    fill.set_name(name)
    fill.active_channels = {channel for channel, _color in resolved.values()}
    for channel, color in resolved.values():
        fill.set_source(channel, color)
    if "Height" in resolved:
        # Add, so the strands raise the surface whatever the height below is.
        fill.set_blending_mode(
            layerstack.BlendingMode.LinearDodge, resolved["Height"][0]
        )
    fill.add_mask(layerstack.MaskBackground.Black)
    layerstack.set_selected_nodes([fill])
    return list(resolved), skipped
