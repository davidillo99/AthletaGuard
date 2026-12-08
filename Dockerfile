# Imagen de AthletaGuard: API y dashboard en un solo contenedor.
# Uso recomendado: docker compose up --build
FROM python:3.14-slim

# Sin archivos .pyc y con la salida de Python sin búfer, para ver los logs al momento.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # Dentro del contenedor hay que escuchar en todas las interfaces para publicar el puerto.
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# Las dependencias se instalan antes de copiar el código: si solo cambia el código,
# Docker reutiliza esta capa y la reconstrucción tarda segundos.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY data/raw/ data/raw/
COPY models/metadata.json models/

# Usuario sin privilegios: el servidor no se ejecuta como root.
RUN useradd --create-home athletaguard \
    && mkdir -p data/processed logs \
    && chown -R athletaguard:athletaguard /app
USER athletaguard

EXPOSE 8000

# Comprueba que la API responde. Usa Python porque la imagen slim no incluye curl.
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=4)"

# Igual que en local: ingesta y entrenamiento si faltan y, después, el servidor.
CMD ["python", "-m", "src.run"]
