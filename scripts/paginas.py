"""Plantillas HTML del sitio. Todo texto que viene de los datos pasa por e() (html.escape)."""
import hashlib
import re
from html import escape
from urllib.parse import quote, urlsplit

import nucleo

BASE = nucleo.BASE_URL
# Ruta del sitio dentro del dominio: la 404 se sirve desde cualquier carpeta
RAIZ_404 = urlsplit(BASE).path
NAV = (("derechos", "Derechos", "derechos/index.html"), ("casos", "Casos", "decisiones/index.html"),
       ("denunciar", "Denunciar", "denunciar.html"))
# Las guías, agrupadas como las cuenta la gente. Una guía que no esté aquí sale en "Otras situaciones".
GRUPOS = (
    ("Me quedé sin trabajo", ("despido", "contrato-temporal", "liquidacion")),
    ("No me pagan lo que es", ("sueldo-impago", "horas-extras", "gratificaciones-y-cts", "vacaciones", "afp-y-essalud")),
    ("Me tratan mal", ("hostilidad", "acoso-sexual", "discriminacion", "sindicato")),
    ("Mi salud y mi familia", ("accidente-y-seguridad", "embarazo-y-licencias")),
    ("Mi tipo de trabajo", ("sin-planilla", "trabajo-del-hogar", "tercerizacion", "construccion-civil", "practicantes",
                            "estado-cas")),
)
ORDEN_NECESIDAD = ("urgente", "denunciar", "acoso", "demandar", "orientacion", "seguro-pension", "averiguar")
PORTADA_CASOS = ("rsp-004-2024", "rsp-012-2022", "rsp-024-2024")
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'")
FAVICON = "data:image/svg+xml," + quote(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><path d='M8 3h16a6 6 0 0 1 6 6v9a6 6 0 0 1-6 6h-9l-7 6v-6a6 6 0 0 1-6-6V9a6 6 0 0 1 6-6z' fill='#ff7a59'/>"
    "<path d='M14 7h4l-.6 8h-2.8z M14 17h4v3.500h-4z' fill='#2a1238'/></svg>")


def e(valor):
    return escape(str(valor), quote=True)


def url_web(u):
    return u if isinstance(u, str) and urlsplit(u).scheme in ("http", "https") else None


def externo(url, texto, clase=""):
    """Enlace a otro sitio. El texto ya viene sin escapar."""
    u = url_web(url)
    if not u:
        return e(texto)
    c = f' class="{e(clase)}"' if clase else ""
    return (f'<a{c} href="{e(u)}" rel="noopener noreferrer" target="_blank">{e(texto)}'
            '<span class="fuera" aria-hidden="true"> ↗</span>'
            '<span class="solo-lector"> (abre otro sitio)</span></a>')


def tel_href(telefono):
    """El primer número del texto, solo dígitos: '(01) 411-8000' -> 014118000."""
    m = re.match(r"\s*\+?[\d(][\d\s().-]*", str(telefono or ""))
    n = re.sub(r"\D", "", m.group(0)) if m else ""
    return n if len(n) >= 3 else None


def fecha_txt(f):
    return f"Verificado el {f}" if f else "Sin verificar: confírmalo en la fuente oficial"


def cabeza(titulo, descripcion, ruta, pre=""):
    url = BASE + ruta
    return f"""<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="referrer" content="no-referrer">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_PE">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(url)}">
<link rel="canonical" href="{e(url)}">
<link rel="icon" href="{e(FAVICON)}">
<link rel="stylesheet" href="{pre}estilo.css">"""


def cabecera(pre="", actual=None):
    enlaces = "".join(
        f'<a href="{pre}{href}"' + (' aria-current="page"' if clave == actual else "") + f">{texto}</a>"
        for clave, texto, href in NAV)
    return f"""<a class="saltar" href="#principal">Saltar al contenido</a>
<header class="cabecera">
  <div class="ancho">
    <a class="marca" href="{pre}index.html"><span class="globito" aria-hidden="true">!</span><span>Defensa laboral<span class="pais"> Perú</span></span></a>
    <nav aria-label="Principal">{enlaces}</nav>
  </div>
</header>"""


