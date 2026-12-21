"""Plantillas HTML del sitio. Todo texto que viene de los datos pasa por e() (html.escape)."""
import hashlib
import re
from html import escape
from urllib.parse import quote, urlsplit

import nucleo

BASE = nucleo.BASE_URL
# Ruta del sitio dentro del dominio: la 404 se sirve desde cualquier carpeta
RAIZ_404 = urlsplit(BASE).path
NAV = (("buscar", "Buscar", "index.html"), ("derechos", "Tus derechos", "derechos/index.html"),
       ("denunciar", "Dónde denunciar", "denunciar.html"))
ORDEN_NECESIDAD = ("urgente", "denunciar", "acoso", "demandar", "orientacion", "seguro-pension", "averiguar")
RADIOS_NECESIDAD = ORDEN_NECESIDAD[1:]
# La única tarjeta que se muestra desplegada al llegar: la denuncia más común
ABIERTA = "sunafil-denuncia-virtual"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'")
FAVICON = "data:image/svg+xml," + quote(
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='#ffc91f'/>"
    "<path d='M13 6h6l-1 14h-4z M13 23h6v5h-6z' fill='#14181f'/></svg>")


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
    <a class="marca" href="{pre}index.html">Defensa laboral Perú</a>
    <nav aria-label="Principal">{enlaces}</nav>
    <p class="independiente">Página independiente. No es del Estado ni de SUNAFIL.</p>
  </div>
</header>"""


def pie(pre, generado):
    return f"""<footer class="pie">
  <div class="ancho">
    <p><strong>Es orientación, no asesoría legal.</strong> Confirma en la fuente oficial antes de actuar. Los plazos vencen.</p>
    <p>La hace una persona, no el Estado. No usa cookies, no mide visitas y no envía lo que escribes.</p>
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

def bloque_situaciones(guias):
    if not guias:
        return ('<h2 id="h-situaciones">¿Qué te pasó?</h2>\n'
                '<p>Las guías se están preparando. Usa el buscador de arriba.</p>')
    destacadas = [g for g in guias if g["destacada"]] or guias
    return ('<h2 id="h-situaciones">¿Qué te pasó?</h2>\n' + filas_guias(destacadas, "")
            + f'\n<p><a class="mas" href="derechos/index.html">Ver todas las situaciones ({len(guias)})</a></p>')


def bloque_urgente(guias, plazos):
    ids = {g["id"] for g in guias}

    def enlace(gid, texto):
        href = f"derechos/{gid}.html" if gid in ids else "denunciar.html"
        return f'<a href="{href}">{e(texto)}</a>'

    plazo = next((p for p in plazos if p["id"] == "impugnar-despido"), None)
    despido = (f'Para demandar tienes <strong class="cifra">{e(plazo["plazo"])}</strong> desde el despido.'
               if plazo and plazo.get("verificado") else "El plazo para demandar es corto: míralo hoy.")
    return f"""<section class="urgente" aria-labelledby="h-urgente">
<h2 id="h-urgente">Tres cosas que no pueden esperar</h2>
<ul>
<li><h3>{enlace("despido", "Te despidieron")}</h3><p>{despido}</p></li>
<li><h3>{enlace("acoso-sexual", "Hostigamiento sexual")}</h3><p>La empresa debe darte medidas de protección en un máximo de 3 días hábiles desde tu queja.</p></li>
<li><h3>{enlace("accidente-y-seguridad", "Accidente grave")}</h3><p>Primero atiéndete. Luego deja constancia de lo que pasó y guarda pruebas.</p></li>
</ul>
</section>"""


def bloque_accesos(canales):
    # Uno por cada necesidad principal, no los cuatro primeros del archivo
    elegidos = []
    for nec in ("denunciar", "orientacion", "demandar", "acoso"):
        c = next((c for c in canales if (c.get("necesidad") or [""])[0] == nec), None)
        if c:
            elegidos.append(c)
    botones = "".join(
        f'<li><a href="denunciar.html#{e(c["id"])}"><span class="fila-texto"><strong>{e(c["nombre"])}</strong></span>'
        '<span class="flecha" aria-hidden="true">→</span></a></li>'
        for c in elegidos or canales[:4])
    return f"""<section aria-labelledby="h-donde">
<h2 id="h-donde">Dónde denunciar o pedir ayuda</h2>
<ul class="filas">{botones}</ul>
<p><a class="mas" href="denunciar.html">Ver todos los canales y cómo usarlos</a></p>
</section>"""


