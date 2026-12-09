# Guía de despliegue

## 1. Ejecución local (opción verificada)

| Sistema | Comando | Estado |
|---|---|---|
| Windows 11 | `.\start.ps1` | Verificado |
| Cualquiera, con el entorno ya creado | `python -m src.run` | Verificado en Windows |
| Linux y macOS | `./start.sh` | No probado en local; la suite de pruebas sí se ejecuta en Ubuntu (GitHub Actions) |
| Docker | `docker compose up --build` | Escrito, no verificado (ver apartado 2) |

`start.ps1` crea `.venv` con Python 3.14 (o 3.13), instala las dependencias solo cuando cambia `requirements.txt` y ejecuta `python -m src.run`. Este último ejecuta la ingesta y el entrenamiento si faltan y arranca el servidor en <http://localhost:8000>.

Opciones de `src.run`: `--reconstruir` (repite ingesta y entrenamiento), `--solo-preparar` (no arranca el servidor), `--host` y `--puerto` (también con las variables `HOST` y `PORT`).

## 2. Docker

`Dockerfile` (Python 3.14 slim, usuario sin privilegios y `HEALTHCHECK` contra `/health`) y `docker-compose.yml` (puerto 8000 y volúmenes para `data/processed`, `models` y `logs`, de modo que la base de datos, el modelo y los logs sobreviven a `docker compose down`).

**Estado: no verificado.** En el equipo de desarrollo, el antivirus inspecciona las conexiones HTTPS con su propio certificado y `pip install` falla dentro del contenedor, que no confía en él. No se ha añadido ningún apaño al `Dockerfile` para no versionar una configuración propia de un equipo. En un equipo sin esa inspección debería bastar con `docker compose up --build`.

## 3. Por qué no se despliega en la nube

Se ha decidido **no desplegar** AthletaGuard en un servidor público en esta fase:

1. **Datos de salud.** Aunque SoccerMon es anónimo, el producto está pensado para bienestar y carga de deportistas, que son datos de categoría especial según el RGPD. Publicarlo exigiría antes una evaluación de protección de datos.
2. **Sin autenticación ni HTTPS propio.** Cualquiera con la URL vería los datos y podría crear predicciones. Añadir usuarios y control de acceso queda fuera del alcance de NF4.
3. **SQLite y un solo proceso.** SQLite es adecuado para un usuario local, pero no para escrituras concurrentes de varios usuarios. Además, en muchas plataformas gratuitas el disco es efímero y la base de datos se perdería en cada reinicio.
4. **Dataset estático.** Los datos terminan en 2021: no hay un flujo de datos nuevo que justifique un servicio siempre encendido.
5. **Reproducibilidad para la corrección.** La ejecución local con un solo comando permite evaluar exactamente el código del tag entregado, sin depender de un servicio externo que pueda cambiar o caerse.

## 4. Qué haría falta para un despliegue real

1. Autenticación y roles (cuerpo técnico, administración) y HTTPS.
2. PostgreSQL gestionado en lugar de SQLite.
3. La imagen Docker de este repositorio, verificada, en una plataforma de contenedores con volumen persistente.
4. Evaluación de impacto en protección de datos y consentimiento de las deportistas.
5. Monitorización de errores y de la distribución de las probabilidades, y reentrenamiento periódico con datos nuevos.
