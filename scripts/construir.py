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
import paginas  # noqa: E402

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
        "pregunta": ("max:80?", False), "respuesta": ("respuesta?", False), "te_sirve": ("max:200?", False),
        "normas": ("ids?", False), "guias": ("ids?", False), "frases": ("lista_texto?", False),
    },
    "canales": {
        "id": ("id", True), "nombre": ("texto", True), "entidad": ("texto", True),
        "para_que": ("texto", True), "cuando_usarlo": ("texto?", False), "costo": ("texto?", False),
        "requisitos": ("lista_texto", False), "telefono": ("texto?", False),
        "enlaces": ("enlaces", True), "temas": ("temas", True),
        "verificado": ("fecha?", True), "notas": ("texto?", False),
        "pasos": ("pasos_canal?", False), "resumen": ("max:110?", False), "gratis": ("bool?", False),
        "modo": ("varios:modo?", False), "ten_a_mano": ("lista_texto?", False), "no_sirve_para": ("max:140?", False),
        "si_no_responden": ("texto?", False), "seguimiento": ("url?", False), "enlace_directo": ("url?", False), "accion": ("texto?", False),
        "horario": ("texto?", False), "que_pasa_despues": ("texto?", False),
        "publico": ("varios:publico?", False), "necesidad": ("varios:necesidad?", False),
    },
    "plazos": {
        "id": ("id", True), "titulo": ("texto", True), "plazo": ("texto", True),
        "desde_cuando": ("texto", True), "temas": ("temas", True), "regimenes": ("regimenes", False),
        "base_legal": ("texto_o_lista", True), "enlaces": ("enlaces", True),
        "advertencia": ("texto?", False), "verificado": ("fecha?", True),
    },
    "guias": {
        "id": ("id", True), "orden": ("entero", True), "destacada": ("bool", True),
        "etiqueta": ("texto", True), "titulo": ("texto", True), "en_corto": ("texto", True),
        "alerta": ("texto?", True), "derechos": ("derechos", True), "pasos": ("pasos_guia", True),
        "pruebas": ("lista_texto", True), "plazos": ("ids", True), "canales": ("ids", True),
        "normas": ("ids", True), "resoluciones": ("ids", True), "relacionadas": ("ids", True),
        "temas": ("temas", True), "regimenes": ("regimenes", True),
        "palabras_clave": ("lista_texto", True), "verificado": ("fecha?", True),
    },
}

LISTAS = {"modo": ("internet", "telefono", "presencial"), "publico": ("privado", "estado", "hogar", "todos"),
          "necesidad": ("denunciar", "demandar", "orientacion", "acoso", "seguro-pension", "averiguar", "urgente")}
# campo de una guía -> archivo donde deben estar los ids
REFERENCIAS = {"plazos": "plazos", "canales": "canales", "normas": "normas",
               "resoluciones": "resoluciones", "relacionadas": "guias"}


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


