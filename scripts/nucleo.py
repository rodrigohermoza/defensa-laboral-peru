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
CLASES = ("guia", "plazo", "canal", "norma", "resolucion")
# Archivos cuyas fichas entran en el buscador
ARCHIVOS = {"normas": "norma", "resoluciones": "resolucion", "canales": "canal", "plazos": "plazo", "guias": "guia"}
# Archivos de contenido que solo se muestran en las páginas
EXTRAS = ("preguntas", "comparacion")
BASE_URL = "https://rodrigohermoza.github.io/defensa-laboral-peru/"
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
            frases.append((k, expansion, _excepciones(sinonimos, clave)))
    return {"pesos": pesos, "stop": set(pesos["palabras_vacias"]), "frases": frases, "etiquetas": etiquetas,
            "claves": list(sinonimos["frases"]), "vocab": {}}


def _excepciones(sinonimos, clave):
    """Palabras que, si aparecen en la consulta, anulan esa frase ("cuanto me toca")."""
    return [raiz(t) for t in sinonimos.get("excepto", {}).get(clave, [])]


def cargar_registros(carpeta):
    """Une los JSON de fichas de una carpeta (los que falten se ignoran) y añade `clase`."""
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


def _a_una_letra(a, b):
    """True si a y b se diferencian en una sola letra (cambiada, sobrante o faltante)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < len(a) and i < len(b) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1:] == b[i + 1:]
    if len(a) > len(b):
        return a[i + 1:] == b[i:]
    return a[i:] == b[i + 1:]


def corregir(palabra, cfg):
    """Error de tipeo: palabra de 6 letras o más que no existe en las fichas y está a una letra de otra que sí."""
    vocab = cfg.get("vocab") or {}
    if len(palabra) < 6 or not palabra.isalpha() or palabra in cfg["stop"] or palabra in vocab:
        return palabra
    if any(v.startswith(palabra) for v in vocab):
        return palabra
    opciones = [(-n, v) for v, n in vocab.items() if _a_una_letra(palabra, v)]
    return min(opciones)[1] if opciones else palabra


def terminos(consulta, cfg):
    """Devuelve ({término: porcentaje}, términos propios). Propios = 100, sinónimos = 60."""
    crudos = [corregir(t, cfg) for t in normalizar(consulta).split()]
    completos = [raiz(t) for t in crudos]
    propios = []
    for t in crudos:
        if len(t) >= 2 and t not in cfg["stop"] and raiz(t) not in propios:
            propios.append(raiz(t))
    res = {t: 100 for t in propios}
    for clave, expansion, excepto in cfg["frases"]:
        if contiene(completos, clave) and not any(x in completos for x in excepto):
            for e in expansion:
                for t in tokens(e, cfg):
                    res.setdefault(t, 60)
    return res, propios


# ---------- fichas ----------

def titulo_de(r):
    c = r["clase"]
    if c == "guia":
        return r["titulo"]
    if c == "norma":
        return f"{r['numero']}: {r['titulo']}" if r.get("titulo") else r["numero"]
    if c == "resolucion":
        return r["numero"]
    if c == "canal":
        return r["nombre"]
    return r["titulo"]


def claves_de(r):
    """palabras_clave y frases: las dos son "como lo diría una persona"."""
    return [*(r.get("palabras_clave") or []), *(r.get("frases") or [])]


def _texto_campo(r, campo, cfg):
    if campo == "resumen" and r.get("para_que"):
        return ""  # el resumen de un canal repite su para_que
    v = claves_de(r) if campo == "palabras_clave" else r.get(campo)
    if v is None:
        return ""
    if campo == "temas":
        et = cfg["etiquetas"]["temas"]
        return " ".join(f"{et.get(t, '')} {t}" for t in v)
    if isinstance(v, list):
        partes = []
        for x in v:
            if isinstance(x, dict):
                partes += [str(x[k]) for k in ("numero", "que_dice", "texto", "titulo", "detalle") if x.get(k)]
            else:
                partes.append(str(x))
        return " ".join(partes)
    return str(v)


def preparar_docs(registros, cfg):
    docs = []
    vocab = {}
    for r in registros:
        tok = {}
        for campo in cfg["pesos"]["campos"]:
            texto = _texto_campo(r, campo, cfg)
            for w in normalizar(texto).split():
                vocab[w] = vocab.get(w, 0) + 1
            t = tokens(texto, cfg)
            if t:
                tok[campo] = set(t)
        frases = [tokens(k, cfg) for k in claves_de(r)]
        todos = set().union(*tok.values()) if tok else set()
        docs.append({"reg": r, "tok": tok, "todos": todos, "frases": [f for f in frases if f]})
    for clave in cfg["claves"]:
        for w in normalizar(clave).split():
            vocab[w] = vocab.get(w, 0) + 1
    cfg["vocab"] = vocab
    return docs


def _pasa_regimen(r, regimen):
    regs = r.get("regimenes")
    return not regs or regimen in regs or "todos" in regs


def _esta(t, toks):
    """2 = palabra exacta, 1 = empieza igual (4 letras o más), 0 = no está."""
    if t in toks:
        return 2
    if len(t) >= 4 and any(x.startswith(t) for x in toks):
        return 1
    return 0


def _rareza(docs, term):
    """Peso entero por término: cuantas menos fichas lo tienen, más vale (1, 2, 3...)."""
    res = {}
    for t in term:
        df = sum(1 for d in docs if _esta(t, d["todos"]))
        res[t] = (len(docs) // max(df, 1)).bit_length() or 1
    return res


def _puntuar(d, term, propios, rareza, cfg):
    pesos = cfg["pesos"]
    total = 0
    for campo, peso in pesos["campos"].items():
        toks = d["tok"].get(campo)
        if not toks:
            continue
        for t, pct in term.items():
            hay = _esta(t, toks)
            if hay:
                total += peso * pct * rareza[t] * hay // 2
    if total > 0:
        for kw in d["frases"]:
            if ((len(kw) >= 2 and contiene(propios, kw)) or (len(propios) >= 2 and contiene(kw, propios))
                    or (len(propios) == 1 and kw == propios)):
                total += pesos["frase_clave"]
        # Premia a las fichas que cubren más de lo que escribió la persona
        if len(propios) > 1:
            cubiertos = sum(1 for t in propios if _esta(t, d["todos"]))
            total = total * (cubiertos + 1) // (len(propios) + 1)
    r = d["reg"]
    if r["clase"] == "resolucion" and r.get("precedente") is True:
        total = total * pesos["precedente_pct"] // 100
    if r["clase"] == "guia":
        total = total * pesos["guia_pct"] // 100
    if r.get("estado") == "derogada":
        total = total * pesos["derogada_pct"] // 100
    return total


# Campos que dicen de qué trata una ficha
CAMPOS_FUERTES = ("palabras_clave", "etiqueta", "titulo", "nombre", "nombre_comun", "pregunta", "temas", "asunto")


def dudosa(docs, consulta, cfg):
    """True si la consulta parece no ser de trabajo: no activa sinónimos, nada puntúa alto y la mitad o más de sus
    palabras no nombran nada de lo que tratan las fichas. No cambia los resultados: solo avisa."""
    term, propios = terminos(consulta, cfg)
    if not propios or any(p < 100 for p in term.values()):
        return False
    # Si algo coincidió con fuerza, se le cree
    if any(p >= cfg["pesos"]["dudosa_tope"] for p, _ in buscar(docs, consulta, cfg)):
        return False
    hallados = sum(1 for t in propios
                   if any(c in d["tok"] and _esta(t, d["tok"][c]) for d in docs for c in CAMPOS_FUERTES))
    return 2 * hallados <= len(propios)


def buscar(docs, consulta, cfg, tema=None, regimen=None, clase=None):
    """Devuelve [(puntaje, registro)] ordenado por puntaje, clase e id."""
    term, propios = terminos(consulta, cfg)
    if not term and not (tema or regimen or clase):
        return []
    rareza = _rareza(docs, term)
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
            p = _puntuar(d, term, propios, rareza, cfg)
            if p <= 0:
                continue
        salida.append((p, r))
    if term and salida:
        # Fuera lo muy débil frente al mejor de su clase y frente al mejor de todos
        mejor = {}
        for p, r in salida:
            mejor[r["clase"]] = max(p, mejor.get(r["clase"], 0))
        tope = max(mejor.values())
        pct, pct_total = cfg["pesos"]["corte_pct"], cfg["pesos"]["corte_total_pct"]
        salida = [(p, r) for p, r in salida
                  if p * 100 >= mejor[r["clase"]] * pct and p * 100 >= tope * pct_total]
    salida.sort(key=lambda x: (-x[0], CLASES.index(x[1]["clase"]), x[1]["id"]))
    return salida


# ---------- relaciones (se calculan al construir) ----------

# Tema de procedimiento: casi todo lo toca, así que no sirve para decir que dos cosas se parecen
TEMAS_GENERICOS = frozenset({"inspeccion-y-denuncia"})
MAX_CASOS = 6
# Los que entran solo por compartir tema rellenan hasta aquí, no más
MAX_CASOS_POR_TEMA = 3
MAX_PARECIDAS = 3


def _unicos(lista):
    return list(dict.fromkeys(lista))


def _mismo_regimen(r, g):
    a, b = set(r.get("regimenes") or []), set(g.get("regimenes") or [])
    return not a or not b or "todos" in a or "todos" in b or bool(a & b)


def relacionar(datos):
    """Une guías, decisiones y normas. Devuelve {id: {campo: [ids]}}; siempre da lo mismo con los mismos datos.

    guía: `casos`. decisión: `relacionadas`, `guias`, `normas`. norma: `casos`, `guias`.
    """
    guias = sorted(datos.get("guias") or [], key=lambda g: (g["orden"], g["id"]))
    resos = sorted(datos.get("resoluciones") or [], key=lambda r: r["id"])
    normas = sorted(datos.get("normas") or [], key=lambda n: n["id"])
    ids_guia = {g["id"] for g in guias}
    ids_norma = {n["id"] for n in normas}

    df = {}
    for r in resos:
        for t in set(r.get("temas") or []):
            df[t] = df.get(t, 0) + 1
    rareza = {t: (len(resos) // n).bit_length() or 1 for t, n in df.items()}

    def temas(x):
        return set(x.get("temas") or []) - TEMAS_GENERICOS

    def valor(r, comunes):
        return (10 * sum(rareza.get(t, 1) for t in comunes) + (5 if r.get("precedente") else 0)
                + (3 if r.get("a_favor_de") == "trabajador" else 0))

    vivas = [r for r in resos if r.get("estado") != "derogada"]
    salida = {}
    for r in resos:
        de_guias = [i for i in r.get("guias") or [] if i in ids_guia]
        de_guias += [g["id"] for g in guias if r["id"] in (g.get("resoluciones") or [])]
        salida[r["id"]] = {"guias": _unicos(de_guias),
                           "normas": _unicos(i for i in r.get("normas") or [] if i in ids_norma)}

    for g in guias:
        candidatas = []
        for r in vivas:
            comunes = temas(r) & temas(g)
            if r["id"] in (g.get("resoluciones") or []):
                nivel = 3
            elif g["id"] in (r.get("guias") or []):
                nivel = 2
            elif (r.get("temas") or [None])[0] in comunes and _mismo_regimen(r, g):
                # Solo por tema: tiene que ser el tema principal de la decisión
                nivel = 1
            else:
                continue
            candidatas.append((-nivel, -valor(r, comunes), r["id"]))
        casos = []
        for nivel, _, rid in sorted(candidatas):
            if len(casos) >= (MAX_CASOS_POR_TEMA if nivel == -1 else MAX_CASOS):
                break
            casos.append(rid)
        salida[g["id"]] = {"casos": casos}

    for r in resos:
        parecidas = []
        for o in vivas:
            if o["id"] == r["id"]:
                continue
            comunes = temas(r) & temas(o)
            g_comunes = set(salida[r["id"]]["guias"]) & set(salida[o["id"]]["guias"])
            if not comunes and not g_comunes:
                continue
            n_comunes = set(salida[r["id"]]["normas"]) & set(salida[o["id"]]["normas"])
            parecidas.append((-(valor(o, comunes) + 8 * len(g_comunes) + 4 * len(n_comunes)), o["id"]))
        salida[r["id"]]["relacionadas"] = [i for _, i in sorted(parecidas)[:MAX_PARECIDAS]]

    for n in normas:
        casos = [r["id"] for r in vivas if n["id"] in (r.get("normas") or [])]
        citan = [g["id"] for g in guias if n["id"] in (g.get("normas") or [])
                 or any(f.get("id") == n["id"] for d in g.get("derechos") or [] for f in d.get("fuentes") or [])]
        salida[n["id"]] = {"casos": casos, "guias": citan}
    return salida


# ---------- Markdown ----------

def _enlace_md(e):
    titulo = str(e["titulo"]).replace("[", "(").replace("]", ")")
    return f"[{titulo}]({e['url']}) ({'oficial' if e.get('oficial') else 'no oficial'})"


def enlace_principal(r):
    """El primer enlace oficial de una ficha (o el primero que haya)."""
    enl = r.get("enlaces") or []
    for e in enl:
        if e.get("oficial"):
            return e
    return enl[0] if enl else None


def con_articulo(articulo):
    if not articulo:
        return ""
    return f"art. {articulo}" if str(articulo)[:1].isdigit() else str(articulo)


def _guia_md(r, L, fichas):
    L.append(f"- Página: {BASE_URL}derechos/{r['id']}.html")
    L.append(f"- En corto: {r['en_corto']}")
    if r.get("alerta"):
        L.append(f"- Ojo: {r['alerta']}")
    for d in r.get("derechos") or []:
        L.append(f"- Tu derecho: {d['texto']}")
        for f in d.get("fuentes") or []:
            x = (fichas or {}).get(f["id"])
            e = enlace_principal(x) if x else None
            art = con_articulo(f.get("articulo"))
            ref = f"`{f['id']}`" + (f", {art}" if art else "")
            if x and not x.get("verificado"):
                ref += " (SIN VERIFICAR)"
            L.append(f"  - Fuente: {ref}" + (f" {_enlace_md(e)}" if e else ""))
    for i, p in enumerate(r.get("pasos") or [], 1):
        L.append(f"- Paso {i}: {p['titulo']}. {p['detalle']}")
    if r.get("pruebas"):
        L.append(f"- Guarda estas pruebas: {'; '.join(r['pruebas'])}")
    for clave, nombre in (("plazos", "Plazos"), ("canales", "Dónde reclamar"), ("normas", "Normas"),
                          ("resoluciones", "Resoluciones")):
        if r.get(clave):
            L.append(f"- {nombre}: {', '.join(f'`{i}`' for i in r[clave])}")


def ficha_md(r, et, nivel=3, fichas=None):
    """`fichas` ({id: ficha}) permite poner el enlace oficial de cada fuente citada por una guía."""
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
    if c == "guia":
        _guia_md(r, L, fichas)
    elif c == "norma":
        L.append(f"- Resumen: {r['resumen']}")
        for a in r.get("articulos") or []:
            L.append(f"- {a['numero']}: {a['que_dice']}")
    elif c == "resolucion":
        if r.get("pregunta"):
            L.append(f"- Pregunta: {r['pregunta']}")
        if r.get("respuesta"):
            L.append(f"- Respuesta corta: {r['respuesta']}")
        if r.get("te_sirve"):
            L.append(f"- Para qué sirve: {r['te_sirve']}")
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
        for i, p in enumerate(r.get("pasos") or [], 1):
            L.append(f"- Paso {i}: " + (f"{p['titulo']}. {p['detalle']}" if isinstance(p, dict) else p))
        if r.get("no_sirve_para"):
            L.append(f"- No sirve para: {r['no_sirve_para']}")
        if r.get("horario"):
            L.append(f"- Horario: {r['horario']}")
        if r.get("que_pasa_despues"):
            L.append(f"- Qué pasa después: {r['que_pasa_despues']}")
        if r.get("enlace_directo"):
            L.append(f"- {r.get('accion') or 'Ir al portal'}: {r['enlace_directo']}")
    if r.get("notas"):
        L.append(f"- Notas: {r['notas']}")
    for e in r.get("enlaces") or []:
        L.append(f"- Fuente: {_enlace_md(e)}")
    L.append("")
    return "\n".join(L)
