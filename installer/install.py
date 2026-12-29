import shutil
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
USER_PAINTER_ROOT = (
    Path.home()
    / "OneDrive"
    / "Documents"
    / "Adobe"
    / "Adobe Substance 3D Painter"
    / "python"
)
USER_PLUGIN_ROOT = USER_PAINTER_ROOT / "plugins"
USER_STARTUP_ROOT = USER_PAINTER_ROOT / "startup"
USER_MODULE_ROOT = USER_PAINTER_ROOT / "modules"


def install() -> Path:
    destination = USER_PLUGIN_ROOT
    source_package = PROJECT_ROOT / "hair_tool"
    source_entry = PROJECT_ROOT / "hair_tool_plugin.py"
    source_icons = PROJECT_ROOT / "icons"

    if not source_package.exists():
        raise FileNotFoundError(f"Plugin package missing: {source_package}")
    if not source_entry.exists():
        raise FileNotFoundError(f"Plugin entry missing: {source_entry}")

    destination.mkdir(parents=True, exist_ok=True)
    USER_STARTUP_ROOT.mkdir(parents=True, exist_ok=True)
    USER_MODULE_ROOT.mkdir(parents=True, exist_ok=True)

    old_optional_entry = destination / source_entry.name
    if old_optional_entry.exists():
        old_optional_entry.unlink()

    installed_entry = USER_STARTUP_ROOT / source_entry.name
    installed_package = USER_MODULE_ROOT / source_package.name
    installed_icons = destination / "icons"

    old_plugin_package = destination / source_package.name
    if old_plugin_package.exists():
        shutil.rmtree(old_plugin_package)

    shutil.copy2(source_entry, installed_entry)
    if installed_package.exists():
        shutil.rmtree(installed_package)
    shutil.copytree(
        source_package,
        installed_package,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    if source_icons.exists():
        if installed_icons.exists():
            shutil.rmtree(installed_icons)
        shutil.copytree(
            source_icons,
            installed_icons,
            ignore=shutil.ignore_patterns("*.pyc", "__pycache__"),
        )
    return destination


if __name__ == "__main__":
    try:
        installed = install()
        print(f"Installed HairToolforS3DP to {installed}")
    except (OSError, shutil.Error) as error:
        print(f"Installation failed: {error}", file=sys.stderr)
        raise
