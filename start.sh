#!/usr/bin/env sh
# Arranque de AthletaGuard en Linux y macOS con un solo comando: ./start.sh
# Equivalente a start.ps1. AVISO: NO PROBADO; solo se ha verificado start.ps1 en Windows 11.
#
# 1. Crea el entorno virtual .venv con python3.14 (o python3.13 si no está instalado).
# 2. Instala las dependencias solo la primera vez o cuando cambia requirements.txt.
# 3. Ejecuta python -m src.run: ingesta y entrenamiento si faltan, y servidor.
#
# Los argumentos se pasan a src.run, por ejemplo: ./start.sh --reconstruir

set -e
cd "$(dirname "$0")"

PYTHON=".venv/bin/python"

if [ ! -x "$PYTHON" ]; then
    BASE=""
    for candidata in python3.14 python3.13; do
        if command -v "$candidata" >/dev/null 2>&1; then BASE="$candidata"; break; fi
    done
    if [ -z "$BASE" ]; then
        echo "No se encuentra Python 3.14 ni 3.13." >&2
        exit 1
    fi
    echo "Creando el entorno virtual .venv con $BASE..."
    "$BASE" -m venv .venv
fi

# La huella de requirements.txt se guarda dentro de .venv: si coincide, no se reinstala.
HUELLA_ACTUAL="$(sha256sum requirements.txt 2>/dev/null || shasum -a 256 requirements.txt)"
HUELLA_ACTUAL="${HUELLA_ACTUAL%% *}"
HUELLA_GUARDADA="$(cat .venv/requirements.sha256 2>/dev/null || true)"

if [ "$HUELLA_ACTUAL" != "$HUELLA_GUARDADA" ]; then
    echo "Instalando dependencias..."
    "$PYTHON" -m pip install --upgrade pip --quiet
    "$PYTHON" -m pip install -r requirements.txt --quiet
    echo "$HUELLA_ACTUAL" > .venv/requirements.sha256
fi

exec "$PYTHON" -m src.run "$@"