def _fuentes_mal(v):
    if not isinstance(v, list):
        return "'fuentes' debe ser una lista de {id, articulo}"
    for f in v:
        if not (isinstance(f, dict) and _texto(f.get("id"))):
            return "cada fuente necesita 'id'"
        if f.get("articulo") is not None and not _texto(f.get("articulo")):
            return "'articulo' debe ser un texto o null"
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
    if base.startswith("max:"):
        largo = int(base[4:])
        if not _texto(v):
            return "debe ser un texto no vacío"
        return None if len(v) <= largo else f"tiene {len(v)} caracteres y el máximo es {largo}"
    if base == "respuesta":
        msg = chequear("max:170", v, et, hoy)
        if msg:
            return msg
        return None if re.match(r"(Sí|No|Depende)\.( |$)", v) else "debe empezar con 'Sí.', 'No.' o 'Depende.'"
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
    if base == "entero":
        return None if isinstance(v, int) and not isinstance(v, bool) else "debe ser un número entero"
    if base == "url":
        return None if _url_ok(v) else f"URL no válida (solo http/https): {v!r}"
    if base == "ids":
        ok = isinstance(v, list) and all(isinstance(x, str) and RE_ID.match(x) for x in v)
        return None if ok else "debe ser una lista de ids (puede estar vacía)"
    if base.startswith("varios:"):
        return _lista_cerrada(v, LISTAS[base[7:]], base[7:])
    if base == "derechos":
        if not isinstance(v, list) or not v:
            return "debe ser una lista de {texto, fuentes}"
        for d in v:
            if not (isinstance(d, dict) and _texto(d.get("texto"))):
                return "cada derecho necesita 'texto'"
            if not d.get("fuentes"):
                return f"el derecho '{d['texto'][:40]}' no tiene 'fuentes'"
            msg = _fuentes_mal(d["fuentes"])
            if msg:
                return msg
        return None
    if base == "pasos_guia":
        ok = isinstance(v, list) and v and all(
            isinstance(p, dict) and _texto(p.get("titulo")) and _texto(p.get("detalle")) for p in v)
        return None if ok else "debe ser una lista de {titulo, detalle}"
    if base == "pasos_canal":
        ok = isinstance(v, list) and v and all(_texto(p) or (
            isinstance(p, dict) and _texto(p.get("titulo")) and _texto(p.get("detalle"))) for p in v)
        return None if ok else "debe ser una lista de textos o de {titulo, detalle}"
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
    _validar_referencias(datos, errores)
    _validar_resoluciones(datos, errores)
    _validar_extras(datos, et, hoy, errores, avisos)
    if sin_verificar:
        avisos.append(f"{sin_verificar} ficha(s) con verificado=null (se mostrarán como sin verificar)")
    return errores, avisos


def _ids(datos, archivo):
    return {r["id"] for r in datos.get(archivo) or [] if isinstance(r, dict) and isinstance(r.get("id"), str)}


def _fichas_citables(datos):
    return set().union(*(_ids(datos, a) for a in ("normas", "resoluciones", "plazos", "canales")))


def _revisar_fuentes(fuentes, citables, donde, errores):
    if _fuentes_mal(fuentes):
        return
    for f in fuentes:
        if f["id"] not in citables:
            errores.append(f"{donde}: la fuente '{f['id']}' no existe (ni norma, ni resolución, ni plazo, ni canal)")


def _validar_referencias(datos, errores):
    citables = _fichas_citables(datos)
    for i, g in enumerate(datos.get("guias") or []):
        if not isinstance(g, dict):
            continue
        donde = f"guias.json[{i}] (id={g.get('id')})"
        for campo, archivo in REFERENCIAS.items():
            v = g.get(campo)
            if chequear("ids", v, None, None):
                continue
            existen = _ids(datos, archivo)
            for x in v:
                if x not in existen:
                    errores.append(f"{donde}: '{campo}' cita '{x}', que no está en {archivo}.json")
        for d in g.get("derechos") or []:
            if isinstance(d, dict):
                _revisar_fuentes(d.get("fuentes") or [], citables, donde, errores)


def _validar_resoluciones(datos, errores):
    for i, r in enumerate(datos.get("resoluciones") or []):
        if not isinstance(r, dict):
            continue
        for campo in ("normas", "guias"):
            v = r.get(campo)
            if v is None or chequear("ids", v, None, None):
                continue
            existen = _ids(datos, campo)
            errores += [f"resoluciones.json[{i}] (id={r.get('id')}): '{campo}' cita '{x}', que no está en {campo}.json"
                        for x in v if x not in existen]