def pie(pre, generado):
    return f"""<footer class="pie">
  <div class="ancho">
    <p class="pie-grande">Esta página la hace una persona, no el Estado ni SUNAFIL.</p>
    <p><strong>Es orientación, no asesoría legal.</strong> Confirma en la fuente oficial antes de actuar. Los plazos vencen.</p>
    <p>No usa cookies, no mide visitas y no envía lo que escribes.</p>
    <p>Para agentes de IA y programas: <a href="{pre}llms.txt">llms.txt</a> · <a href="{pre}datos/indice.json">datos/indice.json</a> · <a href="{pre}temas/index.md">temas/index.md</a></p>
    <p class="chico">Datos generados el {e(generado)}.</p>
  </div>
</footer>"""


def documento(titulo, descripcion, ruta, cuerpo, generado, pre="", actual=None, guion=True):
    js = f'<script src="{pre}pagina.js"></script>\n' if guion else ""
    return f"""<!DOCTYPE html>
<html lang="es-PE">
<head>
{cabeza(titulo, descripcion, ruta, pre)}
</head>
<body>
{cabecera(pre, actual)}
<main id="principal" class="ancho">
{cuerpo}
</main>
{pie(pre, generado)}
{js}</body>
</html>
"""


def filas_guias(guias, pre):
    """Lista de situaciones como filas grandes."""
    filas = "".join(
        f'<li><a href="{pre}derechos/{e(g["id"])}.html"><span class="fila-texto"><strong>{e(g["etiqueta"])}</strong>'
        f'<span class="fila-sub">{e(g["titulo"])}</span></span><span class="flecha" aria-hidden="true">→</span></a></li>'
        for g in guias)
    return f'<ul class="filas">{filas}</ul>'


def ordenar_guias(guias):
    return sorted(guias, key=lambda g: (g["orden"], g["id"]))


# ---------- inicio ----------

def globos(guias, pre):
    """Cada situación como la diría la persona: un globo de diálogo que lleva a su guía."""
    return ('<ul class="globos">' + "".join(
        f'<li><a href="{pre}derechos/{e(g["id"])}.html">{e(g["etiqueta"])}</a></li>' for g in guias) + "</ul>")


def situaciones_por_grupo(guias, pre, nivel="h3"):
    por_id = {g["id"]: g for g in guias}
    grupos = [(nombre, [por_id.pop(i) for i in ids if i in por_id]) for nombre, ids in GRUPOS]
    grupos.append(("Otras situaciones", list(por_id.values())))
    return '<div class="grupos">' + "".join(
        f'<div class="grupo-situacion"><{nivel}>{e(n)}</{nivel}>{globos(gs, pre)}</div>' for n, gs in grupos if gs) + "</div>"


def bloque_situaciones(guias):
    if not guias:
        return ('<h2 id="h-situaciones">O elige tu caso</h2>\n'
                '<p>Las guías se están preparando. Usa el buscador de arriba.</p>')
    return '<h2 id="h-situaciones">O elige tu caso</h2>\n' + situaciones_por_grupo(guias, "")


def bloque_como():
    return """<section class="como-funciona" aria-labelledby="h-como">
<div class="ancho">
<div class="como-texto"><h2 id="h-como">¿Quieres denunciar y no sabes por dónde?</h2>
<p>Responde tres preguntas. Te damos una sola ruta: a dónde ir primero, qué llevar y qué escribir.</p>
<p class="botones"><a class="boton" href="denunciar.html">Armar mi denuncia</a></p></div>
<ol class="tres">
<li><strong>Cuéntanos tu caso</strong><span>Qué pasó, para quién trabajas y si sigues ahí.</span></li>
<li><strong>Junta tus pruebas</strong><span>Te damos la lista. Un chat o una foto también cuentan.</span></li>
<li><strong>Preséntala</strong><span>Con el enlace directo y un texto listo para copiar.</span></li>
</ol>
</div>
</section>"""


def bloque_casos(resoluciones):
    """Tres decisiones que cualquiera entiende, si ya tienen su pregunta escrita."""
    con = [r for r in resoluciones if r.get("pregunta") and r.get("respuesta") and r.get("verificado")]
    elegidas = [r for i in PORTADA_CASOS for r in con if r["id"] == i] or con[:3]
    if not elegidas:
        return ""
    return ('<section class="ancho" aria-labelledby="h-casos"><h2 id="h-casos">A otros ya les pasó. Esto se decidió</h2>'
            + tarjetas_caso(elegidas, "")
            + '<p><a class="mas" href="decisiones/index.html">Ver todos los casos</a></p></section>')


