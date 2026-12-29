"""Discovery entry module for the Hair Tool plugin."""

import sys
from pathlib import Path

_PLUGIN_DIR = Path(__file__).resolve().parent
_MODULE_DIR = _PLUGIN_DIR.parent / "modules"

for search_dir in (_MODULE_DIR, _PLUGIN_DIR):
    search_path = str(search_dir)
    if search_path not in sys.path:
        sys.path.insert(0, search_path)


def _load_plugin_module():
    """Load the package implementation only after Painter has initialized."""
    from hair_tool import plugin

    return plugin


def start_plugin() -> None:
    """Start the Hair Tool plugin."""
    _load_plugin_module().start_plugin()


def close_plugin() -> None:
    """Close the Hair Tool plugin."""
    _load_plugin_module().close_plugin()
