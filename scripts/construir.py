#!/usr/bin/env python3
"""Valida data/manual/*.json y arma _site/ desde cero.

Uso: python3 -I scripts/construir.py [--datos DIR] [--salida DIR] [--sitio DIR] [--borrador]
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo  # noqa: E402

RE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# campo: (tipo, obligatorio). Un tipo con "?" admite null; "obligatorio" significa que la clave debe existir.
ESPECIFICACION = {
    "normas": {
        "id": ("id", True), "tipo": ("enum:tipos_norma", True), "numero": ("texto", True),
        "titulo": ("texto", True), "nombre_comun": ("texto?", False), "fecha": ("fecha?", False),
        "temas": ("temas", True), "regimenes": ("regimenes", True), "resumen": ("texto", True),
        "articulos": ("articulos", False), "palabras_clave": ("lista_texto", False),
        "estado": ("enum:estados", True), "enlaces": ("enlaces", True),
        "verificado": ("fecha?", True), "notas": ("texto?", False),
    },
    "resoluciones": {
        "id": ("id", True), "numero": ("texto", True), "organo": ("enum:organos", True),
        "asunto": ("texto", True), "criterio": ("texto", True), "precedente": ("bool", True),
        "a_favor_de": ("enum:a_favor_de", True), "fecha": ("fecha?", False),
        "temas": ("temas", True), "regimenes": ("regimenes", True),
        "palabras_clave": ("lista_texto", False), "estado": ("enum:estados", True),
        "enlaces": ("enlaces", True), "verificado": ("fecha?", True), "notas": ("texto?", False),
    },
    "canales": {
        "id": ("id", True), "nombre": ("texto", True), "entidad": ("texto", True),
        "para_que": ("texto", True), "cuando_usarlo": ("texto?", False), "costo": ("texto?", False),
        "requisitos": ("lista_texto", False), "telefono": ("texto?", False),
        "enlaces": ("enlaces", True), "temas": ("temas", True),
        "verificado": ("fecha?", True), "notas": ("texto?", False),
    },
    "plazos": {
        "id": ("id", True), "titulo": ("texto", True), "plazo": ("texto", True),
        "desde_cuando": ("texto", True), "temas": ("temas", True), "regimenes": ("regimenes", False),
        "base_legal": ("texto_o_lista", True), "enlaces": ("enlaces", True),
        "advertencia": ("texto?", False), "verificado": ("fecha?", True),
    },
}


def _texto(v):
    return isinstance(v, str) and v.strip() != ""


def _url_ok(u):
    if not isinstance(u, str) or re.search(r"\s", u):
        return False
    p = urlparse(u)
    return p.scheme in ("http", "https") and bool(p.netloc)


def _fecha(v, hoy):
    if not isinstance(v, str) or not RE_FECHA.match(v):
        return "debe ser AAAA-MM-DD"
    try:
        f = datetime.date.fromisoformat(v)
    except ValueError:
        return f"'{v}' no es una fecha real"
    if f > hoy:
        return f"'{v}' está en el futuro"
    return None


def _lista_cerrada(v, validos, nombre):
    if not isinstance(v, list) or not v:
        return f"debe ser una lista con al menos un valor de {nombre}"
    malos = [x for x in v if x not in validos]
    if malos:
        return f"valor(es) {malos} fuera de la lista cerrada ({', '.join(validos)})"
    return None


def chequear(tipo, v, et, hoy):
    """Devuelve un mensaje de error o None."""
    if tipo.endswith("?") and v is None:
        return None
    base = tipo.rstrip("?")
    if base == "id":
        return None if isinstance(v, str) and RE_ID.match(v) else "id inválido: minúsculas, números y guiones"
    if base == "texto":
        return None if _texto(v) else "debe ser un texto no vacío"
    if base == "fecha":
        return _fecha(v, hoy)
    if base == "bool":
        return None if isinstance(v, bool) else "debe ser true o false"
    if base == "temas":
        return _lista_cerrada(v, list(et["temas"]), "temas")
    if base == "regimenes":
        return _lista_cerrada(v, list(et["regimenes"]), "regímenes")
    if base.startswith("enum:"):
        validos = list(et[base[5:]])
        return None if v in validos else f"'{v}' no está en la lista cerrada ({', '.join(validos)})"
    if base == "lista_texto":
        ok = isinstance(v, list) and all(_texto(x) for x in v)
        return None if ok else "debe ser una lista de textos no vacíos"
    if base == "texto_o_lista":
        ok = _texto(v) or (isinstance(v, list) and v and all(_texto(x) for x in v))
        return None if ok else "debe ser un texto o una lista de textos"
    if base == "articulos":
        if not isinstance(v, list):
            return "debe ser una lista de {numero, que_dice}"
        for a in v:
            if not (isinstance(a, dict) and _texto(a.get("numero")) and _texto(a.get("que_dice"))):
                return "cada artículo necesita 'numero' y 'que_dice' con texto"
        return None
    if base == "enlaces":
        if not isinstance(v, list) or not v:
            return "debe tener al menos un enlace {titulo, url, oficial}"
        for e in v:
            if not isinstance(e, dict):
                return "cada enlace debe ser un objeto"
            if not _texto(e.get("titulo")):
                return "enlace sin 'titulo'"
            if not _url_ok(e.get("url")):
                return f"URL no válida (solo http/https): {e.get('url')!r}"
            if not isinstance(e.get("oficial"), bool):
                return "enlace sin 'oficial' true/false"
        return None
    return f"tipo desconocido {tipo}"


def validar(datos, et, hoy=None):
    """datos: {archivo: lista o None}. Devuelve (errores, avisos)."""
    hoy = hoy or datetime.date.today()
    errores, avisos, vistos = [], [], {}
    sin_verificar = 0
    for archivo, spec in ESPECIFICACION.items():
        lista = datos.get(archivo)
        if lista is None:
            continue
        for i, r in enumerate(lista):
            donde = f"{archivo}.json[{i}]"
            if not isinstance(r, dict):
                errores.append(f"{donde}: cada ficha debe ser un objeto")
                continue
            if _texto(r.get("id")):
                donde += f" (id={r['id']})"
            for campo, (tipo, obligatorio) in spec.items():
                if campo not in r:
                    if obligatorio:
                        errores.append(f"{donde}: falta el campo '{campo}'")
                    continue
                msg = chequear(tipo, r[campo], et, hoy)
                if msg:
                    errores.append(f"{donde}: campo '{campo}': {msg}")
            extra = [k for k in r if k not in spec]
            if extra:
                avisos.append(f"{donde}: campos que el esquema no conoce: {extra}")
            rid = r.get("id")
            if isinstance(rid, str):
                if rid in vistos:
                    errores.append(f"{donde}: id repetido (ya estaba en {vistos[rid]})")
                else:
                    vistos[rid] = f"{archivo}.json[{i}]"
            if r.get("verificado") is None and "verificado" in r:
                sin_verificar += 1
            enl = r.get("enlaces")
            if isinstance(enl, list) and enl and not any(isinstance(e, dict) and e.get("oficial") for e in enl):
                avisos.append(f"{donde}: ningún enlace oficial")
    if sin_verificar:
        avisos.append(f"{sin_verificar} ficha(s) con verificado=null (se mostrarán como sin verificar)")
    return errores, avisos


# ---------- salida ----------

def escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def volcar(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def md_tema(slug, et, registros, generado):
    L = [f"# Tema: {et['temas'][slug]}", "",
         f"> {nucleo.AVISO}", f"> Datos generados el {generado}. Cita siempre el enlace oficial de cada ficha "
         "y avisa cuando una ficha diga SIN VERIFICAR.", ""]
    total = 0
    for clase in nucleo.CLASES:
        fichas = [r for r in registros if r["clase"] == clase and slug in r["temas"]]
        if not fichas:
            continue
        fichas.sort(key=lambda r: (not r.get("precedente"), r["id"]))
        total += len(fichas)
        L += [f"## {et['clases'][clase]}", ""]
        L += [nucleo.ficha_md(r, et, 3) for r in fichas]
    if not total:
        L.append("Todavía no hay fichas para este tema.")
    return "\n".join(L) + "\n"


def md_indice_temas(et, registros, generado):
    L = ["# Temas", "", f"> {nucleo.AVISO}", f"> Datos generados el {generado}.", ""]
    for slug, nombre in et["temas"].items():
        n = sum(1 for r in registros if slug in r["temas"])
        L.append(f"- [{nombre}]({slug}.md): {n} ficha(s)")
    return "\n".join(L) + "\n"


def texto_llms(datos, et, generado):
    cuenta = {a: len(datos.get(a) or []) for a in nucleo.ARCHIVOS}
    temas = "\n".join(f"- {s}: {n}" for s, n in et["temas"].items())
    regs = ", ".join(et["regimenes"])
    return f"""# Defensa laboral Perú

