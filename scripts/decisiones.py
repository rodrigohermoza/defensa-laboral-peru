"""Páginas de decisiones: decisiones/index.html y decisiones/<id>.html. HTML sin JavaScript.

Todo texto que viene de los datos pasa por e(). No se agrega ningún dato que no esté en las fichas.
"""
import nucleo
from paginas import documento, e, enlace_ficha, escribir, externo, fecha_txt, filas_guias, tarjetas_caso

PRE = "../"


def _por_id(datos):
    return {r["id"]: r for a in nucleo.ARCHIVOS for r in datos.get(a) or []}


def _ordenar(resos):
    """Primero las que tienen pregunta y los precedentes; luego las más nuevas."""
    resos = sorted(resos, key=lambda r: r["id"])
    resos.sort(key=lambda r: str(r.get("fecha") or ""), reverse=True)
    resos.sort(key=lambda r: (r.get("estado") == "derogada", not r.get("pregunta"), not r.get("precedente")))
    return resos


def agrupar(resos, et):
    """[(tema, nombre, [decisiones])]: cada decisión sale una sola vez, bajo su tema principal."""
    grupos = []
    for tema, nombre in et["temas"].items():
        suyas = [r for r in resos if r["temas"][0] == tema]
        if suyas:
            grupos.append((tema, nombre, _ordenar(suyas)))
    return grupos


def pagina_lista(datos, et, generado):
    grupos = agrupar(datos.get("resoluciones") or [], et)
    L = ["<h1>Casos ya decididos</h1>",
         '<p class="en-corto">El Tribunal de SUNAFIL revisa las multas que pone la inspección del trabajo. '
         "Sus precedentes obligan a los inspectores, no a los jueces.</p>",
         "<p>También hay sentencias de jueces y del Tribunal Constitucional; cada una dice de dónde viene.</p>"]
    if not grupos:
        L.append("<p>Todavía no hay decisiones.</p>")
    else:
        L.append('<nav class="indice-temas" aria-label="Temas"><ul>' + "".join(
            f'<li><a href="#tema-{e(t)}">{e(n)}</a></li>' for t, n, _ in grupos) + "</ul></nav>")
    for tema, nombre, resos in grupos:
        L.append(f'<section class="tema-casos" id="tema-{e(tema)}" aria-labelledby="h-{e(tema)}">'
                 f'<h2 id="h-{e(tema)}">{e(nombre)}</h2>{tarjetas_caso(resos, PRE)}</section>')
    return documento("Casos ya decididos sobre problemas de trabajo | Defensa laboral Perú",
                     "Preguntas comunes del trabajo respondidas con decisiones del Tribunal de SUNAFIL y sentencias "
                     "del Perú, con enlace oficial.", "decisiones/", "\n".join(L), generado, PRE, "casos", guion=False)


def _veredicto(respuesta):
    return nucleo.normalizar(respuesta).split(" ")[0]


