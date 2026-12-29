# Human Hair Tool for Substance 3D Painter

Version 1.0.0

Human Hair Tool is a Python plugin for Adobe Substance 3D Painter that builds
hair stamps, flyaway variants and ready-to-paint hair layers.

## Features

- Tapered-lock and seamless-strip hair stamps
- Straight, wavy and curled styles
- Flyaways, split ends and broken hairs
- Hair color presets
- Shine, dryness and height controls
- Category presets
- Brush alpha export
- Painter fill-layer creation
- Save/load groom files
- Reset Groom
- In-dock About panel with version and license information

## Requirements

- Adobe Substance 3D Painter 12.2 or newer
- Windows
- PySide6, supplied by Substance 3D Painter

## Install

Run the local installer from the workspace:

```powershell
.venv\Scripts\python.exe installer\install.py
```

Restart Substance 3D Painter after installing.

## Test

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover grooming, flyaways, category presets, split ends, broken hairs,
strip spacing rules and tool identity.

## Author

Mike Stumbo

## License

MIT License. See [LICENSE](LICENSE).