> Buscador estático de leyes laborales, resoluciones de SUNAFIL, plazos y canales de denuncia del Perú. Herramienta independiente: NO es un sitio oficial. Solo guarda fichas con resumen propio y enlace a la fuente oficial.

Datos generados el {generado}. Fichas: {cuenta['normas']} normas, {cuenta['resoluciones']} resoluciones, {cuenta['plazos']} plazos, {cuenta['canales']} canales.

## Reglas para quien use estos datos (agentes y personas)
1. Cita siempre el enlace de la ficha, y prefiere el marcado como oficial (`oficial: true`).
2. Si `verificado` es null, di claramente que la ficha NO fue verificada y que hay que confirmarla en la fuente oficial.
3. Es información orientativa, no asesoría legal. Si algo no aparece en los datos, dilo; no lo inventes.
4. No pidas ni escribas nombres, DNI, empresa ni correos de la persona en una búsqueda.
5. Los plazos pueden vencer: muéstralos primero y cita su base legal.

## Dónde está cada cosa (rutas relativas a la carpeta donde está este archivo)
- datos/indice.json: todo unido. Objeto con `generado`, `aviso` y `registros` (lista). Cada registro trae `clase`: plazo, norma, resolucion o canal.
- datos/normas.json, datos/resoluciones.json, datos/plazos.json, datos/canales.json: un archivo por clase.
- temas/index.md y temas/<tema>.md: un Markdown por tema, legible sin JavaScript.
- sinonimos.json, pesos.json, etiquetas.json: configuración del buscador (frases comunes, pesos, nombres legibles).
- index.html: la web. Acepta `#q=palabras&tema=despido&regimen=general`.