def origen_caso(r):
    organo = {"tfl": "Tribunal de SUNAFIL", "tc": "Tribunal Constitucional"}.get(
        str(r.get("organo", "")).split("-")[0], "Tribunal Constitucional" if r["id"].startswith("tc-") else "Corte Suprema")
    return f'{organo} · {str(r["fecha"])[:4]}' if r.get("fecha") else organo


def tarjetas_caso(resos, pre):
    return '<ul class="casos">' + "".join(
        f'<li class="caso"><a href="{pre}decisiones/{e(r["id"])}.html">'
        f'<strong class="caso-pregunta">{e(r.get("pregunta") or r["asunto"])}</strong>'
        f'<span class="caso-respuesta">{e(r.get("respuesta") or r["criterio"])}</span>'
        f'<span class="caso-origen">{e(origen_caso(r))}</span></a></li>' for r in resos) + "</ul>"


def bloque_urgente(guias, plazos):
    ids = {g["id"] for g in guias}

    def enlace(gid, texto):
        href = f"derechos/{gid}.html" if gid in ids else "denunciar.html"
        return f'<a href="{href}">{e(texto)}</a>'

    plazo = next((p for p in plazos if p["id"] == "impugnar-despido"), None)
    despido = (f'Para demandar tienes <strong class="cifra">{e(plazo["plazo"])}</strong> desde el despido.'
               if plazo and plazo.get("verificado") else "El plazo para demandar es corto: míralo hoy.")
    return f"""<section class="urgente" aria-labelledby="h-urgente">
<div class="ancho">
<h2 id="h-urgente">Esto no puede esperar</h2>
<ul>
<li><h3>{enlace("despido", "Te despidieron")}</h3><p>{despido}</p></li>
<li><h3>{enlace("acoso-sexual", "Hostigamiento sexual")}</h3><p>La empresa debe darte medidas de protección en un máximo de 3 días hábiles desde tu queja.</p></li>
<li><h3>{enlace("accidente-y-seguridad", "Accidente grave")}</h3><p>Primero atiéndete. Luego deja constancia de lo que pasó y guarda pruebas.</p></li>
</ul>
</div>
</section>"""


def pagina_inicio(plantilla, datos, generado):
    guias = ordenar_guias(datos.get("guias") or [])
    partes = {
        "CABEZA": cabeza("Problemas en el trabajo: tu derecho, tu plazo y dónde reclamar | Defensa laboral Perú",
                         "¿Te despidieron, no te pagan o te acosan? Mira tu derecho, el plazo que tienes y dónde reclamar "
                         "en el Perú, con enlaces a fuentes oficiales.", ""),
        "CABECERA": cabecera("", None),
        "SITUACIONES": bloque_situaciones(guias),
        "URGENTE": bloque_urgente(guias, datos.get("plazos") or []),
        "COMO": bloque_como(),
        "CASOS": bloque_casos(datos.get("resoluciones") or []),
        "PIE": pie("", generado),
    }
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: partes[m.group(1)], plantilla)


# ---------- guía ----------

def enlace_ficha(ficha, articulo=None):
    """'Fuente oficial: D.S. ..., art. 34' con el enlace oficial de la ficha."""
    nombre = ficha.get("nombre_comun") or ficha.get("numero") or ficha.get("titulo") or ficha.get("nombre") or ficha["id"]
    art = nucleo.con_articulo(articulo)
    texto = f"{nombre}, {art}" if art else nombre
    en = nucleo.enlace_principal(ficha)
    if not en:
        return e(texto)
    rotulo = "Fuente oficial" if en.get("oficial") else "Fuente no oficial"
    aviso = "" if ficha.get("verificado") else ' <span class="sin-verificar">(sin verificar)</span>'
    return f"{rotulo}: {externo(en['url'], texto)}{aviso}"


