#!/usr/bin/env python3
"""Buscador en terminal (mismo orden que la web).

Uso: python3 -I scripts/buscar.py "me despidieron embarazada" [--tema T] [--regimen R]
     [--clase guia|plazo|canal|norma|resolucion] [--json] [--limite N]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo  # noqa: E402


def cargar(origen):
    if origen:
        p = Path(origen)
    else:
        indice = nucleo.RAIZ / "_site" / "datos" / "indice.json"
        p = indice if indice.exists() else nucleo.MANUAL
    return nucleo.cargar_indice(p) if p.is_file() else nucleo.cargar_registros(p)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("consulta", nargs="?", default="")
    ap.add_argument("--tema")
    ap.add_argument("--regimen")
    ap.add_argument("--clase")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limite", type=int, default=10, help="0 = sin límite")
    ap.add_argument("--datos", help="indice.json o carpeta con los JSON de fichas (por defecto _site o data/manual)")
    ap.add_argument("--config", help="carpeta con pesos.json, sinonimos.json y etiquetas.json")
    a = ap.parse_args(argv)

    cfg = nucleo.cargar_config(a.config)
    et = cfg["etiquetas"]
    for valor, lista, nombre in ((a.tema, et["temas"], "tema"), (a.regimen, et["regimenes"], "regimen"),
                                 (a.clase, et["clases"], "clase")):
        if valor and valor not in lista:
            print(f"{nombre} '{valor}' no existe. Valores: {', '.join(lista)}", file=sys.stderr)
            return 2
    registros = cargar(a.datos)
    docs = nucleo.preparar_docs(registros, cfg)
    por_id = {r["id"]: r for r in registros}
    res = nucleo.buscar(docs, a.consulta, cfg, a.tema, a.regimen, a.clase)
    total = len(res)
    if a.limite > 0:
        res = res[:a.limite]

    dudosa = nucleo.dudosa(docs, a.consulta, cfg)
    if a.json:
        salida = {
            "parece_no_laboral": dudosa,
            "consulta": a.consulta,
            "filtros": {"tema": a.tema, "regimen": a.regimen, "clase": a.clase},
            "aviso": nucleo.AVISO,
            "total": total,
            "resultados": [{"puntaje": p, **r} for p, r in res],
        }
        print(json.dumps(salida, ensure_ascii=False, indent=1))
        return 0

    print(f"# Resultados para: {a.consulta or '(solo filtros)'}")
    print(f"\n> {nucleo.AVISO}\n")
    if dudosa:
        print("Ojo: la consulta no parece un problema de trabajo. Si lo es, prueba con otras palabras.\n")
    if not res:
        print("Sin resultados. Prueba con otras palabras o quita filtros.")
        return 0
    print(f"{len(res)} de {total} resultado(s).\n")
    for _, r in res:
        print(nucleo.ficha_md(r, et, 2, por_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
