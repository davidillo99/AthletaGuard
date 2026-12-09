"""Pruebas de interacción en un navegador real (Playwright) sobre el dashboard.

Complementan las pruebas de la API: comprueban que la página carga, que se calcula
el riesgo desde la interfaz y que los errores se muestran al usuario.

Requisitos (opcionales, en requirements-dev.txt):
    python -m pip install -r requirements-dev.txt
    python -m playwright install chromium   # no hace falta si Microsoft Edge está instalado
Sin Playwright o sin navegador disponible, estas pruebas se omiten.
"""

import socket
import threading
import time

import pytest
import uvicorn

from src.backend import services
from src.backend.main import app
from tests.test_api import DIA_SIN_HISTORIAL, DIA_VALIDO, crear_base_datos, crear_modelo

sync_api = pytest.importorskip("playwright.sync_api", reason="Playwright no está instalado")

pytestmark = pytest.mark.navegador


def puerto_libre():
    """Pide al sistema un puerto libre para no chocar con un servidor ya arrancado."""
    with socket.socket() as conexion:
        conexion.bind(("127.0.0.1", 0))
        return conexion.getsockname()[1]


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    """Arranca la aplicación en segundo plano con una base de datos y un modelo de prueba."""
    carpeta = tmp_path_factory.mktemp("navegador")
    ruta_bd, ruta_modelo = carpeta / "prueba.db", carpeta / "modelo.joblib"
    crear_base_datos(ruta_bd)
    crear_modelo(ruta_modelo)

    parche = pytest.MonkeyPatch()
    parche.setattr(services, "DB_PATH", ruta_bd)
    parche.setattr(services, "MODEL_PATH", ruta_modelo)
    parche.setattr(services, "_artefacto", None)

    puerto = puerto_libre()
    servidor_uvicorn = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=servidor_uvicorn.run, daemon=True)
    hilo.start()
    limite = time.monotonic() + 10
    while not servidor_uvicorn.started:
        if time.monotonic() > limite:
            pytest.fail("El servidor de pruebas no ha arrancado en 10 s")
        time.sleep(0.05)

    yield f"http://127.0.0.1:{puerto}"

    servidor_uvicorn.should_exit = True
    hilo.join(timeout=10)
    parche.undo()


@pytest.fixture(scope="module")
def navegador():
    """Usa Microsoft Edge si está instalado; si no, el Chromium de Playwright."""
    with sync_api.sync_playwright() as playwright:
        for opciones in ({"channel": "msedge"}, {}):
            try:
                instancia = playwright.chromium.launch(**opciones)
                break
            except Exception:
                continue
        else:
            pytest.skip("No hay ningún navegador disponible para Playwright")
        yield instancia
        instancia.close()


@pytest.fixture
def pagina(navegador, servidor):
    contexto = navegador.new_context(locale="es-ES")
    pagina = contexto.new_page()
    pagina.goto(servidor)
    yield pagina
    contexto.close()


def filas_predicciones(pagina):
    return pagina.locator("#tabla-predicciones tr")


def test_el_dashboard_carga_deportistas_aviso_y_estado(pagina):
    expect = sync_api.expect
    expect(pagina.locator("#deportista option")).to_have_text(["TeamA-01 (TeamA)"])
    expect(pagina.locator("#aviso")).to_contain_text("No es un diagnóstico médico")
    expect(pagina.locator("#estado-servicio")).to_contain_text("Servicio activo")
    expect(pagina.locator("#resumen-modelo")).to_contain_text("ModeloPrueba vtest")
    expect(pagina.locator("#error")).to_be_hidden()


def test_calcular_riesgo_dos_veces_deja_una_sola_fila(pagina):
    expect = sync_api.expect
    pagina.fill("#fecha-prediccion", DIA_VALIDO)
    pagina.click("#boton-predecir")
    expect(pagina.locator("#resultado")).to_contain_text("Riesgo")
    expect(pagina.locator("#resultado")).to_contain_text("2021-03-11")
    expect(filas_predicciones(pagina)).to_have_count(1)

    # Repetir la misma predicción actualiza la fila existente: no crea otra.
    pagina.click("#boton-predecir")
    expect(pagina.locator("#boton-predecir")).to_have_text("Calcular riesgo")
    expect(filas_predicciones(pagina)).to_have_count(1)
    expect(pagina.locator("#error")).to_be_hidden()


def test_una_fecha_sin_historial_muestra_el_error(pagina):
    expect = sync_api.expect
    pagina.fill("#fecha-prediccion", DIA_SIN_HISTORIAL)
    pagina.click("#boton-predecir")
    expect(pagina.locator("#error")).to_be_visible()
    expect(pagina.locator("#error")).to_contain_text("28 días de historial")
    expect(pagina.locator("#resultado")).to_be_hidden()


def test_los_calendarios_se_limitan_al_periodo_con_datos(pagina):
    expect = sync_api.expect
    expect(pagina.locator("#resumen-deportista")).to_contain_text("TeamA-01")
    assert pagina.get_attribute("#fecha-prediccion", "min") == DIA_SIN_HISTORIAL
    assert pagina.get_attribute("#fecha-prediccion", "max") == "2021-03-11"