def tarjeta_plazo(p):
    base = p.get("base_legal")
    base = "; ".join(base) if isinstance(base, list) else base
    en = nucleo.enlace_principal(p)
    adv = (f'<details><summary>Ojo con este plazo</summary><p>{e(p["advertencia"])}</p></details>'
           if p.get("advertencia") else "")
    rotulo = "Fuente oficial" if en.get("oficial") else "Fuente no oficial"
    largo = " largo" if len(p["plazo"]) > 30 else ""
    return (f'<div class="un-plazo"><h3>{e(p["titulo"])}</h3><p class="plazo-grande{largo}">{e(p["plazo"])}</p>'
            f'<p><strong>Se cuenta:</strong> {e(p["desde_cuando"])}</p>{adv}'
            f'<p class="fuente">{rotulo}: {externo(en["url"], base or en["titulo"])}. '
            f'{e(fecha_txt(p.get("verificado")))}.</p></div>')


def boton_canal(c):
    """(url del botón, texto, es_oficial)."""
    directo = url_web(c.get("enlace_directo"))
    if directo:
        host = urlsplit(directo).hostname or ""
        oficial = host.endswith(".gob.pe") or any(x["url"] == directo and x["oficial"] for x in c["enlaces"])
        return directo, c.get("accion") or "Ir al portal", oficial
    en = nucleo.enlace_principal(c)
    return en["url"], c.get("accion") or "Ir al portal", bool(en.get("oficial"))


def botones_canal(c):
    url, texto, oficial = boton_canal(c)
    partes = [externo(url, texto, "boton")]
    if c.get("telefono"):
        n = tel_href(c["telefono"])
        partes.append(f'<a class="boton secundario" href="tel:{n}">Llamar: {e(c["telefono"])}</a>' if n
                      else f'<span>Teléfono: {e(c["telefono"])}</span>')
    chip = '<span class="chip">Sitio oficial</span>' if oficial else '<span class="chip alerta">Sitio no oficial</span>'
    return f'<p class="botones">{"".join(partes)}</p><p class="chico">{chip} {e(fecha_txt(c.get("verificado")))}</p>'


def lista_pasos(pasos):
    """Cada paso puede ser texto o {titulo, detalle}."""
    return '<ol class="pasos">' + "".join(
        f'<li><strong>{e(p["titulo"])}</strong><p>{e(p["detalle"])}</p></li>' if isinstance(p, dict)
        else f"<li><p>{e(p)}</p></li>" for p in pasos) + "</ol>"


def resumen_canal(c):
    pasos = f'<details><summary>Cómo hacerlo</summary>{lista_pasos(c["pasos"])}</details>' if c.get("pasos") else ""
    return (f'<li class="canal"><h3><a href="../denunciar.html#{e(c["id"])}">{e(c["nombre"])}</a></h3>'
            f'<p>{e(c.get("resumen") or c["para_que"])}</p>{botones_canal(c)}{pasos}</li>')