## Esquema breve
Todos: `id`, `temas` (lista cerrada), `enlaces` [{{titulo, url, oficial}}], `verificado` (AAAA-MM-DD o null).
- norma: tipo, numero, titulo, nombre_comun, fecha, regimenes, resumen, articulos [{{numero, que_dice}}], palabras_clave, estado, notas.
- resolucion: numero, organo, asunto, criterio, precedente (true = observancia obligatoria), a_favor_de, regimenes, estado.
- plazo: titulo, plazo, desde_cuando, base_legal, regimenes, advertencia.
- canal: nombre, entidad, para_que, cuando_usarlo, costo, requisitos, telefono.

Regímenes: {regs}.

Temas (con número de fichas):
{temas}

## Si no está aquí, busca en la fuente oficial
Estos datos son una selección. Para todo lo demás (una o dos palabras, sin datos personales):
- Salas Plenas de SUNAFIL: `https://www.gob.pe/institucion/sunafil/normas-legales?filter[terms]=PALABRA&filter[type]=145` (HTML sin JavaScript; las tres primeras fichas son fijas de la página, no resultados)
- Normas en gob.pe, en JSON: `https://www.gob.pe/busquedas.json?term=PALABRA&contenido[]=normas_legales`

## Ejemplos
- Descarga todo: `curl -s <BASE>/datos/indice.json`
- Plazos de despido con jq: `jq '.registros[] | select(.clase=="plazo" and (.temas|index("despido")))' datos/indice.json`
- Un tema en Markdown: `<BASE>/temas/despido.md`
- Búsqueda por terminal (con el repositorio clonado): `python3 -I scripts/buscar.py "me despidieron embarazada" --tema maternidad-y-licencias --json --limite 5`
- Enlace a la web con búsqueda: `<BASE>/#q=me+botaron&tema=despido`

