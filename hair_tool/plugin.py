# pyright: reportMissingImports=false

"""Substance 3D Painter entry point for the Hair Tool plugin."""


class PluginState:
    """Own objects whose lifetime is managed by the plugin lifecycle."""

    def __init__(self) -> None:
        self.panel = None
        self.dock_widget = None


_state = PluginState()


def start_plugin() -> None:
    """Start the plugin and add its dock-native control panel."""
    from pathlib import Path

    from importlib import import_module

    QtGui = import_module("PySide6.QtGui")
    ui = import_module("substance_painter.ui")

    from .ui.dock import HairToolDock

    panel = HairToolDock()
    panel.setObjectName("HumanHairToolDock")
    panel.setWindowTitle("Human Hair Tool")

    plugin_dir = Path(__file__).resolve().parent
    painter_root = plugin_dir.parent.parent
    icon_candidates = (
        painter_root / "plugins" / "icons" / "hair_logo_32.png",
        plugin_dir.parent / "icons" / "hair_logo_32.png",
        plugin_dir / "icons" / "hair_logo_32.png",
    )
    icon_path = next(
        (candidate for candidate in icon_candidates if candidate.exists()),
        None,
    )
    if icon_path is not None:
        icon = QtGui.QIcon(str(icon_path))
        panel.setWindowIcon(icon)

    # Painter gets a raw pointer only; Python must keep the panel alive.
    _state.panel = panel
    _state.dock_widget = ui.add_dock_widget(panel)
    print("[Human Hair Tool] Plugin started.")


def close_plugin() -> None:
    """Close the plugin and release the dock widget."""
    from importlib import import_module

    ui = import_module("substance_painter.ui")

    if _state.panel is not None:
        ui.delete_ui_element(_state.panel)
        _state.panel = None
    _state.dock_widget = None