def pagina_guia(g, por_id, generado):
    pre = "../"
    fichas = lambda clave: [por_id[i] for i in g.get(clave) or []]
    plazos, canales, normas, resos = fichas("plazos"), fichas("canales"), fichas("normas"), fichas("resoluciones")
    citadas = plazos + canales + normas + resos + [por_id[f["id"]] for d in g["derechos"] for f in d["fuentes"]]
    sin = sorted({x["id"] for x in citadas if not x.get("verificado")})

    L = [f'<nav class="migas" aria-label="Migas"><a href="../index.html">Inicio</a> › <a href="index.html">Tus derechos</a> '
         f'› <span aria-current="page">{e(g["etiqueta"])}</span></nav>',
         f'<p class="globo-propio">{e(g["etiqueta"])}</p>',
         f'<h1>{e(g["titulo"])}</h1>', f'<p class="en-corto">{e(g["en_corto"])}</p>',
         f'<p class="botones"><a class="boton" href="../denunciar.html#caso={e(g["id"])}">Ver a dónde ir, paso a paso</a></p>']
    if sin:
        L.append(f'<p class="ojo">Algunas fuentes de esta guía aún no están verificadas ({len(sin)}). '
                 'Confírmalas antes de actuar.</p>')
    if g.get("alerta") or plazos:
        # Una alerta que no habla de plazos (pedir auxilio, avisar por escrito) es lo primero que hay que leer
        titulo = "Tu plazo" if not g.get("alerta") or re.search(r"plazo|días", g["alerta"]) else "Lo primero"
        L.append('<section class="tu-plazo" aria-labelledby="h-plazo"><h2 id="h-plazo">'
                 + titulo + "</h2>")
        if g.get("alerta"):
            L.append(f'<p class="alerta">{e(g["alerta"])}</p>')
        L += [tarjeta_plazo(p) for p in plazos]
        L.append("</section>")

    L.append('<h2>Qué hacer, paso a paso</h2><ol class="pasos">')
    L += [f'<li><h3>{e(p["titulo"])}</h3><p>{e(p["detalle"])}</p></li>' for p in g["pasos"]]
    L.append("</ol>")

    if g["pruebas"]:
        casillas = "".join(f'<li><label><input type="checkbox" autocomplete="off"> <span>{e(x)}</span></label></li>'
                           for x in g["pruebas"])
        L.append(f'<h2>Guarda estas pruebas</h2><ul class="pruebas">{casillas}</ul>'
                 '<p class="chico">Las marcas no se guardan: si cierras la página, se borran.</p>')
    L.append('<h2>Tus derechos</h2><ul class="derechos">')
    for d in g["derechos"]:
        fuentes = "".join(f'<span class="fuente">{enlace_ficha(por_id[f["id"]], f.get("articulo"))}</span>' for f in d["fuentes"])
        L.append(f'<li><p>{e(d["texto"])}</p><p class="fuentes-derecho">{fuentes}</p></li>')
    L.append("</ul>")

    if canales:
        L.append('<h2>Dónde reclamar</h2><ul class="canales">' + "".join(resumen_canal(c) for c in canales) + "</ul>")
    casos = [por_id[i] for i in dict.fromkeys(g.get("casos") or g["resoluciones"]) if por_id[i].get("pregunta")][:4]
    if casos:
        L.append("<h2>Casos parecidos al tuyo</h2>" + tarjetas_caso(casos, pre))
    if normas or resos:
        L.append(f'<details class="leyes"><summary>Leyes y resoluciones ({len(normas) + len(resos)})</summary><ul>')
        for x in normas:
            L.append(f'<li><p><strong>{e(x.get("nombre_comun") or x["numero"])}</strong>. {e(x["resumen"])}</p>'
                     f'<p class="fuente">{enlace_ficha(x)}</p></li>')
        for x in resos:
            L.append(f'<li><p><strong>{e(x["numero"])}</strong>. {e(x["criterio"])}</p>'
                     f'<p class="fuente">{enlace_ficha(x)}</p></li>')
        L.append("</ul></details>")
    if g["relacionadas"]:
        L.append("<h2>También te puede servir</h2>" + filas_guias([por_id[i] for i in g["relacionadas"]], pre))
    L.append('<p class="botones solo-js" hidden><button type="button" id="compartir">Compartir</button>'
             '<button type="button" id="imprimir" class="secundario">Imprimir</button>'
             '<span id="aviso-compartir" role="status" aria-live="polite"></span></p>')
    L.append(f'<p class="chico">Guía: {e(fecha_txt(g.get("verificado")))}. Orientación, no asesoría legal.</p>')

    return documento(f'{g["titulo"]} | Defensa laboral Perú', g["en_corto"], f'derechos/{g["id"]}.html',
                     "\n".join(L), generado, pre, "derechos")


# ---------- todos los derechos ----------

def tabla_comparacion(c, por_id):
    regs = c["regimenes"]
    opciones = "".join(f'<option value="{i}">{e(r["nombre"])}</option>' for i, r in enumerate(regs))
    cab = "".join(f'<th scope="col" data-col="{i}">{e(r["nombre"])}<span class="quien">{e(r["quien"])}</span></th>'
                  for i, r in enumerate(regs))
    filas, fuentes = [], []
    for f in c["filas"]:
        enlaces = " · ".join(enlace_ficha(por_id[x["id"]], x.get("articulo")).replace("Fuente oficial: ", "")
                             for x in f["fuentes"])
        fuentes.append(f'<li><strong>{e(f["derecho"])}:</strong> {enlaces}</li>')
        celdas = "".join(f'<td data-col="{i}">{e(f["celdas"].get(r["id"], "Sin dato"))}</td>'
                         for i, r in enumerate(regs))
        filas.append(f'<tr><th scope="row">{e(f["derecho"])}</th>{celdas}</tr>')
    nota = f'<p>{e(c["nota"])}</p>' if c.get("nota") else ""
    return f"""<section aria-labelledby="h-comparar">
<h2 id="h-comparar">Según tu tipo de trabajo</h2>
{nota}
<p class="elegir solo-js" hidden><label for="regimen-tabla">¿Cuál es tu caso?</label> <select id="regimen-tabla" autocomplete="off">{opciones}</select></p>
<div class="tabla" role="region" aria-labelledby="h-comparar" tabindex="0">
<table id="comparacion"><thead><tr><th scope="col">Derecho</th>{cab}</tr></thead>
<tbody>{"".join(filas)}</tbody></table>
</div>
<details><summary>Fuentes oficiales de esta tabla</summary><ul>{"".join(fuentes)}</ul></details>
<p class="chico">{e(fecha_txt(c.get("verificado")))}.</p>
</section>"""


