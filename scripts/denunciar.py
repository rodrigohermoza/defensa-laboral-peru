"""denunciar.html: asistente de 3 preguntas, "Tu ruta", borrador local y todos los canales.

Las rutas se escriben en data/manual/rutas.json. Aquí se resuelven (guía x tipo de empleador) y se
publican en datos/rutas.json, así sitio/denunciar.js solo consulta una tabla.
"""
import hashlib
import json

import nucleo
import paginas
from paginas import e

TIPOS = ("privado", "micro", "estado", "hogar")
TIPOS_BASE = ("privado", "estado", "hogar")
BORRADORES = (None, "denuncia", "consulta", "carta")
# Con el plazo corriendo, un despido nunca empieza por una denuncia
DENUNCIAS_INSPECCION = ("sunafil-denuncia-virtual", "sunafil-denuncia-presencial", "gobierno-regional-microempresa")
MODOS = {"internet": "Por internet", "telefono": "Por teléfono", "presencial": "En persona"}
OPCIONES_TIPO = (("privado", "Una empresa"), ("micro", "Una microempresa (hasta 10 trabajadores)"),
                 ("estado", "El Estado"), ("hogar", "Una casa (trabajo del hogar)"), ("nose", "No sé"))


def cargar_rutas():
    return nucleo.leer_json(nucleo.MANUAL / "rutas.json")


# ---------- rutas ----------

def _sustituir(rutas, tipo, ruta):
    cambios = (rutas.get("sustituir") or {}).get(tipo) or {}
    nueva = dict(ruta, canales=[cambios.get(c["id"], c) for c in ruta["canales"]])
    if ruta.get("si_ya_no"):
        nueva["si_ya_no"] = _sustituir(rutas, tipo, ruta["si_ya_no"])
    return nueva


def resolver(rutas, guia, tipo, sigue=True):
    """La ruta de una guía para un tipo de empleador. La microempresa hereda la de empresa privada."""
    propias = (rutas.get("excepciones") or {}).get(guia) or {}
    ruta = propias.get(tipo)
    if ruta is None:
        base = "privado" if tipo == "micro" else tipo
        ruta = propias.get(base) or (rutas.get("por_defecto") or {}).get(base)
        if ruta is None:
            return None
        ruta = _sustituir(rutas, tipo, ruta)
    if not sigue and ruta.get("si_ya_no"):
        return ruta["si_ya_no"]
    return ruta


def validar(rutas, guias, canales):
    """guias: ids de guías. canales: fichas de canales. Devuelve una lista de errores."""
    errores = []
    guias = set(guias)
    publico = {c["id"]: set(c.get("publico") or ["todos"]) for c in canales}

    def revisar_canal(c, tipo, donde):
        if not isinstance(c, dict) or c.get("id") not in publico:
            errores.append(f"{donde}: el canal {c.get('id') if isinstance(c, dict) else c!r} no existe")
            return
        p = "privado" if tipo == "micro" else tipo
        if not publico[c["id"]] & {p, "todos"}:
            errores.append(f"{donde}: el canal '{c['id']}' no atiende al público '{tipo}'")
        t = c.get("por_que")
        if not isinstance(t, str) or not t.strip() or len(t) > 120:
            errores.append(f"{donde}: 'por_que' de '{c['id']}' debe tener de 1 a 120 caracteres")

    def revisar(ruta, tipo, donde):
        if not isinstance(ruta, dict) or not isinstance(ruta.get("canales"), list) or not 1 <= len(ruta["canales"]) <= 3:
            errores.append(f"{donde}: la ruta necesita de 1 a 3 canales")
            return
        ids = [c.get("id") for c in ruta["canales"] if isinstance(c, dict)]
        if len(ids) != len(set(ids)):
            errores.append(f"{donde}: canal repetido")
        if ruta.get("borrador") not in BORRADORES:
            errores.append(f"{donde}: 'borrador' desconocido")
        for c in ruta["canales"]:
            revisar_canal(c, tipo, donde)
        if "si_ya_no" in ruta:
            revisar(ruta["si_ya_no"], tipo, donde + ".si_ya_no")

    for tipo in TIPOS_BASE:
        revisar((rutas.get("por_defecto") or {}).get(tipo), tipo, f"por_defecto.{tipo}")
    for gid, propias in (rutas.get("excepciones") or {}).items():
        if gid not in guias:
            errores.append(f"excepciones.{gid}: no hay una guía con ese id")
        for tipo, ruta in propias.items():
            if tipo not in TIPOS:
                errores.append(f"excepciones.{gid}: tipo '{tipo}' desconocido")
            else:
                revisar(ruta, tipo, f"excepciones.{gid}.{tipo}")
    for tipo, cambios in (rutas.get("sustituir") or {}).items():
        for c in cambios.values():
            revisar_canal(c, tipo, f"sustituir.{tipo}")
    for gid, tipo in (rutas.get("tipo_fijo") or {}).items():
        if gid not in guias or tipo not in TIPOS:
            errores.append(f"tipo_fijo.{gid}: guía o tipo desconocido")
    for cid in (rutas.get("emergencia") or {}).get("canales") or []:
        if cid not in publico:
            errores.append(f"emergencia: el canal '{cid}' no existe")
    if errores:
        return errores
    for gid in sorted(guias):
        for tipo in TIPOS:
            for sigue in (True, False):
                ruta = resolver(rutas, gid, tipo, sigue)
                if not ruta or not ruta.get("canales"):
                    errores.append(f"{gid} x {tipo}: sin ruta")
                    continue
                if gid == "despido" and ruta["canales"][0]["id"] in DENUNCIAS_INSPECCION:
                    errores.append(f"despido x {tipo}: no puede empezar por una denuncia")
    return errores


