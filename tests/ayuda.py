"""Rutas y utilidades comunes de las pruebas."""
import copy
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import nucleo  # noqa: E402
import construir  # noqa: E402,F401

DATOS = RAIZ / "tests" / "datos"
SITIO = RAIZ / "sitio"


def cargar_datos():
    return {a: nucleo.leer_json(DATOS / f"{a}.json") for a in (*nucleo.ARCHIVOS, *nucleo.EXTRAS)}


def copia_datos():
    return copy.deepcopy(cargar_datos())


def etiquetas():
    return nucleo.leer_json(SITIO / "etiquetas.json")


def buscar_ids(consulta, **filtros):
    cfg = nucleo.cargar_config()
    docs = nucleo.preparar_docs(nucleo.cargar_registros(DATOS), cfg)
    return [r["id"] for _, r in nucleo.buscar(docs, consulta, cfg, **filtros)]
