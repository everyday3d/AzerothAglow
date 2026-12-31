# Builds dist\AzerothAglow.exe (needs: py -m pip install pyinstaller mss pillow). Usage: .\tools\build_exe.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$build = Join-Path $root 'build'
New-Item -ItemType Directory -Force $build | Out-Null
$ico = Join-Path $build 'aglow.ico'
py -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGBA').save(sys.argv[2], sizes=[(16,16),(32,32),(48,48),(256,256)])" (Join-Path $root 'docs\logo.png') $ico
if ($LASTEXITCODE) { throw 'could not make the icon' }
py (Join-Path $PSScriptRoot 'make_splash.py')
if ($LASTEXITCODE) { throw 'could not paint the splash' }
py -m PyInstaller --noconfirm --clean --onefile --windowed --name AzerothAglow --icon $ico `
    --add-data "$(Join-Path $root 'docs\splash.png');docs" `
    --distpath (Join-Path $root 'dist') --workpath $build --specpath $build (Join-Path $root 'azeroth_aglow_app.py')
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
