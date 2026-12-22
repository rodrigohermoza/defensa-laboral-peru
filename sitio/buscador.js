"use strict";
/* Buscador de Defensa laboral Perú.
   El núcleo (normalizar, terminos, buscar) es espejo de scripts/nucleo.py: mismos pesos, enteros, mismo orden.
   Todo corre en el navegador; no se envía nada. */
(function (global) {
  const CLASES = ["guia", "plazo", "canal", "norma", "resolucion"];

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
    const excepto = sinonimos.excepto || {};
    for (const clave of Object.keys(sinonimos.frases)) {
      const k = partir(normalizar(clave)).map(raiz);
      if (k.length) frases.push([k, sinonimos.frases[clave], (excepto[clave] || []).map(raiz)]);
    }
    return { pesos, stop: new Set(pesos.palabras_vacias), frases, etiquetas,
      claves: Object.keys(sinonimos.frases), vocab: new Map() };
  }

  // True si a y b se diferencian en una sola letra (cambiada, sobrante o faltante)
  function aUnaLetra(a, b) {
    if (a === b || Math.abs(a.length - b.length) > 1) return false;
    let i = 0;
    while (i < a.length && i < b.length && a[i] === b[i]) i++;
    if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1);
    if (a.length > b.length) return a.slice(i + 1) === b.slice(i);
    return a.slice(i) === b.slice(i + 1);
  }

  // Error de tipeo: palabra de 6 letras o más que no existe en las fichas y está a una letra de otra que sí
  function corregir(palabra, cfg) {
    const vocab = cfg.vocab;
    if (palabra.length < 6 || !/^[a-z]+$/.test(palabra) || cfg.stop.has(palabra) || vocab.has(palabra)) return palabra;
    for (const v of vocab.keys()) if (v.startsWith(palabra)) return palabra;
    let mejor = "", veces = 0;
    for (const [v, n] of vocab) {
      if ((n > veces || (n === veces && v < mejor)) && aUnaLetra(palabra, v)) { mejor = v; veces = n; }
    }
    return mejor || palabra;
  }

  function terminos(consulta, cfg) {
    const crudos = partir(normalizar(consulta)).map(t => corregir(t, cfg));
    const completos = crudos.map(raiz);
    const propios = [];
    for (const t of crudos) {
      if (t.length >= 2 && !cfg.stop.has(t) && !propios.includes(raiz(t))) propios.push(raiz(t));
    }
    const res = new Map();
    for (const t of propios) res.set(t, 100);
    for (const [clave, expansion, excepto] of cfg.frases) {
      if (contiene(completos, clave) && !excepto.some(x => completos.includes(x))) {
        for (const e of expansion) for (const t of tokens(e, cfg)) if (!res.has(t)) res.set(t, 60);
      }
    }
    return { term: res, propios };
  }

  // palabras_clave y frases: las dos son "como lo diría una persona"
  function clavesDe(r) { return [].concat(r.palabras_clave || [], r.frases || []); }

  function textoCampo(r, campo, cfg) {
    if (campo === "resumen" && r.para_que) return ""; // el resumen de un canal repite su para_que
    const v = campo === "palabras_clave" ? clavesDe(r) : r[campo];
    if (v === undefined || v === null) return "";
    if (campo === "temas") return v.map(t => (cfg.etiquetas.temas[t] || "") + " " + t).join(" ");
    if (Array.isArray(v)) {
      const partes = [];
      for (const x of v) {
        if (x && typeof x === "object") {
          for (const k of ["numero", "que_dice", "texto", "titulo", "detalle"]) if (x[k]) partes.push(String(x[k]));
        } else partes.push(String(x));
      }
      return partes.join(" ");
    }
    return String(v);
  }

  function prepararDocs(registros, cfg) {
    const vocab = new Map();
    const contar = w => vocab.set(w, (vocab.get(w) || 0) + 1);
    const docs = registros.map(r => {
      const tok = {};
      const todos = new Set();
      for (const campo of Object.keys(cfg.pesos.campos)) {
        const texto = textoCampo(r, campo, cfg);
        partir(normalizar(texto)).forEach(contar);
        const t = tokens(texto, cfg);
        if (t.length) { tok[campo] = new Set(t); t.forEach(x => todos.add(x)); }
      }
      const frases = clavesDe(r).map(k => tokens(k, cfg)).filter(f => f.length);
      return { reg: r, tok, todos, frases };
    });
    for (const clave of cfg.claves) partir(normalizar(clave)).forEach(contar);
    cfg.vocab = vocab;
    return docs;
  }

  function pasaRegimen(r, regimen) {
    const regs = r.regimenes;
    return !regs || !regs.length || regs.includes(regimen) || regs.includes("todos");
  }

  // 2 = palabra exacta, 1 = empieza igual (4 letras o más), 0 = no está
  function esta(t, toks) {
    if (toks.has(t)) return 2;
    if (t.length >= 4) for (const x of toks) if (x.startsWith(t)) return 1;
    return 0;
  }

  // Peso entero por término: cuantas menos fichas lo tienen, más vale
  function rarezas(docs, term) {
    const res = new Map();
    for (const t of term.keys()) {
      let df = 0;
      for (const d of docs) if (esta(t, d.todos)) df++;
      const n = Math.floor(docs.length / Math.max(df, 1));
      res.set(t, n ? n.toString(2).length : 1);
    }
    return res;
  }

  function puntuar(d, term, propios, rareza, cfg) {
    const pesos = cfg.pesos;
    let total = 0;
    for (const campo of Object.keys(pesos.campos)) {
      const peso = pesos.campos[campo];
      const toks = d.tok[campo];
      if (!toks) continue;
      for (const [t, pct] of term) {
        const hay = esta(t, toks);
        if (hay) total += Math.floor(peso * pct * rareza.get(t) * hay / 2);
      }
    }
    if (total > 0) {
      for (const kw of d.frases) {
        if ((kw.length >= 2 && contiene(propios, kw)) || (propios.length >= 2 && contiene(kw, propios))
          || (propios.length === 1 && kw.length === 1 && kw[0] === propios[0])) total += pesos.frase_clave;
      }
      // Premia a las fichas que cubren más de lo que escribió la persona
      if (propios.length > 1) {
        const cubiertos = propios.filter(t => esta(t, d.todos)).length;
        total = Math.floor(total * (cubiertos + 1) / (propios.length + 1));
      }
    }
    const r = d.reg;
    if (r.clase === "resolucion" && r.precedente === true) total = Math.floor(total * pesos.precedente_pct / 100);
    if (r.clase === "guia") total = Math.floor(total * pesos.guia_pct / 100);
    if (r.estado === "derogada") total = Math.floor(total * pesos.derogada_pct / 100);
    return total;
  }

  /* Devuelve [{puntaje, reg}] ordenado por puntaje, clase e id. */
  function buscar(docs, consulta, cfg, filtros) {
    const f = filtros || {};
    const { term, propios } = terminos(consulta, cfg);
    if (!term.size && !(f.tema || f.regimen || f.clase)) return [];
    const rareza = rarezas(docs, term);
    let salida = [];
    for (const d of docs) {
      const r = d.reg;
      if (f.clase && r.clase !== f.clase) continue;
      if (f.tema && !(r.temas || []).includes(f.tema)) continue;
      if (f.regimen && !pasaRegimen(r, f.regimen)) continue;
      let p = 0;
      if (term.size) {
        p = puntuar(d, term, propios, rareza, cfg);
        if (p <= 0) continue;
      }
      salida.push({ puntaje: p, reg: r });
    }
    if (term.size && salida.length) {
      // Fuera lo muy débil frente al mejor de su clase y frente al mejor de todos
      const mejor = {};
      let tope = 0;
      for (const x of salida) {
        mejor[x.reg.clase] = Math.max(x.puntaje, mejor[x.reg.clase] || 0);
        tope = Math.max(tope, x.puntaje);
      }
      salida = salida.filter(x => x.puntaje * 100 >= mejor[x.reg.clase] * cfg.pesos.corte_pct
        && x.puntaje * 100 >= tope * cfg.pesos.corte_total_pct);
    }
    salida.sort((a, b) => (b.puntaje - a.puntaje)
      || (CLASES.indexOf(a.reg.clase) - CLASES.indexOf(b.reg.clase))
      || (a.reg.id < b.reg.id ? -1 : a.reg.id > b.reg.id ? 1 : 0));
    return salida;
  }

  // Campos que dicen de qué trata una ficha
  const CAMPOS_FUERTES = ["palabras_clave", "etiqueta", "titulo", "nombre", "nombre_comun", "pregunta", "temas", "asunto"];

  /* True si la consulta parece no ser de trabajo: no activa sinónimos, nada puntúa alto y la mitad o más de sus
     palabras no nombran nada de lo que tratan las fichas. No cambia los resultados: solo avisa. */
  function dudosa(docs, consulta, cfg) {
    const { term, propios } = terminos(consulta, cfg);
    if (!propios.length || [...term.values()].some(p => p < 100)) return false;
    // Si algo coincidió con fuerza, se le cree
    if (buscar(docs, consulta, cfg).some(x => x.puntaje >= cfg.pesos.dudosa_tope)) return false;
    const hallados = propios.filter(t => docs.some(d => CAMPOS_FUERTES.some(c => d.tok[c] && esta(t, d.tok[c])))).length;
    return 2 * hallados <= propios.length;
  }

  // ---------- enlaces y Markdown ----------
  function urlSegura(u) {
    try {
      const x = new URL(u);
      return (x.protocol === "http:" || x.protocol === "https:") ? x.href : null;
    } catch (e) { return null; }
  }

  function tituloDe(r) {
    if (r.clase === "guia") return r.titulo;
    if (r.clase === "norma") return r.titulo ? r.numero + ": " + r.titulo : r.numero;
    if (r.clase === "resolucion") return r.numero;
    if (r.clase === "canal") return r.nombre;
    return r.titulo;
  }

  function enlacePrincipal(r) {
    const enl = r.enlaces || [];
    return enl.find(e => e.oficial) || enl[0] || null;
  }
  function conArticulo(a) { return !a ? "" : /^\d/.test(a) ? "art. " + a : String(a); }
  function enlaceMd(e) {
    const u = urlSegura(e.url);
    return u ? "[" + String(e.titulo).replace(/\[/g, "(").replace(/\]/g, ")") + "](" + u + ") ("
      + (e.oficial ? "oficial" : "no oficial") + ")" : "";
  }

  // porId: {id: ficha}, para el enlace oficial de cada fuente citada por una guía
  function fichaMd(r, et, porId, base) {
    const L = ["### " + tituloDe(r), ""];
    const meta = [et.clases_singular[r.clase]];
    if (r.clase === "resolucion" && r.precedente) meta.push("PRECEDENTE");
    if (r.estado) meta.push(et.estados[r.estado] || r.estado);
    meta.push(r.verificado ? "verificada el " + r.verificado : "SIN VERIFICAR: confirma en la fuente oficial");
    L.push("- " + meta.join(" · "), "- id: `" + r.id + "`");
    if (r.clase === "guia") {
      if (base) L.push("- Página: " + base + "derechos/" + r.id + ".html");
      L.push("- En corto: " + r.en_corto);
      if (r.alerta) L.push("- Ojo: " + r.alerta);
      for (const d of r.derechos || []) {
        L.push("- Tu derecho: " + d.texto);
        for (const f of d.fuentes || []) {
          const x = porId && porId.get(f.id);
          const e = x && enlacePrincipal(x);
          const art = conArticulo(f.articulo);
          L.push("  - Fuente: `" + f.id + "`" + (art ? ", " + art : "") + (x && !x.verificado ? " (SIN VERIFICAR)" : "")
            + (e ? " " + enlaceMd(e) : ""));
        }
      }
      (r.pasos || []).forEach((p, i) => L.push("- Paso " + (i + 1) + ": " + p.titulo + ". " + p.detalle));
      if ((r.pruebas || []).length) L.push("- Guarda estas pruebas: " + r.pruebas.join("; "));
      for (const [k, n] of [["plazos", "Plazos"], ["canales", "Dónde reclamar"], ["normas", "Normas"], ["resoluciones", "Resoluciones"]]) {
        if ((r[k] || []).length) L.push("- " + n + ": " + r[k].map(i => "`" + i + "`").join(", "));
      }
    } else if (r.clase === "norma") {
      L.push("- Resumen: " + r.resumen);
      for (const a of r.articulos || []) L.push("- " + a.numero + ": " + a.que_dice);
    } else if (r.clase === "resolucion") {
      if (r.pregunta) L.push("- Pregunta: " + r.pregunta);
      if (r.respuesta) L.push("- Respuesta corta: " + r.respuesta);
      if (r.te_sirve) L.push("- Para qué sirve: " + r.te_sirve);
      L.push("- Asunto: " + r.asunto, "- Qué decidió: " + r.criterio);
      if (r.a_favor_de) L.push("- " + (et.a_favor_de[r.a_favor_de] || r.a_favor_de));
    } else if (r.clase === "plazo") {
      L.push("- Plazo: " + r.plazo, "- Desde cuándo: " + r.desde_cuando);
      if (r.base_legal) L.push("- Base legal: " + [].concat(r.base_legal).join("; "));
      if (r.advertencia) L.push("- Ojo: " + r.advertencia);
    } else {
      L.push("- Para qué sirve: " + r.para_que);
      if (r.cuando_usarlo) L.push("- Cuándo usarlo: " + r.cuando_usarlo);
      if (r.costo) L.push("- Costo: " + r.costo);
      if (r.telefono) L.push("- Teléfono: " + r.telefono);
      if ((r.requisitos || []).length) L.push("- Requisitos: " + r.requisitos.join("; "));
      (r.pasos || []).forEach((p, i) => L.push("- Paso " + (i + 1) + ": " + (p.titulo ? p.titulo + ". " + p.detalle : p)));
      if (r.no_sirve_para) L.push("- No sirve para: " + r.no_sirve_para);
      if (r.horario) L.push("- Horario: " + r.horario);
      if (r.que_pasa_despues) L.push("- Qué pasa después: " + r.que_pasa_despues);
      if (r.enlace_directo) L.push("- " + (r.accion || "Ir al portal") + ": " + r.enlace_directo);
    }
    if (r.notas) L.push("- Notas: " + r.notas);
    for (const e of r.enlaces || []) {
      const m = enlaceMd(e);
      if (m) L.push("- Fuente: " + m);
    }
    L.push("");
    return L.join("\n");
  }

  // ---------- qué se muestra y en qué orden ----------
  const MAX_CASOS_VISTA = 3, MAX_SUGERENCIAS = 6;

  function origenCorto(r) {
    const o = String(r.organo || "");
    const nombre = o.startsWith("tfl") ? "Tribunal de SUNAFIL"
      : o === "corte-suprema" ? "Corte Suprema"
        : o === "tribunal-constitucional" ? "Tribunal Constitucional" : "SUNAFIL";
    const m = String(r.fecha || "").match(/(19|20)\d\d/) || String(r.numero || "").match(/(19|20)\d\d/);
    return m ? nombre + " · " + m[0] : nombre;
  }

  function sinRepetir(lista) {
    const vistos = new Set();
    return lista.filter(r => r && !vistos.has(r.id) && vistos.add(r.id));
  }

  /* Reparte los resultados en: guía principal, casos, canales, otras guías y el resto.
     porId: Map id -> ficha. forzada: id de la guía que la persona eligió en las sugerencias. */
  function armar(resultados, porId, opciones) {
    const o = opciones || {};
    const de = clase => resultados.filter(x => x.reg.clase === clase).map(x => x.reg);
    const fichas = ids => (ids || []).map(i => porId.get(i)).filter(Boolean);
    const pasa = r => (!o.tema || (r.temas || []).includes(o.tema)) && (!o.regimen || pasaRegimen(r, o.regimen));
    const guias = de("guia"), resos = de("resolucion");
    if (!o.texto) guias.sort((a, b) => a.orden - b.orden);
    // Una coincidencia muy débil frente a lo mejor no se presenta como "tu caso"
    const tope = resultados.reduce((m, x) => Math.max(m, x.puntaje), 0);
    const puntos = new Map(resultados.map(x => [x.reg.id, x.puntaje]));
    const firme = r => !o.texto || puntos.get(r.id) * 100 >= tope * (o.minimo || 0);
    let guia = (o.forzada && porId.get(o.forzada)) || guias.find(firme) || null;
    // Sin guía en los resultados, la de la mejor decisión solo vale si esa decisión fue lo primero
    if (!guia && resos.length && resultados[0].reg === resos[0]) guia = fichas(resos[0].guias)[0] || null;

    const deGuia = guia ? fichas(guia.casos).filter(pasa) : [];
    const enGuia = new Set(deGuia.map(r => r.id));
    // De la búsqueda entran las que tienen que ver con la guía: mismo tema y mismo tipo de trabajo
    const mismo = r => {
      const a = r.regimenes || [], b = guia.regimenes || [];
      return !a.length || a.includes("todos") || b.includes("todos") || a.some(x => b.includes(x));
    };
    const afin = r => !guia || enGuia.has(r.id) || (r.guias || []).includes(guia.id)
      || (mismo(r) && (r.temas || []).some(t => t !== "inspeccion-y-denuncia" && (guia.temas || []).includes(t)));
    const afines = resos.filter(afin);
    // La mejor coincidencia va primero; luego las que además cita la guía
    const primero = resos[0] && afin(resos[0]) ? [resos[0]] : [];
    const casos = sinRepetir([].concat(primero, afines.filter(r => enGuia.has(r.id)), deGuia, afines))
      .slice(0, MAX_CASOS_VISTA);
    const enCasos = new Set(casos.map(r => r.id));

    const suyos = guia ? fichas(guia.canales) : [];
    const canalPrimero = resultados.length && resultados[0].reg.clase === "canal";
    const canales = sinRepetir(canalPrimero ? de("canal").concat(suyos) : suyos.concat(de("canal")));
    return {
      guia, casos, canales,
      otras: guias.filter(g => !guia || g.id !== guia.id),
      plazos: sinRepetir((guia ? fichas(guia.plazos) : []).concat(de("plazo"))),
      normas: de("norma"),
      decisiones: resos.filter(r => !enCasos.has(r.id)),
    };
  }

  // Situaciones y preguntas que se ofrecen mientras la persona escribe
  function prepararSugerencias(registros, cfg) {
    const lista = [];
    for (const r of registros) {
      let texto = null;
      if (r.clase === "guia") texto = r.etiqueta;
      else if (r.clase === "resolucion" && r.pregunta && r.estado !== "derogada") texto = r.pregunta;
      if (!texto) continue;
      lista.push({ id: r.id, clase: r.clase, texto, orden: r.orden || 0, visibles: tokens(texto, cfg),
        todas: [texto].concat(clavesDe(r)).map(x => tokens(x, cfg)) });
    }
    return lista;
  }

  function sugerir(lista, texto, cfg) {
    const crudos = partir(normalizar(texto));
    if (normalizar(texto).length < 2) return [];
    // La última palabra puede estar a medias: esa no se descarta aunque sea palabra vacía
    const buscados = crudos.filter((t, i) => (t.length >= 2 && !cfg.stop.has(t)) || (i === crudos.length - 1 && crudos.length === 1))
      .map(raiz);
    const { term } = terminos(texto, cfg);
    const hallado = (t, toks) => toks.some(x => x === t || (t.length >= 3 && x.startsWith(t)));
    const salida = [], flojas = [];
    for (const s of lista) {
      let puntos = 0;
      // Lo mejor: cada palabra escrita aparece en una misma forma de decirlo
      if (buscados.length && s.todas.some(f => buscados.every(t => hallado(t, f)))) {
        puntos = 1000 + 100 * buscados.filter(t => hallado(t, s.visibles)).length;
      }
      // Si no, vale la coincidencia por sinónimos ("me botaron" -> despido)
      let otros = 0;
      for (const [t, pct] of term) if (s.todas.some(f => hallado(t, f))) otros += pct;
      if (puntos || otros >= 100) salida.push({ s, puntos: puntos + otros });
      else if (otros) flojas.push({ s, puntos: otros });
    }
    // Si no hay nada claro, mejor algo relacionado que nada
    if (!salida.length) salida.push(...flojas);
    salida.sort((a, b) => (b.puntos - a.puntos) || (a.s.clase === b.s.clase ? 0 : a.s.clase === "guia" ? -1 : 1)
      || (a.s.orden - b.s.orden) || (a.s.id < b.s.id ? -1 : 1));
    return salida.slice(0, MAX_SUGERENCIAS).map(x => x.s);
  }

  const api = { dudosa, armar, origenCorto, prepararSugerencias, sugerir, normalizar, raiz, tokens, terminos, prepararConfig, prepararDocs, buscar, urlSegura, tituloDe, fichaMd, corregir, CLASES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else global.DefensaBuscador = api;

  if (typeof document === "undefined") return;

  // ---------- interfaz ----------
  const $ = id => document.getElementById(id);
  const S = { cfg: null, docs: [], porId: new Map(), indice: null, resultados: [], vista: null, abiertas: new Set(),
    espera: null, sugerencias: [], opciones: [], activa: -1, forzada: "", leyes: false };

  function el(tag, props, hijos) {
    const n = document.createElement(tag);
    if (props) for (const k of Object.keys(props)) {
      if (k === "texto") n.textContent = props[k]; else n.setAttribute(k, props[k]);
    }
    for (const h of hijos || []) if (h) n.append(h);
    return n;
  }

  // Solo se lee: lo que la persona escribe no se guarda en la dirección ni en el historial
  function leerEstado() {
    const p = new URLSearchParams(location.hash.slice(1));
    return { q: p.get("q") || "", tema: p.get("tema") || "", regimen: p.get("regimen") || "" };
  }
  function estadoForm() {
    return { q: $("q").value.trim(), tema: $("tema").value, regimen: $("regimen").value };
  }
  function ponerForm(e) {
    $("q").value = e.q; $("tema").value = e.tema; $("regimen").value = e.regimen;
    if (e.tema || e.regimen) $("afinar").open = true;
  }
  function enlaceBusqueda() {
    const e = estadoForm(), p = new URLSearchParams();
    for (const k of ["q", "tema", "regimen"]) if (e[k]) p.set(k, e[k]);
    return location.href.split("#")[0] + (p.toString() ? "#" + p.toString() : "");
  }

  function chip(texto, clase) { return el("span", { class: "chip" + (clase ? " " + clase : ""), texto }); }

  function externo(url, texto, clase) {
    const u = urlSegura(url);
    if (!u) return null;
    const props = { href: u, rel: "noopener noreferrer", target: "_blank" };
    if (clase) props.class = clase;
    return el("a", props, [String(texto), el("span", { class: "fuera", "aria-hidden": "true", texto: " ↗" }),
      el("span", { class: "solo-lector", texto: " (abre otro sitio)" })]);
  }

  function fuentes(r) {
    const ul = el("ul", { class: "fuentes" });
    for (const e of r.enlaces || []) {
      const a = externo(e.url, e.titulo);
      if (a) ul.append(el("li", null, [a, " ", chip(e.oficial ? "Fuente oficial" : "No oficial", e.oficial ? "" : "alerta")]));
    }
    return ul;
  }

  function dato(etiqueta, valor) {
    return el("p", null, [el("strong", { texto: etiqueta + ": " }), String(valor)]);
  }

  function verificacion(r) {
    return el("p", { class: "chico" }, [r.verificado ? "Verificado el " + r.verificado
      : chip("Sin verificar: confírmalo en la fuente oficial", "alerta")]);
  }

  function detalle(hijos) {
    return el("details", { class: "detalle" }, [el("summary", { texto: "Ver detalle" }), ...hijos]);
  }

  function telefono(t) {
    const m = String(t).match(/^\s*\+?[\d(][\d\s().-]*/);
    const n = m ? m[0].replace(/\D/g, "") : "";
    return n.length >= 3 ? el("a", { class: "tel", href: "tel:" + n, texto: "Llamar: " + t }) : el("span", { texto: "Teléfono: " + t });
  }

  // La respuesta: qué es, cuánto tiempo queda y qué hacer
  function tarjetaRespuesta(g) {
    const art = el("article", { class: "tarjeta-respuesta", id: "r-respuesta", "aria-labelledby": "h-respuesta" });
    art.append(el("p", { class: "tarjeta-etiqueta", texto: g.etiqueta }),
      el("h2", { id: "h-respuesta", tabindex: "-1" }, [el("a", { href: "derechos/" + g.id + ".html", texto: g.titulo })]),
      el("p", { class: "corto", texto: g.en_corto }));
    const p = S.porId.get((g.plazos || [])[0]);
    if (p) {
      const caja = el("div", { class: "tarjeta-plazo" }, [el("p", { class: "plazo-titulo", texto: p.titulo }),
        el("p", { class: "plazo-grande" + (p.plazo.length > 30 ? " largo" : ""), texto: p.plazo })]);
      if (p.advertencia) caja.append(el("details", null, [el("summary", { texto: "Ojo con este plazo" }), el("p", { texto: p.advertencia })]));
      if (!p.verificado) caja.append(verificacion(p));
      art.append(caja);
    }
    if (g.alerta) art.append(el("p", { class: "ojo", texto: g.alerta }));
    art.append(el("p", { class: "botones" }, [
      el("a", { class: "boton", href: "derechos/" + g.id + ".html", texto: "Ver qué hacer" }),
      el("a", { class: "boton secundario", href: "denunciar.html#caso=" + encodeURIComponent(g.id), texto: "Armar mi denuncia" })]));
    if (!g.verificado) art.append(verificacion(g));
    return art;
  }

  // Mismas etiquetas que las tarjetas de caso de las páginas (paginas.tarjetas_caso)
  function caso(r) {
    const props = { class: "caso-respuesta", texto: r.respuesta || r.criterio };
    const v = r.respuesta && normalizar(r.respuesta).split(" ")[0];
    if (v) props["data-veredicto"] = v;
    return el("li", { class: "caso" }, [el("a", { href: "decisiones/" + encodeURIComponent(r.id) + ".html" }, [
      el("strong", { class: "caso-pregunta", texto: r.pregunta || r.asunto }),
      el("span", props),
      el("span", { class: "caso-origen" }, [origenCorto(r),
        r.precedente ? chip("Precedente obligatorio") : null,
        r.estado === "derogada" ? chip("Derogada", "alerta") : null,
        r.verificado ? null : chip("Sin verificar", "alerta")])])]);
  }

  function filasGuias(guias) {
    return el("ul", { class: "filas" }, guias.map(g => el("li", null, [el("a", { href: "derechos/" + g.id + ".html" }, [
      el("span", { class: "fila-texto" }, [el("strong", { texto: g.etiqueta })]),
      el("span", { class: "flecha", "aria-hidden": "true", texto: "→" })])])));
  }

  function tarjeta(r) {
    const et = S.cfg.etiquetas;
    const art = el("article", { class: "resultado clase-" + r.clase });
    const derogada = r.estado === "derogada";
    if (r.clase === "plazo") {
      art.append(el("h3", { texto: r.titulo }), el("p", { class: "plazo-grande", texto: r.plazo }));
      // Las advertencias de plazo no se ocultan
      if (r.advertencia) art.append(el("p", { class: "ojo", texto: r.advertencia }));
      if (!r.verificado) art.append(verificacion(r));
      const hijos = [dato("Desde cuándo", r.desde_cuando)];
      if (r.base_legal) hijos.push(dato("Base legal", [].concat(r.base_legal).join("; ")));
      hijos.push(fuentes(r), verificacion(r));
      art.append(detalle(hijos));
    } else if (r.clase === "canal") {
      art.append(el("h3", null, [el("a", { href: "denunciar.html#" + r.id, texto: r.nombre })]));
      art.append(el("p", { class: "corto", texto: r.resumen || r.para_que }));
      const principal = enlacePrincipal(r);
      const b = externo(r.enlace_directo || (principal && principal.url), r.accion || "Ir al portal", "boton");
      art.append(el("p", { class: "botones" }, [b, r.telefono ? telefono(r.telefono) : null]));
      if (!r.verificado) art.append(verificacion(r));
      const hijos = [el("p", { texto: r.para_que })];
      if (r.cuando_usarlo) hijos.push(dato("Cuándo usarlo", r.cuando_usarlo));
      if (r.costo) hijos.push(dato("Costo", r.costo));
      hijos.push(el("p", null, [el("a", { href: "denunciar.html#" + r.id, texto: "Requisitos y pasos" })]), fuentes(r), verificacion(r));
      art.append(detalle(hijos));
    } else if (r.clase === "norma") {
      art.append(el("h3", { texto: r.nombre_comun || r.numero }));
      if (derogada) art.append(el("p", null, [chip("Derogada", "alerta")]));
      art.append(el("p", { class: "corto", texto: r.resumen }));
      if (!r.verificado) art.append(verificacion(r));
      const hijos = [el("p", { texto: tituloDe(r) }), el("p", { texto: r.resumen })];
      if ((r.articulos || []).length) {
        hijos.push(el("ul", null, r.articulos.map(a => el("li", null, [el("strong", { texto: a.numero + ": " }), a.que_dice]))));
      }
      if (r.estado) hijos.push(dato("Estado", et.estados[r.estado] || r.estado));
      if (r.notas) hijos.push(dato("Nota", r.notas));
      hijos.push(fuentes(r), verificacion(r));
      art.append(detalle(hijos));
    } else {
      art.append(el("h3", { texto: r.numero }));
      if (r.precedente || derogada) art.append(el("p", null, [r.precedente ? chip("Precedente obligatorio") : null,
        derogada ? chip("Derogada", "alerta") : null]));
      art.append(el("p", { class: "corto", texto: r.asunto }));
      if (!r.verificado) art.append(verificacion(r));
      const hijos = [dato("Asunto", r.asunto), dato("Qué decidió", r.criterio)];
      if (r.a_favor_de && r.a_favor_de !== "no-aplica") hijos.push(dato("Sentido", et.a_favor_de[r.a_favor_de] || r.a_favor_de));
      if (r.notas) hijos.push(dato("Nota", r.notas));
      hijos.push(fuentes(r), verificacion(r));
      art.append(detalle(hijos));
    }
    return art;
  }

  function seccion(clase, titulo, fichas) {
    const limite = S.cfg.pesos.limite_por_clase;
    const abierta = S.abiertas.has(clase);
    const sec = el("section", { class: "grupo", id: "r-" + clase, "aria-labelledby": "h-" + clase });
    sec.append(el("h2", { id: "h-" + clase, tabindex: "-1", texto: titulo }));
    (abierta ? fichas : fichas.slice(0, limite)).forEach(r => sec.append(tarjeta(r)));
    if (!abierta && fichas.length > limite) {
      const b = el("button", { type: "button", class: "secundario", texto: "Ver " + (fichas.length - limite) + " más" });
      b.addEventListener("click", () => { S.abiertas.add(clase); pintar(); $("h-" + clase).focus(); });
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
    return el("details", { class: "mas-fuentes" }, [
      el("summary", { texto: "Seguir buscando en sitios del Estado" }),
      el("p", { texto: "Estos enlaces buscan «" + palabra + "». No les enviamos lo que escribiste." }),
      el("ul", { class: "fuentes" }, sitios.map(([t, u]) => el("li", null, [externo(u, t)])))]);
  }

  function sinResultados(cont) {
    const guias = S.indice.registros.filter(r => r.clase === "guia" && r.destacada)
      .sort((a, b) => a.orden - b.orden).slice(0, 6);
    cont.append(el("div", { class: "sin-resultados" }, [
      el("p", { texto: "Esta página solo trata problemas de trabajo. Si el tuyo lo es, cuéntalo con otras palabras, por ejemplo «no me pagan» o «me botaron»." }),
      el("p", null, [el("a", { class: "boton", href: "denunciar.html", texto: "Ver dónde denunciar o pedir orientación" })]),
      guias.length ? el("p", { texto: "O elige una situación:" }) : null,
      guias.length ? filasGuias(guias) : null]));
  }

  function atajo(cont, texto, idFoco, idSeccion) {
    const b = el("button", { type: "button", class: "atajo", texto });
    b.addEventListener("click", () => {
      const s = $(idSeccion);
      if (s.tagName === "DETAILS") s.open = true;
      $(idFoco).focus(); s.scrollIntoView();
    });
    cont.append(b);
  }

  function pintar() {
    const cont = $("resultados"), atajos = $("atajos"), estado = $("estado");
    cont.replaceChildren();
    atajos.replaceChildren();
    const e = estadoForm();
    const hayConsulta = !!(e.q || e.tema || e.regimen);
    $("inicio").hidden = hayConsulta;
    $("acciones").hidden = !S.resultados.length;
    atajos.hidden = true;
    S.vista = null;
    if (!hayConsulta) { estado.textContent = ""; return; }
    if (!S.resultados.length) {
      estado.textContent = "No encontramos nada con esas palabras. Prueba con otras más simples o quita los filtros.";
      sinResultados(cont);
      return;
    }
    if (e.q && !S.forzada && dudosa(S.docs, e.q, S.cfg)) {
      estado.textContent = "Esto no parece un problema de trabajo.";
      $("acciones").hidden = true;
      sinResultados(cont);
      const d = el("details", { class: "mas-leyes dudosos" }, [
        el("summary", { texto: "Ver igual lo que encontramos (" + S.resultados.length + ")" })]);
      for (const c of CLASES) {
        const lista = S.resultados.filter(x => x.reg.clase === c).map(x => x.reg);
        if (!lista.length) continue;
        if (c === "guia") d.append(filasGuias(lista.slice(0, 3)));
        else d.append(seccion(c, S.cfg.etiquetas.clases[c], lista));
      }
      cont.append(d);
      return;
    }
    const v = S.vista = armar(S.resultados, S.porId,
      { texto: e.q, tema: e.tema, regimen: e.regimen, forzada: S.forzada, minimo: S.cfg.pesos.guia_principal_pct });
    const n = S.resultados.length;
    estado.textContent = (v.guia ? "Lo más parecido: " + v.guia.etiqueta + ". " : "")
      + n + (n === 1 ? " resultado." : " resultados.");

    if (v.guia) {
      cont.append(tarjetaRespuesta(v.guia));
      atajo(atajos, "Tu caso", "h-respuesta", "r-respuesta");
    }
    if (v.casos.length) {
      cont.append(el("section", { class: "grupo casos-parecidos", id: "r-casos", "aria-labelledby": "h-casos" }, [
        el("h2", { id: "h-casos", tabindex: "-1", texto: v.guia ? "Casos parecidos al tuyo" : "Casos parecidos" }),
        el("ul", { class: "casos" }, v.casos.map(caso))]));
      atajo(atajos, "Casos parecidos", "h-casos", "r-casos");
    }
    if (v.canales.length) {
      cont.append(seccion("canal", S.cfg.etiquetas.clases.canal, v.canales));
      atajo(atajos, "Dónde reclamar", "h-canal", "r-canal");
    }
    if (v.otras.length) {
      cont.append(el("section", { class: "grupo otras-guias", id: "r-guia", "aria-labelledby": "h-guia" }, [
        el("h2", { id: "h-guia", tabindex: "-1", texto: v.guia ? "Otras guías" : "Guías" }),
        filasGuias(v.otras.slice(0, 4))]));
      atajo(atajos, "Otras guías", "h-guia", "r-guia");
    }
    const resto = v.plazos.length + v.normas.length + v.decisiones.length;
    if (resto) {
      const d = el("details", { class: "mas-leyes", id: "r-leyes" }, [
        el("summary", { id: "h-leyes", texto: "Leyes, plazos y más decisiones (" + resto + ")" })]);
      d.open = S.leyes || (!v.guia && !v.casos.length && !v.canales.length);
      d.addEventListener("toggle", () => { S.leyes = d.open; });
      for (const [clase, lista] of [["plazo", v.plazos], ["norma", v.normas], ["resolucion", v.decisiones]]) {
        if (lista.length) d.append(seccion(clase, S.cfg.etiquetas.clases[clase], lista));
      }
      cont.append(d);
      atajo(atajos, "Leyes y plazos", "h-leyes", "r-leyes");
    }
    atajos.hidden = atajos.children.length < 2;
    const mejor = v.guia || (S.resultados.find(x => x.reg.clase !== "canal") || {}).reg;
    const tema = e.tema || (e.q && mejor ? mejor.temas[0] : "");
    const externas = fuentesOficiales(tema);
    if (externas) cont.append(externas);
  }

  function ejecutar() {
    if (!S.cfg) return;
    const e = estadoForm();
    S.abiertas.clear();
    S.leyes = false;
    S.resultados = buscar(S.docs, e.q, S.cfg, { tema: e.tema, regimen: e.regimen });
    pintar();
  }

  // ---------- sugerencias (combobox) ----------
  function cerrarSugerencias() {
    const q = $("q"), ul = $("sugerencias");
    if (!ul) return;
    ul.hidden = true;
    ul.replaceChildren();
    S.opciones = []; S.activa = -1;
    q.setAttribute("aria-expanded", "false");
    q.removeAttribute("aria-activedescendant");
    $("sugerencias-aviso").textContent = "";
  }

  function marcar(i) {
    const items = $("sugerencias").children;
    S.activa = i;
    for (let k = 0; k < items.length; k++) items[k].setAttribute("aria-selected", k === i ? "true" : "false");
    if (i >= 0) {
      $("q").setAttribute("aria-activedescendant", items[i].id);
      items[i].scrollIntoView({ block: "nearest" });
    } else $("q").removeAttribute("aria-activedescendant");
  }

  // Elegir una situación la busca; elegir una pregunta abre su respuesta (la dirección solo lleva el id)
  function elegir(s) {
    clearTimeout(S.espera);
    cerrarSugerencias();
    if (s.clase === "resolucion") { location.href = "decisiones/" + encodeURIComponent(s.id) + ".html"; return; }
    $("q").value = s.texto;
    S.forzada = s.id;
    limpiarDireccion();
    ejecutar();
    $("estado").focus();
    $("estado").scrollIntoView();
  }

  function mostrarSugerencias() {
    if (!S.cfg) return;
    const lista = sugerir(S.sugerencias, $("q").value, S.cfg);
    cerrarSugerencias();
    if (!lista.length) return;
    S.opciones = lista;
    const ul = $("sugerencias");
    lista.forEach((s, i) => {
      const li = el("li", { id: "sugerencia-" + i, class: "sugerencia", role: "option", "aria-selected": "false" }, [
        el("span", { class: "sugerencia-texto", texto: s.texto }),
        el("span", { class: "sugerencia-tipo", texto: s.clase === "guia" ? "Situación" : "Pregunta resuelta" })]);
      // Que el toque o clic no le quite el foco a la caja antes de elegir
      li.addEventListener("mousedown", ev => ev.preventDefault());
      li.addEventListener("click", () => elegir(s));
      ul.append(li);
    });
    ul.hidden = false;
    $("q").setAttribute("aria-expanded", "true");
    $("sugerencias-aviso").textContent = lista.length + (lista.length === 1 ? " sugerencia." : " sugerencias.")
      + " Usa las flechas para elegir.";
  }

  function prepararCombo() {
    const q = $("q");
    q.setAttribute("role", "combobox");
    q.setAttribute("aria-autocomplete", "list");
    q.setAttribute("aria-controls", "sugerencias");
    q.setAttribute("aria-expanded", "false");
    q.setAttribute("autocomplete", "off");
    const ul = el("ul", { id: "sugerencias", class: "sugerencias", role: "listbox", "aria-label": "Sugerencias" });
    ul.hidden = true;
    q.closest(".buscador").after(ul, el("p", { id: "sugerencias-aviso", class: "solo-lector", role: "status", "aria-live": "polite" }));
    q.addEventListener("blur", cerrarSugerencias);
    q.addEventListener("keydown", ev => {
      if (ev.isComposing) return;
      const n = S.opciones.length;
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        if (!n) { mostrarSugerencias(); if (!S.opciones.length) return; }
        ev.preventDefault();
        const total = S.opciones.length, paso = ev.key === "ArrowDown" ? 1 : -1;
        marcar(S.activa < 0 ? (paso > 0 ? 0 : total - 1) : (S.activa + paso + total) % total);
      } else if (ev.key === "Enter" && n && S.activa >= 0) {
        ev.preventDefault();
        elegir(S.opciones[S.activa]);
      } else if (ev.key === "Escape" && n) {
        ev.preventDefault();
        cerrarSugerencias();
      }
    });
  }

  // Si se llegó con un enlace de búsqueda, al cambiarla se quita de la dirección
  function limpiarDireccion() {
    if (location.hash) history.replaceState(null, "", location.pathname);
  }

  function markdownResultados() {
    const e = estadoForm(), et = S.cfg.etiquetas, base = location.href.split(/[?#]/)[0].replace(/index\.html$/, "");
    const L = ["# Resultados de Defensa laboral Perú", "", "> " + S.indice.aviso,
      "> Cita el enlace oficial de cada ficha. Si dice SIN VERIFICAR, avísalo.", ""];
    L.push("- Consulta: " + (e.q || "(sin texto)"));
    if (e.tema) L.push("- Tema: " + et.temas[e.tema]);
    if (e.regimen) L.push("- Régimen: " + et.regimenes[e.regimen]);
    L.push("- Datos generados el " + S.indice.generado, "- Todos los datos: " + base + "datos/indice.json", "");
    for (const c of CLASES) {
      const lista = S.resultados.filter(x => x.reg.clase === c);
      if (!lista.length) continue;
      L.push("## " + et.clases[c], "");
      for (const x of lista) L.push(fichaMd(x.reg, et, S.porId, base));
    }
    const yaEstan = new Set(S.resultados.map(x => x.reg.id));
    const extra = S.vista ? S.vista.casos.filter(r => !yaEstan.has(r.id)) : [];
    if (extra.length) L.push("## Casos parecidos", "", ...extra.map(r => fichaMd(r, et, S.porId, base)));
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
    // La misma versión de este archivo, para no mezclar datos nuevos con copias viejas del navegador
    const version = new URL(document.querySelector('script[src*="buscador.js"]').src).search;
    const cargar = u => fetch(u + version).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
    try {
      const [indice, pesos, sin, et] = await Promise.all(
        ["datos/indice.json", "pesos.json", "sinonimos.json", "etiquetas.json"].map(cargar));
      S.indice = indice;
      S.cfg = prepararConfig(pesos, sin, et);
      S.docs = prepararDocs(indice.registros, S.cfg);
      S.porId = new Map(indice.registros.map(r => [r.id, r]));
      S.sugerencias = prepararSugerencias(indice.registros, S.cfg);
    } catch (err) {
      $("estado").textContent = "No se pudo cargar el buscador. Revisa tu conexión y vuelve a abrir la página.";
      return;
    }
    llenarSelect($("tema"), S.cfg.etiquetas.temas);
    llenarSelect($("regimen"), S.cfg.etiquetas.regimenes, "todos");
    const e = leerEstado();
    // No pisar lo que la persona ya escribió mientras cargaba
    if (e.q || e.tema || e.regimen) ponerForm(e);
    ejecutar();
  }

  function enlazarEventos() {
    $("form").addEventListener("submit", ev => {
      ev.preventDefault();
      clearTimeout(S.espera);
      cerrarSugerencias();
      ejecutar();
      if (S.cfg && estadoForm().q) { $("estado").focus(); $("estado").scrollIntoView(); }
    });
    prepararCombo();
    $("q").addEventListener("input", () => {
      S.forzada = "";
      mostrarSugerencias();
      clearTimeout(S.espera);
      S.espera = setTimeout(() => { limpiarDireccion(); ejecutar(); }, 250);
    });
    for (const id of ["tema", "regimen"]) $(id).addEventListener("change", () => { limpiarDireccion(); ejecutar(); });
    $("limpiar").addEventListener("click", () => { S.forzada = ""; cerrarSugerencias(); ponerForm({ q: "", tema: "", regimen: "" }); limpiarDireccion(); ejecutar(); $("q").focus(); });
    $("copiar-agente").addEventListener("click", () => copiar(markdownResultados(), "Copiado. Pégalo en la conversación con tu agente."));
    $("copiar-enlace").addEventListener("click", () => copiar(enlaceBusqueda(), "Enlace copiado."));
    window.addEventListener("hashchange", () => {
      if (!/(^#|&)(q|tema|regimen)=/.test(location.hash)) return;
      S.forzada = ""; cerrarSugerencias(); ponerForm(leerEstado()); ejecutar();
    });
  }

  enlazarEventos();
  iniciar();
})(typeof window !== "undefined" ? window : globalThis);
