# Arranque de AthletaGuard en Windows con un solo comando: .\start.ps1
#
# 1. Crea el entorno virtual .venv con Python 3.14 (o 3.13 si no está instalado).
# 2. Instala las dependencias solo la primera vez o cuando cambia requirements.txt.
# 3. Ejecuta python -m src.run: ingesta y entrenamiento si faltan, y servidor.
#
# Los argumentos se pasan a src.run, por ejemplo: .\start.ps1 --reconstruir
# Si PowerShell bloquea el script: powershell -ExecutionPolicy Bypass -File .\start.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        Write-Error "No se encuentra el lanzador py. Instala Python 3.14 desde https://www.python.org/downloads/"
    }
    $version = $null
    foreach ($candidata in @("3.14", "3.13")) {
        & py "-$candidata" --version *> $null
        if ($LASTEXITCODE -eq 0) { $version = $candidata; break }
    }
    if (-not $version) {
        Write-Error "No se encuentra Python 3.14 ni 3.13. Instálalo desde https://www.python.org/downloads/"
    }
    Write-Host "Creando el entorno virtual .venv con Python $version..."
    & py "-$version" -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Error "No se pudo crear el entorno virtual." }
}

# La huella de requirements.txt se guarda dentro de .venv: si coincide, no se reinstala.
$huellaActual = (Get-FileHash requirements.txt -Algorithm SHA256).Hash
$archivoHuella = Join-Path $PSScriptRoot ".venv\requirements.sha256"
$huellaGuardada = if (Test-Path $archivoHuella) { (Get-Content $archivoHuella -Raw).Trim() } else { "" }

if ($huellaActual -ne $huellaGuardada) {
    Write-Host "Instalando dependencias..."
    & $python -m pip install --upgrade pip --quiet
    & $python -m pip install -r requirements.txt --quiet
    if ($LASTEXITCODE -ne 0) { Write-Error "Falló la instalación de dependencias." }
    Set-Content -Path $archivoHuella -Value $huellaActual -Encoding ascii
}

& $python -m src.run @args
exit $LASTEXITCODE