def pagina_derechos(datos, por_id, generado):
    guias = ordenar_guias(datos.get("guias") or [])
    L = ["<h1>¿Qué te está pasando?</h1>",
         "<p>Elige lo que te pasa. Cada guía dice tus derechos, tu plazo, qué hacer y dónde reclamar.</p>",
         situaciones_por_grupo(guias, "../", "h2") if guias else "<p>Las guías se están preparando.</p>"]
    if datos.get("comparacion"):
        L.append(tabla_comparacion(datos["comparacion"], por_id))
    return documento("Tus derechos laborales, situación por situación | Defensa laboral Perú",
                     "Guías cortas sobre despido, sueldos, vacaciones, horas extras, acoso y más, y qué cambia según tu "
                     "tipo de trabajo en el Perú.", "derechos/", "\n".join(L), generado, "../", "derechos")


def pagina_404(generado):
    cuerpo = f"""<h1>No encontramos esa página</h1>
<p>Puede que el enlace haya cambiado.</p>
<p class="botones"><a class="boton" href="{RAIZ_404}index.html">Ir al buscador</a>
<a class="boton secundario" href="{RAIZ_404}denunciar.html">Dónde denunciar</a></p>"""
    return documento("Página no encontrada | Defensa laboral Perú", "La página que buscas no existe.", "404.html",
                     cuerpo, generado, RAIZ_404, None, guion=False)


# ---------- todo ----------

def escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def generar(salida, sitio, datos, et, generado):
    por_id = {r["id"]: r for a in nucleo.ARCHIVOS for r in datos.get(a) or []}
    relaciones = nucleo.relacionar(datos)
    guias = [dict(g, casos=relaciones.get(g["id"], {}).get("casos")) for g in ordenar_guias(datos.get("guias") or [])]
    plantilla = (sitio / "index.html").read_text(encoding="utf-8")
    escribir(salida / "index.html", pagina_inicio(plantilla, datos, generado))
    escribir(salida / "derechos" / "index.html", pagina_derechos(datos, por_id, generado))
    for g in guias:
        escribir(salida / "derechos" / f"{g['id']}.html", pagina_guia(g, por_id, generado))
    import denunciar  # aquí: denunciar usa las plantillas de este archivo
    denunciar.generar(salida, datos, et, por_id, generado)
    escribir(salida / "404.html", pagina_404(generado))
    rutas = ["", "derechos/", *(f"derechos/{g['id']}.html" for g in guias), "denunciar.html"]
    import decisiones  # aquí: decisiones usa las plantillas de este archivo
    rutas += decisiones.generar(salida, datos, et, generado)
    escribir(salida / "sitemap.xml",
             '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             + "".join(f"<url><loc>{e(BASE + r)}</loc><lastmod>{generado}</lastmod></url>\n" for r in rutas)
             + "</urlset>\n")
    escribir(salida / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    versionar(salida, sitio)


def versionar(salida, sitio):
    """Agrega ?v=... a estilos y código: así nadie ve la página nueva con el estilo viejo guardado en su navegador."""
    h = hashlib.sha256()
    for f in sorted(sitio.iterdir()) + sorted((salida / "datos").glob("*.json")):
        if f.suffix in (".css", ".js", ".json", ".svg"):
            h.update(f.read_bytes())
    v = h.hexdigest()[:10]
    for html in salida.rglob("*.html"):
        t = html.read_text(encoding="utf-8")
        html.write_text(re.sub(r'((?:href|src)="[^":]*(?:estilo\.css|buscador\.js|pagina\.js|denunciar\.js|gente\.svg))"', rf'\1?v={v}"', t),
                        encoding="utf-8")