# ---------- datos para el JS ----------

def pasos_de(c):
    """Acepta pasos como texto o como {titulo, detalle}."""
    salida = []
    for p in c.get("pasos") or []:
        if isinstance(p, dict):
            salida.append({"titulo": p.get("titulo") or "", "detalle": p.get("detalle") or ""})
        else:
            salida.append({"titulo": str(p), "detalle": ""})
    return salida


def canal_js(c):
    url, texto, oficial = paginas.boton_canal(c)
    return {"id": c["id"], "nombre": c["nombre"], "resumen": c.get("resumen") or c["para_que"],
            "url": paginas.url_web(url), "accion": texto, "oficial": oficial,
            "telefono": c.get("telefono"), "tel": paginas.tel_href(c.get("telefono")),
            "costo": c.get("costo"), "gratis": c.get("gratis"),
            "modo": [MODOS[m] for m in c.get("modo") or [] if m in MODOS],
            "ten_a_mano": c.get("ten_a_mano") or c.get("requisitos") or [], "pasos": pasos_de(c),
            "no_sirve_para": c.get("no_sirve_para"), "que_pasa_despues": c.get("que_pasa_despues"),
            "si_no_responden": c.get("si_no_responden"), "seguimiento": paginas.url_web(c.get("seguimiento")), "verificado": paginas.fecha_txt(c.get("verificado"))}


def _plazos_de(ids, tipo, por_id):
    salida = []
    for pid in dict.fromkeys(ids):
        p = por_id.get(pid)
        if not p:
            continue
        regs = set(p.get("regimenes") or ["todos"])
        aviso = None
        if tipo == "estado" and not regs & {"cas", "publico", "todos"}:
            continue  # los plazos del sector privado no valen para el Estado
        if tipo == "hogar" and not regs & {"hogar", "todos"}:
            aviso = "Este plazo es del régimen general. Confirma si vale para tu caso."
        en = nucleo.enlace_principal(p) or {}
        salida.append({"clave": pid == "impugnar-despido", "titulo": p["titulo"], "plazo": p["plazo"], "desde": p["desde_cuando"],
                       "ojo": p.get("advertencia"), "aviso": aviso, "url": paginas.url_web(en.get("url")),
                       "verificado": paginas.fecha_txt(p.get("verificado"))})
    return salida


