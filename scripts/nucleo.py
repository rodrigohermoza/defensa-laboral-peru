"""Núcleo compartido por construir.py y buscar.py.

La búsqueda replica exactamente sitio/buscador.js: mismos pesos y mismo orden.
Todo el puntaje usa enteros para que JS y Python den el mismo resultado.
"""
import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITIO = RAIZ / "sitio"
MANUAL = RAIZ / "data" / "manual"
CLASES = ("plazo", "norma", "resolucion", "canal")
ARCHIVOS = {"normas": "norma", "resoluciones": "resolucion", "canales": "canal", "plazos": "plazo"}
AVISO = ("Información orientativa: no es asesoría legal ni un sitio oficial del Estado. "
         "Confirma siempre en la fuente oficial antes de actuar.")


def leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_config(carpeta=None):
    """Lee pesos, sinónimos y etiquetas y deja todo listo para buscar."""
    carpeta = Path(carpeta) if carpeta else SITIO
    pesos = leer_json(carpeta / "pesos.json")
    sinonimos = leer_json(carpeta / "sinonimos.json")
    etiquetas = leer_json(carpeta / "etiquetas.json")
    frases = []
    for clave, expansion in sinonimos["frases"].items():
        k = [raiz(t) for t in normalizar(clave).split()]
        if k:
            frases.append((k, expansion))
    return {"pesos": pesos, "stop": set(pesos["palabras_vacias"]), "frases": frases, "etiquetas": etiquetas}


def cargar_registros(carpeta):
    """Une los cuatro JSON de una carpeta (los que falten se ignoran) y añade `clase`."""
    carpeta = Path(carpeta)
    registros = []
    for archivo, clase in ARCHIVOS.items():
        ruta = carpeta / f"{archivo}.json"
        if ruta.exists():
            for r in leer_json(ruta):
                registros.append({"clase": clase, **r})
    return registros


def cargar_indice(ruta):
    return leer_json(ruta)["registros"]


# ---------- normalización ----------