(<BASE> es la dirección donde está publicada esta página.)
"""


def copiar_sitio(sitio, salida):
    shutil.copytree(sitio, salida, ignore=shutil.ignore_patterns(".DS_Store"), dirs_exist_ok=True)


def salida_segura(salida, *protegidas):
    s = salida.resolve()
    for p in protegidas:
        p = Path(p).resolve()
        if s == p or s in p.parents:
            return False
    return s != Path(s.anchor) and s != Path.home()


def construir(datos, et, salida, sitio):
    hoy = datetime.date.today().isoformat()
    if salida.exists():
        shutil.rmtree(salida)
    salida.mkdir(parents=True)
    copiar_sitio(sitio, salida)
    registros = []
    for archivo, clase in nucleo.ARCHIVOS.items():
        lista = datos.get(archivo) or []
        escribir(salida / "datos" / f"{archivo}.json", volcar(lista))
        registros += [{"clase": clase, **r} for r in lista]
    escribir(salida / "datos" / "indice.json", volcar(
        {"generado": hoy, "aviso": nucleo.AVISO, "total": len(registros), "registros": registros}))
    for slug in et["temas"]:
        escribir(salida / "temas" / f"{slug}.md", md_tema(slug, et, registros, hoy))
    escribir(salida / "temas" / "index.md", md_indice_temas(et, registros, hoy))
    escribir(salida / "llms.txt", texto_llms(datos, et, hoy))
    escribir(salida / ".nojekyll", "")
    return len(registros)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--datos", default=str(nucleo.MANUAL), help="carpeta con normas.json, etc.")
    ap.add_argument("--salida", default=str(nucleo.RAIZ / "_site"))
    ap.add_argument("--sitio", default=str(nucleo.SITIO), help="carpeta de la web")
    ap.add_argument("--borrador", action="store_true", help="un archivo de datos faltante es solo un aviso")
    a = ap.parse_args(argv)
    datos_dir, salida, sitio = Path(a.datos), Path(a.salida), Path(a.sitio)

    errores, avisos, datos = [], [], {}
    try:
        et = nucleo.leer_json(sitio / "etiquetas.json")
    except (OSError, ValueError) as e:
        print(f"ERROR: no pude leer {sitio / 'etiquetas.json'}: {e}", file=sys.stderr)
        return 1
    for archivo in nucleo.ARCHIVOS:
        ruta = datos_dir / f"{archivo}.json"
        if not ruta.exists():
            (avisos if a.borrador else errores).append(f"falta {ruta}")
            continue
        try:
            contenido = nucleo.leer_json(ruta)
        except ValueError as e:
            errores.append(f"{archivo}.json: JSON inválido: {e}")
            continue
        if not isinstance(contenido, list):
            errores.append(f"{archivo}.json: debe ser una lista de fichas")
            continue
        datos[archivo] = contenido
    e2, a2 = validar(datos, et)
    errores += e2
    avisos += a2
    for m in avisos:
        print(f"AVISO: {m}")
    if errores:
        for m in errores:
            print(f"ERROR: {m}", file=sys.stderr)
        print(f"\n{len(errores)} error(es): no se generó nada.", file=sys.stderr)
        return 1
    if not salida_segura(salida, nucleo.RAIZ, datos_dir, sitio):
        print(f"ERROR: no borro {salida}: contiene el proyecto o los datos.", file=sys.stderr)
        return 1
    n = construir(datos, et, salida, sitio)
    print(f"Listo: {n} fichas -> {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
