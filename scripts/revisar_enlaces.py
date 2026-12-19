#!/usr/bin/env python3
"""Revisa cada URL única de data/manual y escribe results/enlaces.md. No cambia los datos.

Uso: python3 -I scripts/revisar_enlaces.py [--datos DIR] [--salida ARCHIVO] [--pausa S] [--tiempo S] [--limite N]
"""
import argparse
import datetime
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo  # noqa: E402

AGENTE = "Mozilla/5.0 (compatible; revisor-de-enlaces/1.0)"
ESTADOS = ("ok", "redirige", "bloqueado", "caído")


def recolectar(carpeta):
    """{url: [ids que la usan]} respetando el orden de aparición."""
    urls = {}
    for r in nucleo.cargar_registros(carpeta):
        for e in r.get("enlaces") or []:
            if isinstance(e, dict) and isinstance(e.get("url"), str):
                urls.setdefault(e["url"], []).append(r.get("id", "?"))
    return urls


def revisar(url, tiempo=15):
    """Devuelve (estado, detalle). Usa curl: el Python de python.org no trae certificados raíz."""
    if not url.startswith(("http://", "https://")):
        return "caído", "URL no válida"
    r = subprocess.run(
        ["curl", "-sSL", "-o", os.devnull, "-r", "0-1023", "--proto", "=http,https", "--proto-redir", "=http,https",
         "-m", str(tiempo), "-A", AGENTE, "-w", "%{http_code} %{num_redirects} %{url_effective}", "--", url],
        capture_output=True, text=True)
    if r.returncode:
        return "caído", r.stderr.strip()[:80]
    codigo, saltos, final = r.stdout.split(" ", 2)
    if codigo in ("401", "403", "418", "429"):
        return "bloqueado", codigo
    if not codigo.startswith("2"):
        return "caído", codigo
    return ("redirige", f"{codigo} -> {final}") if saltos != "0" else ("ok", codigo)


def revisar_todas(urls, tiempo, pausa):
    """Sitios distintos a la vez; dentro de un mismo sitio, de una en una y con pausa."""
    sitios = {}
    for url in urls:
        sitios.setdefault(urlsplit(url).netloc, []).append(url)

    def un_sitio(lista):
        res = {}
        for i, url in enumerate(lista):
            if i:
                time.sleep(pausa)
            res[url] = revisar(url, tiempo)
            print(f"{res[url][0]:9} {url}", flush=True)
        return res

    todo = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for res in ex.map(un_sitio, sitios.values()):
            todo.update(res)
    return todo


def informe(resultados, fecha):
    cuenta = {e: sum(1 for r in resultados if r[1] == e) for e in ESTADOS}
    L = ["# Revisión de enlaces", "", f"Fecha: {fecha}. Total: {len(resultados)} URL únicas. "
         + ", ".join(f"{e}: {n}" for e, n in cuenta.items()) + ".", "",
         "Un 403/418 suele ser un sitio que bloquea a los programas: se prueba a mano en el navegador.", ""]
    for estado in ESTADOS:
        filas = [r for r in resultados if r[1] == estado]
        if not filas:
            continue
        L += [f"## {estado} ({len(filas)})", "", "| URL | Detalle | Fichas |", "|---|---|---|"]
        for url, _, detalle, ids in filas:
            L.append(f"| {url} | {detalle.replace('|', '/')} | {', '.join(sorted(set(ids)))} |")
        L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--datos", default=str(nucleo.MANUAL))
    ap.add_argument("--salida", default=str(nucleo.RAIZ / "results" / "enlaces.md"))
    ap.add_argument("--pausa", type=float, default=2.0)
    ap.add_argument("--tiempo", type=float, default=15.0)
    ap.add_argument("--limite", type=int, default=0, help="revisar solo las primeras N (0 = todas)")
    a = ap.parse_args(argv)
    urls = recolectar(a.datos)
    items = list(urls.items())[:a.limite or None]
    hechas = revisar_todas([u for u, _ in items], a.tiempo, a.pausa)
    resultados = [(url, *hechas[url], ids) for url, ids in items]
    salida = Path(a.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(informe(resultados, datetime.date.today().isoformat()), encoding="utf-8")
    print(f"Informe: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