def datos_js(datos, por_id, rutas):
    guias = paginas.ordenar_guias(datos.get("guias") or [])
    canales = {c["id"]: c for c in datos.get("canales") or []}
    preguntas = {p["id"]: p for p in datos.get("preguntas") or []}
    guia_estado = por_id.get(rutas.get("guia_estado")) or {}

    def limpia(ruta):
        if not ruta:
            return None
        return {"borrador": ruta.get("borrador"),
                "canales": [c for c in ruta["canales"] if c["id"] in canales]}

    def respuestas(clave):
        return [{"pregunta": preguntas[i]["pregunta"], "respuesta": preguntas[i]["respuesta"]}
                for i in rutas.get(clave) or [] if i in preguntas]

    salida = {}
    for g in guias:
        tipos = {}
        for tipo in TIPOS:
            # En el Estado, el plazo para discutir una decisión es propio: se toma de su guía
            propio = tipo == "estado" and g["id"] in (rutas.get("estado_con_plazo_propio") or [])
            ids = list(g.get("plazos") or []) + (list(guia_estado.get("plazos") or []) if propio else [])
            tipos[tipo] = {"si": limpia(resolver(rutas, g["id"], tipo, True)),
                           "no": limpia(resolver(rutas, g["id"], tipo, False)),
                           "plazos": _plazos_de(ids, tipo, por_id),
                           "alerta": guia_estado.get("alerta") if propio else g.get("alerta")}
        salida[g["id"]] = {"etiqueta": g["etiqueta"], "titulo": g["titulo"], "pruebas": g.get("pruebas") or [],
                           "fijo": (rutas.get("tipo_fijo") or {}).get(g["id"]), "rutas": tipos}
    usados = {c["id"] for g in salida.values() for t in g["rutas"].values()
              for k in ("si", "no") if t[k] for c in t[k]["canales"]}
    return {"guias": salida, "canales": {i: canal_js(canales[i]) for i in sorted(usados)},
            "respuestas": {"si": respuestas("preguntas_si_sigue"), "no": respuestas("preguntas_si_no")}}