def _validar_extras(datos, et, hoy, errores, avisos):
    citables = _fichas_citables(datos)
    preguntas = datos.get("preguntas")
    if preguntas is not None:
        if not isinstance(preguntas, list):
            errores.append("preguntas.json: debe ser una lista")
            preguntas = []
        vistos = set()
        for i, p in enumerate(preguntas):
            donde = f"preguntas.json[{i}]"
            if not isinstance(p, dict):
                errores.append(f"{donde}: cada pregunta debe ser un objeto")
                continue
            donde += f" (id={p.get('id')})"
            for campo, tipo in (("id", "id"), ("pregunta", "texto"), ("respuesta", "texto"), ("verificado", "fecha?")):
                msg = chequear(tipo, p[campo], et, hoy) if campo in p else "falta"
                if msg:
                    errores.append(f"{donde}: campo '{campo}': {msg}")
            if str(p.get("id")) in vistos:
                errores.append(f"{donde}: id repetido")
            vistos.add(str(p.get("id")))
            msg = _fuentes_mal(p.get("fuentes"))
            if msg:
                errores.append(f"{donde}: {msg}")
            else:
                if not p["fuentes"]:
                    avisos.append(f"{donde}: sin fuentes")
                _revisar_fuentes(p["fuentes"], citables, donde, errores)

    c = datos.get("comparacion")
    if c is None:
        return
    if not (isinstance(c, dict) and isinstance(c.get("regimenes"), list) and c["regimenes"]
            and isinstance(c.get("filas"), list)):
        errores.append("comparacion.json: debe ser {verificado, nota, regimenes: [...], filas: [...]}")
        return
    msg = chequear("fecha?", c.get("verificado"), et, hoy) if "verificado" in c else "falta"
    if msg:
        errores.append(f"comparacion.json: campo 'verificado': {msg}")
    if c.get("nota") is not None and not _texto(c.get("nota")):
        errores.append("comparacion.json: 'nota' debe ser un texto o null")
    regs = []
    for i, r in enumerate(c["regimenes"]):
        if not (isinstance(r, dict) and all(_texto(r.get(k)) for k in ("id", "nombre", "quien"))):
            errores.append(f"comparacion.json: regimenes[{i}] necesita 'id', 'nombre' y 'quien'")
        elif r["id"] in regs:
            errores.append(f"comparacion.json: régimen repetido '{r['id']}'")
        else:
            regs.append(r["id"])
    for i, f in enumerate(c["filas"]):
        donde = f"comparacion.json: filas[{i}]"
        if not (isinstance(f, dict) and _texto(f.get("derecho")) and isinstance(f.get("celdas"), dict)):
            errores.append(f"{donde} necesita 'derecho' y 'celdas'")
            continue
        for k, v in f["celdas"].items():
            if k not in regs:
                errores.append(f"{donde}: la celda '{k}' no corresponde a ningún régimen de la tabla")
            if not _texto(v):
                errores.append(f"{donde}: la celda '{k}' está vacía")
        faltan = [k for k in regs if k not in f["celdas"]]
        if faltan:
            avisos.append(f"{donde}: sin celda para {faltan}")
        msg = _fuentes_mal(f.get("fuentes"))
        if msg:
            errores.append(f"{donde}: {msg}")
        else:
            _revisar_fuentes(f["fuentes"], citables, donde, errores)


# ---------- salida ----------

def escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def volcar(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def md_tema(slug, et, registros, generado):
    por_id = {r["id"]: r for r in registros}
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
        L += [nucleo.ficha_md(r, et, 3, por_id) for r in fichas]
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

Datos generados el {generado}. Fichas: {cuenta['normas']} normas, {cuenta['resoluciones']} resoluciones, {cuenta['plazos']} plazos, {cuenta['canales']} canales, {cuenta['guias']} guías por problema.

## Reglas para quien use estos datos (agentes y personas)
1. Cita siempre el enlace de la ficha, y prefiere el marcado como oficial (`oficial: true`).
2. Si `verificado` es null, di claramente que la ficha NO fue verificada y que hay que confirmarla en la fuente oficial.
3. Es información orientativa, no asesoría legal. Si algo no aparece en los datos, dilo; no lo inventes.
4. No pidas ni escribas nombres, DNI, empresa ni correos de la persona en una búsqueda.
5. Los plazos pueden vencer: muéstralos primero y cita su base legal.

## Dónde está cada cosa (rutas relativas a la carpeta donde está este archivo)
- datos/indice.json: todo unido. Objeto con `generado`, `aviso` y `registros` (lista). Cada registro trae `clase`: guia, plazo, canal, norma o resolucion.
- datos/normas.json, datos/resoluciones.json, datos/plazos.json, datos/canales.json, datos/guias.json: un archivo por clase.
- datos/rutas.json: por guía y tipo de empleador (privado, micro, estado, hogar), a qué canales ir y en qué orden, si sigue trabajando ahí (`si`) o no (`no`).
- datos/preguntas.json (preguntas frecuentes) y datos/comparacion.json (derechos según el tipo de trabajo).
- derechos/index.html, derechos/<id>.html (una guía por problema) y denunciar.html (dónde y cómo): HTML legible sin JavaScript.
- temas/index.md y temas/<tema>.md: un Markdown por tema, legible sin JavaScript.
- sinonimos.json, pesos.json, etiquetas.json: configuración del buscador (frases comunes, pesos, nombres legibles).
- index.html: la web. Acepta `#q=palabras&tema=despido&regimen=general`.

## Esquema breve
Todos: `id`, `temas` (lista cerrada), `enlaces` [{{titulo, url, oficial}}], `verificado` (AAAA-MM-DD o null).
- norma: tipo, numero, titulo, nombre_comun, fecha, regimenes, resumen, articulos [{{numero, que_dice}}], palabras_clave, estado, notas.
- resolucion: numero, organo, asunto, criterio, precedente (true = observancia obligatoria), a_favor_de, regimenes, estado. Opcionales: pregunta, respuesta, te_sirve, normas, guias, frases.
- Solo en datos/indice.json (calculado al construir): guia.casos (decisiones parecidas), resolucion.relacionadas y resolucion.guias, norma.casos y norma.guias.
- plazo: titulo, plazo, desde_cuando, base_legal, regimenes, advertencia.
- canal: nombre, entidad, para_que, cuando_usarlo, costo, requisitos, telefono, pasos, enlace_directo, accion, horario, que_pasa_despues, publico, necesidad. Opcionales: resumen, gratis, modo, ten_a_mano, no_sirve_para, seguimiento. Cada paso es un texto o {{titulo, detalle}}.
- guia: etiqueta, titulo, en_corto, alerta, derechos [{{texto, fuentes [{{id, articulo}}]}}], pasos, pruebas, plazos, canales, normas, resoluciones, relacionadas.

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
    # Cada ficha del índice sabe con cuáles otras se relaciona (los JSON por clase quedan como se escribieron)
    relaciones = nucleo.relacionar(datos)
    registros = [{**r, **relaciones.get(r["id"], {})} for r in registros]
    escribir(salida / "datos" / "indice.json", volcar(
        {"generado": hoy, "aviso": nucleo.AVISO, "total": len(registros), "registros": registros}))
    for nombre, vacio in (("preguntas", []), ("comparacion", None)):
        escribir(salida / "datos" / f"{nombre}.json", volcar(datos.get(nombre) or vacio))
    paginas.generar(salida, sitio, datos, et, hoy)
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
    for archivo in (*nucleo.ARCHIVOS, *nucleo.EXTRAS):
        ruta = datos_dir / f"{archivo}.json"
        if not ruta.exists():
            (avisos if a.borrador else errores).append(f"falta {ruta}")
            continue
        try:
            contenido = nucleo.leer_json(ruta)
        except ValueError as e:
            errores.append(f"{archivo}.json: JSON inválido: {e}")
            continue
        if archivo != "comparacion" and not isinstance(contenido, list):
            errores.append(f"{archivo}.json: debe ser una lista de fichas")
            continue
        datos[archivo] = contenido
    e2, a2 = validar(datos, et)
    errores += e2
    avisos += a2
    if not errores and datos_dir.resolve() == nucleo.MANUAL.resolve():
        import denunciar
        errores += [f"rutas.json: {m}" for m in denunciar.validar(
            denunciar.cargar_rutas(), {g["id"] for g in datos["guias"]}, datos["canales"])]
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
