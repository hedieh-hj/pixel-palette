$ErrorActionPreference = "Stop"
python -m pip install -r requirements-dev.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PixelPalette main.py
Write-Host "Built dist\PixelPalette.exe"

