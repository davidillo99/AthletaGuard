"""Pruebas del arranque con un solo comando (python -m src.run), sin ejecutar el pipeline real."""

import pytest

from src import run


@pytest.fixture
def pasos(tmp_path, monkeypatch):
    """Sustituye la ingesta y el entrenamiento por funciones que solo anotan su ejecución."""
    ejecutados = []
    rutas = {"bd": tmp_path / "athletaguard.db", "dataset": tmp_path / "dataset.csv", "modelo": tmp_path / "modelo.joblib"}
    monkeypatch.setattr(run, "DB_PATH", rutas["bd"])
    monkeypatch.setattr(run.train, "RUTA_DATASET", rutas["dataset"])
    monkeypatch.setattr(run, "MODEL_PATH", rutas["modelo"])
    monkeypatch.setattr(run.ingest, "main", lambda: ejecutados.append("ingesta"))
    monkeypatch.setattr(run.train, "main", lambda: ejecutados.append("entrenamiento"))
    return ejecutados, rutas


def crear(*rutas):
    for ruta in rutas:
        ruta.touch()


def test_sin_nada_ejecuta_ingesta_y_entrenamiento(pasos):
    ejecutados, _ = pasos
    run.preparar()
    assert ejecutados == ["ingesta", "entrenamiento"]


def test_con_todo_preparado_salta_los_dos_pasos(pasos):
    ejecutados, rutas = pasos
    crear(*rutas.values())
    run.preparar()
    assert ejecutados == []


def test_solo_falta_el_modelo(pasos):
    ejecutados, rutas = pasos
    crear(rutas["bd"], rutas["dataset"])
    run.preparar()
    assert ejecutados == ["entrenamiento"]


def test_falta_el_dataset_repite_la_ingesta_y_reentrena(pasos):
    # Sin dataset_modelado.csv no se puede entrenar, aunque la base de datos exista.
    ejecutados, rutas = pasos
    crear(rutas["bd"], rutas["modelo"])
    run.preparar()
    assert ejecutados == ["ingesta", "entrenamiento"]


def test_reconstruir_repite_todo(pasos):
    ejecutados, rutas = pasos
    crear(*rutas.values())
    run.preparar(reconstruir=True)
    assert ejecutados == ["ingesta", "entrenamiento"]


def test_solo_preparar_no_arranca_el_servidor(pasos, monkeypatch):
    ejecutados, rutas = pasos
    crear(*rutas.values())
    monkeypatch.setattr(run.uvicorn, "run", lambda *a, **k: pytest.fail("no debía arrancar el servidor"))
    run.main(["--solo-preparar"])
    assert ejecutados == []


def test_main_pasa_host_y_puerto_a_uvicorn(pasos, monkeypatch):
    _, rutas = pasos
    crear(*rutas.values())
    llamadas = []
    monkeypatch.setattr(run.uvicorn, "run", lambda app, **opciones: llamadas.append((app, opciones)))
    run.main(["--host", "0.0.0.0", "--puerto", "9000"])
    assert llamadas == [("src.backend.main:app", {"host": "0.0.0.0", "port": 9000})]


def test_argumentos_por_defecto_salen_de_la_configuracion():
    opciones = run.leer_argumentos([])
    assert (opciones.host, opciones.puerto) == (run.HOST, run.PORT)
    assert not opciones.reconstruir and not opciones.solo_preparar
