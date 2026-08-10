# Pixel Palette

Pixel Palette is a small Windows desktop app that replaces a selected color family in an image. Click any pixel to sample its color, choose a destination color, tune the matching threshold, and export the result.

## Features

- Pick the source color directly from the image or with a color dialog.
- Adjustable RGB-distance threshold and soft edge feathering.
- **Preserve shading** rotates the selected color family toward the target hue while retaining highlights and shadows.
- **Solid color** maps all matching pixels to one exact target color.
- Live before/after preview with a full-resolution processing pipeline.
- Preserves transparency, ICC profile, and DPI metadata when the selected output format supports them.
- Lossless PNG and TIFF export; maximum-quality JPEG export is also available.

> PNG or TIFF is recommended when absolutely no additional compression loss is acceptable. JPEG is inherently lossy even at its maximum quality setting.

## Run from source

Requires Python 3.10 or newer.

```powershell
python -m pip install -r requirements.txt
python main.py
```

On Windows, you can also double-click `run_app.bat`.

## Build a standalone Windows EXE

Open PowerShell in the project directory and run:

```powershell
.\build_windows.ps1
```

The standalone executable will be created at `dist\PixelPalette.exe`. Users of the EXE do not need Python installed.

## How to use

1. Click **Open Image**.
2. Click a pixel in the image to set the source color.
3. Click the target color swatch and choose the new color.
4. Adjust **Threshold** until the intended color range is selected.
5. Use **Preserve shading** for a natural green-to-blue style conversion, or **Solid color** for an exact replacement.
6. Adjust **Edge feather** for a softer transition.
7. Click **Save Result** and choose PNG or TIFF for lossless output.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## License

MIT
