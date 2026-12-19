"use strict";
/* Buscador de Defensa laboral Perú.
   El núcleo (normalizar, terminos, buscar) es espejo de scripts/nucleo.py: mismos pesos, enteros, mismo orden.
   Todo corre en el navegador; no se envía nada. */
(function (global) {
  const CLASES = ["plazo", "norma", "resolucion", "canal"];

  // ---------- núcleo ----------
  function normalizar(t) {
    return String(t).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, " ").trim();
  }
  function partir(t) { return t ? t.split(" ") : []; }

  function raiz(t) {
    if (t.length > 4 && t.endsWith("es")) t = t.slice(0, -2);
    else if (t.length > 3 && t.endsWith("s")) t = t.slice(0, -1);
    if (t.length > 3 && t.endsWith("e")) t = t.slice(0, -1);
    return t;
  }

  function tokens(texto, cfg) {
    return partir(normalizar(texto)).filter(t => t.length >= 2 && !cfg.stop.has(t)).map(raiz);
  }

  function contiene(a, b) {
    if (!b.length || b.length > a.length) return false;
    for (let i = 0; i <= a.length - b.length; i++) {
      let ok = true;
      for (let j = 0; j < b.length; j++) if (a[i + j] !== b[j]) { ok = false; break; }
      if (ok) return true;
    }
    return false;
  }

  function prepararConfig(pesos, sinonimos, etiquetas) {
    const frases = [];
    for (const clave of Object.keys(sinonimos.frases)) {
      const k = partir(normalizar(clave)).map(raiz);
      if (k.length) frases.push([k, sinonimos.frases[clave]]);
    }
    return { pesos, stop: new Set(pesos.palabras_vacias), frases, etiquetas };
  }

  function terminos(consulta, cfg) {
    const crudos = partir(normalizar(consulta));
    const completos = crudos.map(raiz);
    const propios = [];
    for (const t of crudos) {
      if (t.length >= 2 && !cfg.stop.has(t) && !propios.includes(raiz(t))) propios.push(raiz(t));
    }
    const res = new Map();
    for (const t of propios) res.set(t, 100);
    for (const [clave, expansion] of cfg.frases) {
      if (contiene(completos, clave)) {
        for (const e of expansion) for (const t of tokens(e, cfg)) if (!res.has(t)) res.set(t, 60);
      }
    }
    return { term: res, propios };
  }

  function textoCampo(r, campo, cfg) {
    const v = r[campo];
    if (v === undefined || v === null) return "";
    if (campo === "temas") return v.map(t => (cfg.etiquetas.temas[t] || "") + " " + t).join(" ");
    if (campo === "articulos") return v.map(a => (a.numero || "") + " " + (a.que_dice || "")).join(" ");
    if (Array.isArray(v)) return v.map(String).join(" ");
    return String(v);
  }

  function prepararDocs(registros, cfg) {
    return registros.map(r => {
      const tok = {};
      for (const campo of Object.keys(cfg.pesos.campos)) {
        const t = tokens(textoCampo(r, campo, cfg), cfg);
        if (t.length) tok[campo] = new Set(t);
      }
      const frases = (r.palabras_clave || []).map(k => tokens(k, cfg)).filter(f => f.length);
      return { reg: r, tok, frases };
    });
  }

  function pasaRegimen(r, regimen) {
    const regs = r.regimenes;
    return !regs || !regs.length || regs.includes(regimen) || regs.includes("todos");
  }

  function puntuar(d, term, propios, cfg) {
    const pesos = cfg.pesos;
    let total = 0;
    for (const campo of Object.keys(pesos.campos)) {
      const peso = pesos.campos[campo];
      const toks = d.tok[campo];
      if (!toks) continue;
      for (const [t, pct] of term) {
        if (toks.has(t)) total += peso * pct;
        else if (t.length >= 4) {
          for (const x of toks) if (x.startsWith(t)) { total += Math.floor(peso * pct / 2); break; }
        }
      }
    }
    if (total > 0) {
      for (const kw of d.frases) {
        if (kw.length >= 2 && contiene(propios, kw)) total += pesos.frase_clave;
        else if (propios.length >= 2 && contiene(kw, propios)) total += pesos.frase_clave;
      }
    }
    const r = d.reg;
    if (r.clase === "resolucion" && r.precedente === true) total = Math.floor(total * pesos.precedente_pct / 100);
    if (r.estado === "derogada") total = Math.floor(total * pesos.derogada_pct / 100);
    return total;
  }

  /* Devuelve [{puntaje, reg}] ordenado por puntaje, clase e id. */
  function buscar(docs, consulta, cfg, filtros) {
    const f = filtros || {};
    const { term, propios } = terminos(consulta, cfg);
    if (!term.size && !(f.tema || f.regimen || f.clase)) return [];
    let salida = [];
    for (const d of docs) {
      const r = d.reg;
      if (f.clase && r.clase !== f.clase) continue;
      if (f.tema && !(r.temas || []).includes(f.tema)) continue;
      if (f.regimen && !pasaRegimen(r, f.regimen)) continue;
      let p = 0;
      if (term.size) {
        p = puntuar(d, term, propios, cfg);
        if (p <= 0) continue;
      }
      salida.push({ puntaje: p, reg: r });
    }
    if (term.size) {
      // Fuera lo muy débil frente al mejor resultado de su misma clase
      const mejor = {};
      for (const x of salida) mejor[x.reg.clase] = Math.max(x.puntaje, mejor[x.reg.clase] || 0);
      salida = salida.filter(x => x.puntaje * 100 >= mejor[x.reg.clase] * cfg.pesos.corte_pct);
    }
    salida.sort((a, b) => (b.puntaje - a.puntaje)
      || (CLASES.indexOf(a.reg.clase) - CLASES.indexOf(b.reg.clase))
      || (a.reg.id < b.reg.id ? -1 : a.reg.id > b.reg.id ? 1 : 0));
    return salida;
  }

  // ---------- enlaces y Markdown ----------
  function urlSegura(u) {
    try {
      const x = new URL(u);
      return (x.protocol === "http:" || x.protocol === "https:") ? x.href : null;
    } catch (e) { return null; }
  }

  function tituloDe(r) {
    if (r.clase === "norma") return r.titulo ? r.numero + ": " + r.titulo : r.numero;
    if (r.clase === "resolucion") return r.numero;
    if (r.clase === "canal") return r.nombre;
    return r.titulo;
  }

  function fichaMd(r, et) {
    const L = ["### " + tituloDe(r), ""];
    const meta = [et.clases_singular[r.clase]];
    if (r.clase === "resolucion" && r.precedente) meta.push("PRECEDENTE");
    if (r.estado) meta.push(et.estados[r.estado] || r.estado);
    meta.push(r.verificado ? "verificada el " + r.verificado : "SIN VERIFICAR: confirma en la fuente oficial");
    L.push("- " + meta.join(" · "));
    if (r.clase === "norma") {
      L.push("- Resumen: " + r.resumen);
      for (const a of r.articulos || []) L.push("- " + a.numero + ": " + a.que_dice);
    } else if (r.clase === "resolucion") {
      L.push("- Asunto: " + r.asunto, "- Qué decidió: " + r.criterio);
    } else if (r.clase === "plazo") {
      L.push("- Plazo: " + r.plazo, "- Desde cuándo: " + r.desde_cuando);
      if (r.base_legal) L.push("- Base legal: " + [].concat(r.base_legal).join("; "));
      if (r.advertencia) L.push("- Ojo: " + r.advertencia);
    } else {
      L.push("- Para qué sirve: " + r.para_que);
      if (r.cuando_usarlo) L.push("- Cuándo usarlo: " + r.cuando_usarlo);
      if (r.costo) L.push("- Costo: " + r.costo);
      if (r.telefono) L.push("- Teléfono: " + r.telefono);
    }
    for (const e of r.enlaces || []) {
      const u = urlSegura(e.url);
      if (u) L.push("- Fuente: [" + String(e.titulo).replace(/\[/g, "(").replace(/\]/g, ")") + "](" + u + ") ("
        + (e.oficial ? "oficial" : "no oficial") + ")");
    }
    L.push("");
    return L.join("\n");
  }

  const api = { normalizar, raiz, tokens, terminos, prepararConfig, prepararDocs, buscar, urlSegura, tituloDe, fichaMd, CLASES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else global.DefensaBuscador = api;

  if (typeof document === "undefined") return;

  // ---------- interfaz ----------
  const $ = id => document.getElementById(id);
  const S = { cfg: null, docs: [], indice: null, resultados: [], abiertas: new Set(), tareaBusqueda: null };

  function el(tag, props, hijos) {
    const n = document.createElement(tag);
    if (props) for (const k of Object.keys(props)) {
      if (k === "texto") n.textContent = props[k]; else n.setAttribute(k, props[k]);
    }
    for (const h of hijos || []) if (h) n.append(h);
    return n;
  }

  function leerEstado() {
    // Va tras "#": el navegador no manda esa parte al servidor. "?" se lee por si alguien arma el enlace así.
    const p = new URLSearchParams(location.hash.slice(1) || location.search);
    return { q: p.get("q") || "", tema: p.get("tema") || "", regimen: p.get("regimen") || "", sigue: p.get("sigue") || "" };
  }
  function escribirEstado(e) {
    const p = new URLSearchParams();
    for (const k of ["q", "tema", "regimen", "sigue"]) if (e[k]) p.set(k, e[k]);
    const s = p.toString();
    history.replaceState(null, "", location.pathname + (s ? "#" + s : ""));
  }
  function estadoForm() {
    return { q: $("q").value.trim(), tema: $("tema").value, regimen: $("regimen").value, sigue: $("sigue").value };
  }
  function ponerForm(e) {
    $("q").value = e.q; $("tema").value = e.tema; $("regimen").value = e.regimen; $("sigue").value = e.sigue;
    if (e.tema || e.regimen || e.sigue) $("afinar").open = true;
  }

  function chip(texto, clase) { return el("span", { class: "chip" + (clase ? " " + clase : ""), texto }); }

  function enlaces(r) {
    const ul = el("ul", { class: "fuentes" });
    for (const e of r.enlaces || []) {
      const u = urlSegura(e.url);
      if (!u) continue;
      const a = el("a", { href: u, rel: "noopener noreferrer", target: "_blank" }, [
        String(e.titulo), el("span", { class: "solo-lector", texto: " (se abre en otra pestaña)" })]);
      ul.append(el("li", null, [a, " ", chip(e.oficial ? "Fuente oficial" : "No oficial", e.oficial ? "oficial" : "no-oficial")]));
    }
    return ul;
  }

  function dato(etiqueta, valor) {
    return el("p", { class: "dato" }, [el("strong", { texto: etiqueta + ": " }), String(valor)]);
  }

  function tarjeta(r) {
    const et = S.cfg.etiquetas;
    const art = el("article", { class: "ficha clase-" + r.clase });
    art.append(el("h3", { texto: tituloDe(r) }));
    const meta = el("p", { class: "meta" });
    meta.append(chip(et.clases_singular[r.clase]));
    if (r.clase === "resolucion" && r.precedente) meta.append(" ", chip("Precedente", "precedente"));
    if (r.estado) meta.append(" ", chip(et.estados[r.estado] || r.estado, r.estado === "derogada" ? "alerta" : ""));
    meta.append(" ", r.verificado ? chip("Verificada el " + r.verificado, "ok") : chip("Sin verificar", "alerta"));
    art.append(meta);
    if (!r.verificado) art.append(el("p", { class: "aviso-ficha", texto: "Esta ficha aún no fue verificada: confírmala en la fuente oficial." }));

    if (r.clase === "plazo") {
      art.append(el("p", { class: "plazo-grande", texto: r.plazo }));
      art.append(dato("Desde cuándo", r.desde_cuando));
      if (r.base_legal) art.append(dato("Base legal", [].concat(r.base_legal).join("; ")));
      if (r.advertencia) art.append(el("p", { class: "advertencia", texto: r.advertencia }));
    } else if (r.clase === "norma") {
      art.append(el("p", { texto: r.resumen }));
      if ((r.articulos || []).length) {
        const d = el("details", null, [el("summary", { texto: "Artículos (" + r.articulos.length + ")" })]);
        const ul = el("ul");
        for (const a of r.articulos) ul.append(el("li", null, [el("strong", { texto: a.numero + ": " }), a.que_dice]));
        d.append(ul); art.append(d);
      }
    } else if (r.clase === "resolucion") {
      art.append(dato("Asunto", r.asunto));
      art.append(dato("Qué decidió", r.criterio));
      if (r.a_favor_de && r.a_favor_de !== "no-aplica") art.append(dato("Sentido", et.a_favor_de[r.a_favor_de] || r.a_favor_de));
    } else {
      art.append(el("p", { texto: r.para_que }));
      if (r.cuando_usarlo) art.append(dato("Cuándo usarlo", r.cuando_usarlo));
      if (r.costo) art.append(dato("Costo", r.costo));
      if (r.telefono) art.append(dato("Teléfono", r.telefono));
      if ((r.requisitos || []).length) {
        const ul = el("ul");
        for (const x of r.requisitos) ul.append(el("li", { texto: x }));
        art.append(el("p", { class: "dato" }, [el("strong", { texto: "Qué necesitas:" })]), ul);
      }
    }
    if (r.notas) art.append(el("p", { class: "notas", texto: "Nota: " + r.notas }));
    art.append(enlaces(r));
    return art;
  }

  function seccion(clase, lista) {
    const et = S.cfg.etiquetas;
    const limite = S.cfg.pesos.limite_por_clase;
    const abierta = S.abiertas.has(clase);
    const sec = el("section", { class: "grupo", "aria-labelledby": "h-" + clase });
    sec.append(el("h2", { id: "h-" + clase, texto: et.clases[clase] + " (" + lista.length + ")" }));
    for (const x of (abierta ? lista : lista.slice(0, limite))) sec.append(tarjeta(x.reg));
    if (!abierta && lista.length > limite) {
      const b = el("button", { type: "button", class: "secundario", texto: "Mostrar las " + (lista.length - limite) + " restantes" });
      b.addEventListener("click", () => { S.abiertas.add(clase); pintar(); });
      sec.append(b);
    }
    return sec;
  }

  // Búsquedas en sitios oficiales. Solo viaja la palabra del tema, nunca lo que escribió la persona.
  function fuentesOficiales(tema) {
    const palabra = S.cfg.etiquetas.busqueda_externa[tema];
    if (!palabra) return null;
    const url = (base, p) => base + "?" + new URLSearchParams(p);
    const sitios = [
      ["Resoluciones de Sala Plena en SUNAFIL", url("https://www.gob.pe/institucion/sunafil/normas-legales", { "filter[terms]": palabra, "filter[type]": "145" })],
      ["Todas las normas en gob.pe", url("https://www.gob.pe/busquedas", { term: palabra + " laboral", "contenido[]": "normas_legales" })],
    ];
    const ul = el("ul", { class: "fuentes" });
    for (const [t, u] of sitios) ul.append(el("li", null, [el("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, [t, el("span", { class: "solo-lector", texto: " (se abre en otra pestaña)" })])]));
    return el("section", { class: "grupo", "aria-labelledby": "h-oficial" }, [
      el("h2", { id: "h-oficial", texto: "Sigue buscando en la fuente oficial" }),
      el("p", { texto: "Aquí solo hay una selección. Estos enlaces buscan «" + palabra + "» en los sitios del Estado; no les enviamos lo que escribiste." }), ul]);
  }

  function pintar() {
    const cont = $("resultados");
    cont.replaceChildren();
    const e = estadoForm();
    const hayConsulta = e.q || e.tema || e.regimen;
    $("inicio").hidden = !!hayConsulta;
    $("acciones").hidden = !S.resultados.length;
    const estado = $("estado");
    if (!hayConsulta) { estado.textContent = ""; return; }
    if (!S.resultados.length) {
      estado.textContent = "No encontramos nada con esas palabras. Prueba con otras más simples, o quita los filtros.";
      return;
    }
    estado.textContent = S.resultados.length + (S.resultados.length === 1 ? " resultado." : " resultados.");
    if (e.sigue === "no") {
      cont.append(el("p", { class: "nota-sigue", texto: "Dijiste que ya no trabajas ahí. Los plazos corren desde una fecha concreta (mira «Desde cuándo» en cada uno): revísalos primero." }));
    }
    for (const c of CLASES) {
      const lista = S.resultados.filter(x => x.reg.clase === c);
      if (lista.length) cont.append(seccion(c, lista));
    }
    const mejor = S.resultados.find(x => x.reg.clase !== "canal");
    const externas = fuentesOficiales(e.tema || (e.q && mejor ? mejor.reg.temas[0] : ""));
    if (externas) cont.append(externas);
  }

  function ejecutar(nuevaBusqueda) {
    if (!S.cfg) return;
    const e = estadoForm();
    if (nuevaBusqueda) S.abiertas.clear();
    S.resultados = buscar(S.docs, e.q, S.cfg, { tema: e.tema, regimen: e.regimen });
    escribirEstado(e);
    pintar();
  }

  function markdownResultados() {
    const e = estadoForm(), et = S.cfg.etiquetas;
    const L = ["# Resultados de Defensa laboral Perú", "", "> " + S.indice.aviso,
      "> Cita el enlace oficial de cada ficha. Si dice SIN VERIFICAR, avísalo.", ""];
    L.push("- Consulta: " + (e.q || "(sin texto)"));
    if (e.tema) L.push("- Tema: " + et.temas[e.tema]);
    if (e.regimen) L.push("- Régimen: " + et.regimenes[e.regimen]);
    if (e.sigue) L.push("- Sigue trabajando ahí: " + (e.sigue === "si" ? "sí" : "no"));
    L.push("- Datos generados el " + S.indice.generado, "- Todos los datos: " + new URL("datos/indice.json", location.href.split(/[?#]/)[0]).href, "");
    for (const c of CLASES) {
      const lista = S.resultados.filter(x => x.reg.clase === c);
      if (!lista.length) continue;
      L.push("## " + et.clases[c], "");
      for (const x of lista) L.push(fichaMd(x.reg, et));
    }
    return L.join("\n");
  }

  async function copiar(texto, mensaje) {
    const msg = $("copiado");
    try {
      await navigator.clipboard.writeText(texto);
      msg.textContent = mensaje;
    } catch (err) {
      const ta = el("textarea", { "aria-hidden": "true" });
      ta.value = texto; document.body.append(ta); ta.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (e2) { ok = false; }
      ta.remove();
      msg.textContent = ok ? mensaje : "No pude copiar. Selecciona el texto a mano.";
    }
  }

  function llenarSelect(sel, mapa, excluir) {
    for (const k of Object.keys(mapa)) if (k !== excluir) sel.append(el("option", { value: k, texto: mapa[k] }));
  }

  async function iniciar() {
    const cargar = u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
    try {
      const [indice, pesos, sin, et] = await Promise.all(
        ["datos/indice.json", "pesos.json", "sinonimos.json", "etiquetas.json"].map(cargar));
      S.indice = indice;
      S.cfg = prepararConfig(pesos, sin, et);
      S.docs = prepararDocs(indice.registros, S.cfg);
    } catch (err) {
      $("estado").textContent = "No se pudieron cargar los datos. Si abriste el archivo directo desde tu computadora, usa un servidor local (make ver) o la página publicada.";
      return;
    }
    const et = S.cfg.etiquetas;
    llenarSelect($("tema"), et.temas);
    llenarSelect($("regimen"), et.regimenes, "todos");
    $("generado").textContent = "Datos del " + S.indice.generado + " (" + S.indice.registros.length + " fichas).";
    const lista = $("lista-temas");
    for (const k of Object.keys(et.temas)) {
      const a = el("a", { href: "#tema=" + encodeURIComponent(k), texto: et.temas[k] });
      a.addEventListener("click", ev => { ev.preventDefault(); $("tema").value = k; $("afinar").open = true; ejecutar(true); $("estado").focus(); });
      lista.append(el("li", null, [a]));
    }
    ponerForm(leerEstado());
    ejecutar(true);
  }

  function enlazarEventos() {
    $("form").addEventListener("submit", ev => { ev.preventDefault(); ejecutar(true); $("estado").focus(); });
    $("q").addEventListener("input", () => {
      clearTimeout(S.tareaBusqueda);
      S.tareaBusqueda = setTimeout(() => ejecutar(true), 250);
    });
    for (const id of ["tema", "regimen", "sigue"]) $(id).addEventListener("change", () => ejecutar(true));
    $("limpiar").addEventListener("click", () => { ponerForm({ q: "", tema: "", regimen: "", sigue: "" }); ejecutar(true); $("q").focus(); });
    $("copiar-agente").addEventListener("click", () => copiar(markdownResultados(), "Copiado. Pégalo en la conversación con tu agente."));
    $("copiar-enlace").addEventListener("click", () => copiar(location.href, "Enlace copiado."));
    window.addEventListener("hashchange", () => { ponerForm(leerEstado()); ejecutar(true); });
  }

  enlazarEventos();
  iniciar();
})(typeof window !== "undefined" ? window : globalThis);