def volcar(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n"


# ---------- HTML ----------

def _opcion(valor, texto):
    return f'<li><button type="button" class="opcion" data-valor="{e(valor)}">{e(texto)}</button></li>'


def _pregunta(n, titulo, cuerpo):
    return (f'<div class="pregunta" data-paso="{n}" hidden><h2 tabindex="-1">{e(titulo)}</h2>{cuerpo}</div>')


def asistente(guias, version):
    por_id = {g["id"]: g for g in guias}
    grupos = [(n, [por_id.pop(i) for i in ids if i in por_id]) for n, ids in paginas.GRUPOS]
    grupos.append(("Otras situaciones", list(por_id.values())))
    q1 = '<div class="grupos">' + "".join(
        f'<div class="grupo-situacion"><h3>{e(n)}</h3><ul class="opciones">'
        + "".join(_opcion(g["id"], g["etiqueta"]) for g in gs) + "</ul></div>" for n, gs in grupos if gs) + "</div>"
    q2 = '<ul class="opciones">' + "".join(_opcion(k, v) for k, v in OPCIONES_TIPO) + "</ul>"
    q3 = '<ul class="opciones">' + _opcion("si", "Sí, sigo ahí") + _opcion("no", "No, ya no") + "</ul>"
    return (f'<section id="asistente" class="asistente" data-datos="datos/rutas.json?v={version}" '
            'aria-label="Asistente para saber dónde ir" hidden>'
            '<p class="progreso" role="status" aria-live="polite"></p>'
            + _pregunta(1, "¿Qué te pasó?", q1) + _pregunta(2, "¿Para quién trabajas?", q2)
            + _pregunta(3, "¿Sigues trabajando ahí?", q3)
            + '<p class="botones"><button type="button" class="atras secundario" hidden>Atrás</button></p>'
              '<div class="ruta" hidden></div>' + formulario() + "</section>")


def _campo(clave, etiqueta, area=False, tipo="text"):
    control = (f'<textarea id="b-{clave}" rows="4" autocomplete="off"></textarea>' if area
               else f'<input id="b-{clave}" type="{tipo}" autocomplete="off">')
    return f'<p class="campo"><label for="b-{clave}">{e(etiqueta)}</label>{control}</p>'


def formulario():
    """Sin atributos name: el formulario no tiene nada que enviar."""
    return ('<section class="borrador" aria-labelledby="h-borrador" hidden>'
            '<h3 id="h-borrador">Escribe tu denuncia</h3>'
            '<p class="privacidad">Es opcional. Lo que escribes <strong>no se envía ni se guarda</strong>: '
            'si cierras la página, se borra. Cópialo tú donde lo necesites.</p>'
            '<form id="borrador-form" autocomplete="off">'
            + _campo("empresa", "Nombre de la empresa o empleador") + _campo("ruc", "RUC (si lo sabes)")
            + _campo("direccion", "Dirección donde trabajas o trabajabas") + _campo("cargo", "Tu puesto o cargo")
            + _campo("fechas", "Fechas (cuándo entraste, cuándo pasó, cuándo saliste)")
            + _campo("hechos", "Qué pasó", True) + _campo("pido", "Qué pides", True)
            + '</form>'
              '<h4 id="h-vista">Así queda</h4><p class="cuenta" aria-live="off" hidden></p><pre class="borrador-vista" tabindex="0" aria-labelledby="h-vista"></pre>'
              '<p class="botones"><button type="button" class="copiar-descripcion" hidden>Copiar para el formulario</button>'
              '<button type="button" class="copiar-borrador secundario">Copiar todo</button>'
              '<span class="aviso-borrador" role="status" aria-live="polite"></span></p></section>')


def peligro(datos, por_id, rutas):
    cfg = rutas.get("emergencia") or {}
    canales = [por_id[i] for i in cfg.get("canales") or [] if i in por_id]
    alerta = (por_id.get(cfg.get("alerta_de_guia")) or {}).get("alerta")
    if not canales and not alerta:
        return ""
    items = "".join(f'<li><h3><a href="#{e(c["id"])}">{e(c["nombre"])}</a></h3>'
                    f'<p>{e(c.get("resumen") or c["para_que"])}</p>{paginas.botones_canal(c)}</li>' for c in canales)
    texto = f'<p class="alerta">{e(alerta)}</p>' if alerta else ""
    return (f'<details class="peligro"><summary>Estoy en peligro ahora</summary>{texto}'
            f'<ul class="canales">{items}</ul></details>')


def sin_js(guias, por_id, rutas):
    filas = []
    for g in guias:
        tipo = (rutas.get("tipo_fijo") or {}).get(g["id"], "privado")
        ruta = resolver(rutas, g["id"], tipo) or {"canales": []}
        primero = next((c for c in ruta["canales"] if c["id"] in por_id), None)
        paso = (f': primero <a href="#{e(primero["id"])}">{e(por_id[primero["id"]]["nombre"])}</a>. '
                f'<span class="por-que">{e(primero["por_que"])}.</span>' if primero else "")
        filas.append(f'<li><a href="derechos/{e(g["id"])}.html"><strong>{e(g["etiqueta"])}</strong></a>{paso}</li>')
    if not filas:
        return ""
    return ('<section class="primer-paso" aria-labelledby="h-primero"><h2 id="h-primero">Por dónde empezar</h2>'
            f'<ul>{"".join(filas)}</ul></section>')


def _lista(titulo, textos):
    if not textos:
        return ""
    return f"<h5>{e(titulo)}</h5><ul>" + "".join(f"<li>{e(x)}</li>" for x in textos) + "</ul>"


def tarjeta(c):
    publico = c.get("publico") or ["todos"]
    necesidad = c.get("necesidad") or ["orientacion"]
    chips = [MODOS[m] for m in c.get("modo") or [] if m in MODOS]
    if c.get("gratis") is True:
        chips.insert(0, "Gratis")
    L = [f'<article class="canal-entero" id="{e(c["id"])}" data-publico="{e(" ".join(publico))}" '
         f'data-necesidad="{e(" ".join(necesidad))}">',
         f'<details><summary><span class="canal-nombre">{e(c["nombre"])}</span> '
         f'<span class="canal-resumen">{e(c.get("resumen") or c["para_que"])}</span></summary>',
         f'<p class="entidad">{e(c["entidad"])}</p>']
    if chips:
        L.append('<p class="chips">' + " ".join(f'<span class="chip">{e(x)}</span>' for x in chips) + "</p>")
    L.append(f'<p>{e(c["para_que"])}</p>')
    for clave, nombre in (("cuando_usarlo", "Cuándo usarlo"), ("no_sirve_para", "No sirve para"),
                          ("costo", "Costo"), ("horario", "Horario")):
        if c.get(clave):
            L.append(f"<p><strong>{nombre}:</strong> {e(c[clave])}</p>")
    L.append(paginas.botones_canal(c))
    L.append(_lista("Qué necesitas", c.get("requisitos") or c.get("ten_a_mano")))
    pasos = pasos_de(c)
    if pasos:
        L.append("<h5>Pasos</h5>" + paginas.lista_pasos(c["pasos"]))
    for clave, nombre in (("que_pasa_despues", "Qué pasa después"), ("si_no_responden", "Si no te responden")):
        if c.get(clave):
            L.append(f"<h5>{nombre}</h5><p>{e(c[clave])}</p>")
    if c.get("seguimiento"):
        L.append(f'<p>{paginas.externo(c["seguimiento"], "Ver cómo va mi denuncia")}</p>')
    if c.get("notas"):
        L.append(f'<p class="notas">{e(c["notas"])}</p>')
    L.append('<ul class="fuentes">' + "".join(
        f'<li>{"Fuente oficial" if x["oficial"] else "Fuente no oficial"}: {paginas.externo(x["url"], x["titulo"])}</li>'
        for x in c["enlaces"]) + "</ul></details></article>")
    return "".join(L)


def pagina(datos, et, por_id, generado, rutas=None, version="0"):
    rutas = cargar_rutas() if rutas is None else rutas
    guias = paginas.ordenar_guias(datos.get("guias") or [])
    canales = datos.get("canales") or []
    preguntas = datos.get("preguntas") or []
    necesidades = et["necesidades"]
    L = ["<h1>Vamos paso a paso</h1>",
         '<p class="en-corto">Responde 3 preguntas y te decimos a dónde ir primero, qué llevar y qué escribir.</p>',
         peligro(datos, por_id, rutas), asistente(guias, version), sin_js(guias, por_id, rutas),
         '<section class="todos-canales" aria-labelledby="h-todos"><h2 id="h-todos">Todos los canales</h2>']
    for nec in paginas.ORDEN_NECESIDAD:
        grupo = [c for c in canales if (c.get("necesidad") or ["orientacion"])[0] == nec]
        if grupo:
            L.append(f'<section class="grupo-canales" aria-labelledby="g-{nec}"><h3 id="g-{nec}">{e(necesidades[nec])}</h3>'
                     + "".join(tarjeta(c) for c in grupo) + "</section>")
    L.append("</section>")
    L.append("""<aside class="distingue"><h2>¿Denunciar o demandar?</h2>
<p><strong>Denunciar</strong> es pedir a la inspección (SUNAFIL) que revise a la empresa. Puede ordenarle que corrija y multarla, pero la multa no es para ti.</p>
<p><strong>Demandar</strong> es pedirle a un juez que ordene pagarte o devolverte tu puesto.</p>
<p>Puedes hacer las dos cosas. Si te despidieron de una empresa privada, tienes 30 días naturales para demandar y la denuncia no detiene ese plazo.</p></aside>""")
    if preguntas:
        L.append('<section class="preguntas" aria-labelledby="h-preguntas"><h2 id="h-preguntas">Preguntas frecuentes</h2>')
        for p in preguntas:
            fuentes = "".join(f'<p class="fuente">{paginas.enlace_ficha(por_id[f["id"]], f.get("articulo"))}</p>'
                              for f in p["fuentes"])
            L.append(f'<details id="p-{e(p["id"])}"><summary>{e(p["pregunta"])}</summary><p>{e(p["respuesta"])}</p>'
                     f'{fuentes}<p class="chico">{e(paginas.fecha_txt(p.get("verificado")))}</p></details>')
        L.append("</section>")
    html = paginas.documento(
        "Dónde denunciar y cómo hacerlo | Defensa laboral Perú",
        "Portales, teléfonos y pasos para denunciar, demandar o pedir orientación por problemas de trabajo "
        "en el Perú.", "denunciar.html", "\n".join(L), generado, "", "denunciar")
    return html.replace("</body>", '<script src="denunciar.js"></script>\n</body>')


def generar(salida, datos, et, por_id, generado, rutas=None):
    rutas = cargar_rutas() if rutas is None else rutas
    texto = volcar(datos_js(datos, por_id, rutas))
    paginas.escribir(salida / "datos" / "rutas.json", texto)
    version = hashlib.sha256(texto.encode()).hexdigest()[:10]
    paginas.escribir(salida / "denunciar.html", pagina(datos, et, por_id, generado, rutas, version))