def normalizar(texto):
    t = unicodedata.normalize("NFD", str(texto).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def raiz(t):
    """Quita plurales simples y una 'e' final: leyes->ley, mujeres->mujer, nombres->nombr."""
    if len(t) > 4 and t.endswith("es"):
        t = t[:-2]
    elif len(t) > 3 and t.endswith("s"):
        t = t[:-1]
    if len(t) > 3 and t.endswith("e"):
        t = t[:-1]
    return t


def tokens(texto, cfg):
    return [raiz(t) for t in normalizar(texto).split() if len(t) >= 2 and t not in cfg["stop"]]


def contiene(a, b):
    """True si la lista b aparece seguida dentro de la lista a."""
    if not b or len(b) > len(a):
        return False
    for i in range(len(a) - len(b) + 1):
        if a[i:i + len(b)] == b:
            return True
    return False


def terminos(consulta, cfg):
    """Devuelve ({término: porcentaje}, términos propios). Propios = 100, sinónimos = 60."""
    crudos = normalizar(consulta).split()
    completos = [raiz(t) for t in crudos]
    propios = []
    for t in crudos:
        if len(t) >= 2 and t not in cfg["stop"] and raiz(t) not in propios:
            propios.append(raiz(t))
    res = {t: 100 for t in propios}
    for clave, expansion in cfg["frases"]:
        if contiene(completos, clave):
            for e in expansion:
                for t in tokens(e, cfg):
                    res.setdefault(t, 60)
    return res, propios


# ---------- fichas ----------

def titulo_de(r):
    c = r["clase"]
    if c == "norma":
        return f"{r['numero']}: {r['titulo']}" if r.get("titulo") else r["numero"]
    if c == "resolucion":
        return r["numero"]
    if c == "canal":
        return r["nombre"]
    return r["titulo"]


def _texto_campo(r, campo, cfg):
    v = r.get(campo)
    if v is None:
        return ""
    if campo == "temas":
        et = cfg["etiquetas"]["temas"]
        return " ".join(f"{et.get(t, '')} {t}" for t in v)
    if campo == "articulos":
        return " ".join(f"{a.get('numero', '')} {a.get('que_dice', '')}" for a in v)
    if isinstance(v, list):
        return " ".join(str(x) for x in v)
    return str(v)


def preparar_docs(registros, cfg):
    docs = []
    for r in registros:
        tok = {}
        for campo in cfg["pesos"]["campos"]:
            t = tokens(_texto_campo(r, campo, cfg), cfg)
            if t:
                tok[campo] = set(t)
        frases = [tokens(k, cfg) for k in (r.get("palabras_clave") or [])]
        docs.append({"reg": r, "tok": tok, "frases": [f for f in frases if f]})
    return docs


def _pasa_regimen(r, regimen):
    regs = r.get("regimenes")
    return not regs or regimen in regs or "todos" in regs


def _puntuar(d, term, propios, cfg):
    pesos = cfg["pesos"]
    total = 0
    for campo, peso in pesos["campos"].items():
        toks = d["tok"].get(campo)
        if not toks:
            continue
        for t, pct in term.items():
            if t in toks:
                total += peso * pct
            elif len(t) >= 4 and any(x.startswith(t) for x in toks):
                total += peso * pct // 2
    if total > 0:
        for kw in d["frases"]:
            if len(kw) >= 2 and contiene(propios, kw):
                total += pesos["frase_clave"]
            elif len(propios) >= 2 and contiene(kw, propios):
                total += pesos["frase_clave"]
    r = d["reg"]
    if r["clase"] == "resolucion" and r.get("precedente") is True:
        total = total * pesos["precedente_pct"] // 100
    if r.get("estado") == "derogada":
        total = total * pesos["derogada_pct"] // 100
    return total


def buscar(docs, consulta, cfg, tema=None, regimen=None, clase=None):
    """Devuelve [(puntaje, registro)] ordenado por puntaje, clase e id."""
    term, propios = terminos(consulta, cfg)
    if not term and not (tema or regimen or clase):
        return []
    salida = []
    for d in docs:
        r = d["reg"]
        if clase and r["clase"] != clase:
            continue
        if tema and tema not in (r.get("temas") or []):
            continue
        if regimen and not _pasa_regimen(r, regimen):
            continue
        p = 0
        if term:
            p = _puntuar(d, term, propios, cfg)
            if p <= 0:
                continue
        salida.append((p, r))
    if term:
        # Fuera lo muy débil frente al mejor resultado de su misma clase
        mejor = {}
        for p, r in salida:
            mejor[r["clase"]] = max(p, mejor.get(r["clase"], 0))
        salida = [(p, r) for p, r in salida if p * 100 >= mejor[r["clase"]] * cfg["pesos"]["corte_pct"]]
    salida.sort(key=lambda x: (-x[0], CLASES.index(x[1]["clase"]), x[1]["id"]))
    return salida


# ---------- Markdown ----------

def _enlace_md(e):
    titulo = str(e["titulo"]).replace("[", "(").replace("]", ")")
    return f"[{titulo}]({e['url']}) ({'oficial' if e.get('oficial') else 'no oficial'})"


def ficha_md(r, et, nivel=3):
    c = r["clase"]
    L = [f"{'#' * nivel} {titulo_de(r)}", ""]
    meta = [et["clases_singular"][c]]
    if c == "resolucion" and r.get("precedente"):
        meta.append("PRECEDENTE")
    if r.get("estado"):
        meta.append(et["estados"].get(r["estado"], r["estado"]))
    v = r.get("verificado")
    meta.append(f"verificada el {v}" if v else "SIN VERIFICAR: confirma en la fuente oficial")
    L.append(f"- {' · '.join(meta)}")
    L.append(f"- id: `{r['id']}`")
    if c == "norma":
        L.append(f"- Resumen: {r['resumen']}")
        for a in r.get("articulos") or []:
            L.append(f"- {a['numero']}: {a['que_dice']}")
    elif c == "resolucion":
        L.append(f"- Asunto: {r['asunto']}")
        L.append(f"- Qué decidió: {r['criterio']}")
        if r.get("a_favor_de"):
            L.append(f"- {et['a_favor_de'].get(r['a_favor_de'], r['a_favor_de'])}")
    elif c == "plazo":
        L.append(f"- Plazo: {r['plazo']}")
        L.append(f"- Desde cuándo: {r['desde_cuando']}")
        bl = r.get("base_legal")
        if bl:
            L.append(f"- Base legal: {'; '.join(bl) if isinstance(bl, list) else bl}")
        if r.get("advertencia"):
            L.append(f"- Ojo: {r['advertencia']}")
    else:
        L.append(f"- Para qué sirve: {r['para_que']}")
        if r.get("cuando_usarlo"):
            L.append(f"- Cuándo usarlo: {r['cuando_usarlo']}")
        if r.get("costo"):
            L.append(f"- Costo: {r['costo']}")
        if r.get("telefono"):
            L.append(f"- Teléfono: {r['telefono']}")
        if r.get("requisitos"):
            L.append(f"- Requisitos: {'; '.join(r['requisitos'])}")
    if r.get("notas"):
        L.append(f"- Notas: {r['notas']}")
    for e in r.get("enlaces") or []:
        L.append(f"- Fuente: {_enlace_md(e)}")
    L.append("")
    return "\n".join(L)