def pagina_decision(r, por_id, et, generado, relaciones=None):
    """`relaciones` es la salida de nucleo.relacionar; si falta, se calcula con lo que hay en por_id."""
    if relaciones is None:
        relaciones = nucleo.relacionar(_datos_de(por_id))
    rel = relaciones.get(r["id"], {})
    titulo = r.get("pregunta") or r["asunto"]
    organo = et["organos"].get(r["organo"], r["organo"])
    L = ['<nav class="migas" aria-label="Migas"><a href="../index.html">Inicio</a> › <a href="index.html">Casos</a> '
         f'› <span aria-current="page">{e(r["numero"])}</span></nav>',
         '<article class="decision">',
         f"<h1>{e(titulo)}</h1>"]
    if r.get("estado") == "derogada":
        L.append('<p class="ojo">Esta decisión está derogada: ya no la uses.</p>')
    if r.get("respuesta"):
        L.append(f'<p class="respuesta-grande" data-veredicto="{e(_veredicto(r["respuesta"]))}">{e(r["respuesta"])}</p>')
    meta = [e(organo)]
    if r.get("fecha"):
        meta.append(e(str(r["fecha"])[:4]))
    meta.append('<span class="chip">Precedente obligatorio</span>' if r.get("precedente")
                else "No es precedente obligatorio")
    L.append(f'<p class="caso-origen">{" · ".join(meta)}</p>')

    L.append("<h2>Qué pasó y qué se decidió</h2>")
    if r.get("pregunta"):
        L.append(f'<p>{e(r["asunto"])}</p>')
    L.append(f'<p>{e(r["criterio"])}</p>')
    if r.get("a_favor_de") and r["a_favor_de"] != "no-aplica":
        L.append(f'<p class="chico">Sentido: {e(et["a_favor_de"].get(r["a_favor_de"], r["a_favor_de"]))}.</p>')
    if r.get("te_sirve"):
        L.append(f'<h2>Para qué te sirve</h2><p class="te-sirve">{e(r["te_sirve"])}</p>')

    normas = [por_id[i] for i in rel.get("normas") or [] if i in por_id]
    if normas:
        L.append('<h2>La ley que aplica</h2><ul class="normas-caso">' + "".join(
            f'<li><p><strong>{e(n.get("nombre_comun") or n["numero"])}</strong>. {e(n["resumen"])}</p>'
            f'<p class="fuente">{enlace_ficha(n)}</p></li>' for n in normas) + "</ul>")
    guias = [por_id[i] for i in rel.get("guias") or [] if i in por_id]
    if guias:
        L.append("<h2>Si te pasa esto</h2>" + filas_guias(guias, PRE))
    parecidas = [por_id[i] for i in rel.get("relacionadas") or [] if i in por_id]
    if parecidas:
        L.append("<h2>Casos parecidos</h2>" + tarjetas_caso(parecidas, PRE))

    L.append("<h2>La decisión oficial</h2>")
    L.append(f'<p>{e(r["numero"])}</p><ul class="fuentes">' + "".join(
        f'<li>{"Fuente oficial" if x["oficial"] else "Fuente no oficial"}: {externo(x["url"], x["titulo"])}</li>'
        for x in r["enlaces"]) + "</ul>")
    L.append(f'<p class="chico">Estado: {e(et["estados"].get(r["estado"], r["estado"]))}. '
             f'{e(fecha_txt(r.get("verificado")))}.</p>')
    if r.get("notas"):
        L.append(f'<p class="notas">{e(r["notas"])}</p>')
    L.append("</article>")
    descripcion = f"{r.get('respuesta') or r['asunto']} {r['numero']}"
    return documento(f"{titulo} ({r['numero']}) | Defensa laboral Perú", descripcion, f"decisiones/{r['id']}.html",
                     "\n".join(L), generado, PRE, "casos", guion=False)


def _datos_de(por_id):
    """Reconstruye {archivo: fichas} desde {id: ficha}, para cuando solo se tiene por_id."""
    datos = {a: [] for a in ("guias", "resoluciones", "normas")}
    for r in por_id.values():
        if "en_corto" in r:
            datos["guias"].append(r)
        elif "criterio" in r:
            datos["resoluciones"].append(r)
        elif "resumen" in r:
            datos["normas"].append(r)
    return datos


def generar(salida, datos, et, generado):
    """Escribe las páginas y devuelve las rutas para el sitemap. Llamar antes de versionar()."""
    por_id = _por_id(datos)
    relaciones = nucleo.relacionar(datos)
    escribir(salida / "decisiones" / "index.html", pagina_lista(datos, et, generado))
    rutas = ["decisiones/"]
    for r in sorted(datos.get("resoluciones") or [], key=lambda r: r["id"]):
        escribir(salida / "decisiones" / f"{r['id']}.html", pagina_decision(r, por_id, et, generado, relaciones))
        rutas.append(f"decisiones/{r['id']}.html")
    return rutas