def pagina_inicio(plantilla, datos, generado):
    guias = ordenar_guias(datos.get("guias") or [])
    partes = {
        "CABEZA": cabeza("Problemas en el trabajo: tu derecho, tu plazo y dónde reclamar | Defensa laboral Perú",
                         "¿Te despidieron, no te pagan o te acosan? Mira tu derecho, el plazo que tienes y dónde reclamar "
                         "en el Perú, con enlaces a fuentes oficiales.", ""),
        "CABECERA": cabecera("", "buscar"),
        "SITUACIONES": bloque_situaciones(guias),
        "URGENTE": bloque_urgente(guias, datos.get("plazos") or []),
        "ACCESOS": bloque_accesos(datos.get("canales") or []),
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
    return "<ol>" + "".join(f"<li>{e(p)}</li>" for p in pasos) + "</ol>"


def resumen_canal(c):
    pasos = f'<details><summary>Cómo hacerlo</summary>{lista_pasos(c["pasos"])}</details>' if c.get("pasos") else ""
    return (f'<li class="canal"><h3><a href="../denunciar.html#{e(c["id"])}">{e(c["nombre"])}</a></h3>'
            f'<p>{e(c["para_que"])}</p>{botones_canal(c)}{pasos}</li>')


def pagina_guia(g, por_id, generado):
    pre = "../"
    fichas = lambda clave: [por_id[i] for i in g.get(clave) or []]
    plazos, canales, normas, resos = fichas("plazos"), fichas("canales"), fichas("normas"), fichas("resoluciones")
    citadas = plazos + canales + normas + resos + [por_id[f["id"]] for d in g["derechos"] for f in d["fuentes"]]
    sin = sorted({x["id"] for x in citadas if not x.get("verificado")})

    L = [f'<nav class="migas" aria-label="Migas"><a href="../index.html">Inicio</a> › <a href="index.html">Tus derechos</a> '
         f'› <span aria-current="page">{e(g["etiqueta"])}</span></nav>',
         f'<h1>{e(g["titulo"])}</h1>', f'<p class="en-corto">{e(g["en_corto"])}</p>']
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

    L.append('<h2>Tus derechos</h2><ul class="derechos">')
    for d in g["derechos"]:
        fuentes = "".join(f'<p class="fuente">{enlace_ficha(por_id[f["id"]], f.get("articulo"))}</p>' for f in d["fuentes"])
        L.append(f'<li><p>{e(d["texto"])}</p>{fuentes}</li>')
    L.append("</ul>")

    L.append('<h2>Qué hacer, paso a paso</h2><ol class="pasos">')
    L += [f'<li><h3>{e(p["titulo"])}</h3><p>{e(p["detalle"])}</p></li>' for p in g["pasos"]]
    L.append("</ol>")

    if g["pruebas"]:
        casillas = "".join(f'<li><label><input type="checkbox" autocomplete="off"> <span>{e(x)}</span></label></li>'
                           for x in g["pruebas"])
        L.append(f'<h2>Guarda estas pruebas</h2><ul class="pruebas">{casillas}</ul>'
                 '<p class="chico">Las marcas no se guardan: si cierras la página, se borran.</p>')
    if canales:
        L.append('<h2>Dónde reclamar</h2><ul class="canales">' + "".join(resumen_canal(c) for c in canales) + "</ul>")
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
    L = ["<h1>Tus derechos en el trabajo</h1>",
         "<p>Elige lo que te pasa. Cada guía dice tus derechos, tu plazo, qué hacer y dónde reclamar.</p>",
         filas_guias(guias, "../") if guias else "<p>Las guías se están preparando.</p>"]
    if datos.get("comparacion"):
        L.append(tabla_comparacion(datos["comparacion"], por_id))
    return documento("Tus derechos laborales, situación por situación | Defensa laboral Perú",
                     "Guías cortas sobre despido, sueldos, vacaciones, horas extras, acoso y más, y qué cambia según tu "
                     "tipo de trabajo en el Perú.", "derechos/", "\n".join(L), generado, "../", "derechos")


# ---------- denunciar ----------

def tarjeta_canal(c, abierta=False):
    publico = c.get("publico") or ["todos"]
    necesidad = c.get("necesidad") or ["orientacion"]
    L = [f'<article class="canal-entero" id="{e(c["id"])}" data-publico="{e(" ".join(publico))}" '
         f'data-necesidad="{e(" ".join(necesidad))}">',
         f'<h3>{e(c["nombre"])}</h3><p class="entidad">{e(c["entidad"])}</p>', f'<p>{e(c["para_que"])}</p>']
    if c.get("cuando_usarlo"):
        L.append(f'<p><strong>Cuándo usarlo:</strong> {e(c["cuando_usarlo"])}</p>')
    L.append(botones_canal(c))
    L.append(f'<details class="como"{" open" if abierta else ""}><summary>Cómo hacerlo, paso a paso</summary>')
    for clave, nombre in (("costo", "Costo"), ("horario", "Horario")):
        if c.get(clave):
            L.append(f"<p><strong>{nombre}:</strong> {e(c[clave])}</p>")
    if c.get("requisitos"):
        L.append("<h4>Qué necesitas</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in c["requisitos"]) + "</ul>")
    if c.get("pasos"):
        L.append("<h4>Pasos</h4>" + lista_pasos(c["pasos"]))
    if c.get("que_pasa_despues"):
        L.append(f'<h4>Qué pasa después</h4><p>{e(c["que_pasa_despues"])}</p>')
    if c.get("notas"):
        L.append(f'<p class="notas">{e(c["notas"])}</p>')
    L.append('<ul class="fuentes">' + "".join(
        f'<li>{"Fuente oficial" if x["oficial"] else "Fuente no oficial"}: {externo(x["url"], x["titulo"])}</li>'
        for x in c["enlaces"]) + "</ul></details></article>")
    return "".join(L)


def radios(nombre, leyenda, opciones):
    items = "".join(f'<label><input type="radio" name="{nombre}" value="{e(k)}" autocomplete="off"> '
                    f'<span>{e(v)}</span></label>' for k, v in opciones)
    return f"<fieldset><legend>{e(leyenda)}</legend>{items}</fieldset>"


def pagina_denunciar(datos, et, por_id, generado):
    canales = datos.get("canales") or []
    preguntas = datos.get("preguntas") or []
    necesidades = et["necesidades"]
    L = ["<h1>Dónde denunciar y cómo hacerlo</h1>",
         '<form id="orientador" class="orientador solo-js" hidden>',
         radios("publico", "¿Para quién trabajas?", et["publicos"].items()),
         radios("necesidad", "¿Qué necesitas?", [(k, necesidades[k]) for k in RADIOS_NECESIDAD]),
         '<button type="reset" class="secundario">Ver todos</button></form>',
         '<p id="cuantos" class="estado" role="status" aria-live="polite"></p>',
         """<aside class="distingue"><h2>¿Denunciar o demandar?</h2>
<p><strong>Denunciar</strong> es pedir a la inspección (SUNAFIL) que revise a la empresa. Puede ordenarle que corrija y multarla, pero la multa no es para ti.</p>
<p><strong>Demandar</strong> es pedirle a un juez que ordene pagarte o devolverte tu puesto.</p>
<p>Puedes hacer las dos cosas. Si te despidieron, tienes 30 días naturales para demandar y la denuncia no detiene ese plazo.</p></aside>"""]
    for nec in ORDEN_NECESIDAD:
        grupo = [c for c in canales if (c.get("necesidad") or ["orientacion"])[0] == nec]
        if grupo:
            L.append(f'<section class="grupo-canales" aria-labelledby="g-{nec}"><h2 id="g-{nec}">{e(necesidades[nec])}</h2>'
                     + "".join(tarjeta_canal(c, c["id"] == ABIERTA) for c in grupo) + "</section>")
    if preguntas:
        L.append('<section aria-labelledby="h-preguntas"><h2 id="h-preguntas">Preguntas frecuentes</h2>')
        for p in preguntas:
            fuentes = "".join(f'<p class="fuente">{enlace_ficha(por_id[f["id"]], f.get("articulo"))}</p>'
                              for f in p["fuentes"])
            L.append(f'<details id="p-{e(p["id"])}"><summary>{e(p["pregunta"])}</summary><p>{e(p["respuesta"])}</p>'
                     f'{fuentes}<p class="chico">{e(fecha_txt(p.get("verificado")))}</p></details>')
        L.append("</section>")
    return documento("Dónde denunciar y cómo hacerlo | Defensa laboral Perú",
                     "Portales, teléfonos y pasos para denunciar, demandar o pedir orientación por problemas de trabajo "
                     "en el Perú.", "denunciar.html", "\n".join(L), generado, "", "denunciar")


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
    guias = ordenar_guias(datos.get("guias") or [])
    plantilla = (sitio / "index.html").read_text(encoding="utf-8")
    escribir(salida / "index.html", pagina_inicio(plantilla, datos, generado))
    escribir(salida / "derechos" / "index.html", pagina_derechos(datos, por_id, generado))
    for g in guias:
        escribir(salida / "derechos" / f"{g['id']}.html", pagina_guia(g, por_id, generado))
    escribir(salida / "denunciar.html", pagina_denunciar(datos, et, por_id, generado))
    escribir(salida / "404.html", pagina_404(generado))
    rutas = ["", "derechos/", *(f"derechos/{g['id']}.html" for g in guias), "denunciar.html"]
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
        if f.suffix in (".css", ".js", ".json"):
            h.update(f.read_bytes())
    v = h.hexdigest()[:10]
    for html in salida.rglob("*.html"):
        t = html.read_text(encoding="utf-8")
        html.write_text(re.sub(r'((?:href|src)="[^":]*(?:estilo\.css|buscador\.js|pagina\.js))"', rf'\1?v={v}"', t),
                        encoding="utf-8")
