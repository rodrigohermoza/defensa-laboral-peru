"use strict";
/* Asistente de denunciar.html. Lee datos/rutas.json (del propio sitio). Las respuestas y lo que se
   escribe se quedan en la página: no se envían, no se guardan y no van en la dirección. */
(function () {
  const caja = document.getElementById("asistente");

  // Un enlace a una tarjeta o pregunta la abre
  const abrirEnlazada = () => {
    const t = document.getElementById(location.hash.slice(1));
    if (!t) return;
    const d = t.matches("details") ? t : t.classList.contains("canal-entero") ? t.querySelector("details") : null;
    if (d) { d.open = true; t.scrollIntoView(); }
  };
  window.addEventListener("hashchange", abrirEnlazada);
  abrirEnlazada();
  if (!caja) return;

  const $ = s => caja.querySelector(s);
  const el = (tag, clase, hijos) => {
    const n = document.createElement(tag);
    if (clase) n.className = clase;
    for (const h of [].concat(hijos === undefined || hijos === null ? [] : hijos)) {
      if (h) n.append(h);
    }
    return n;
  };
  const enlace = (href, texto, clase) => {
    const a = el("a", clase, texto);
    a.href = href;
    if (/^https?:/.test(href)) { a.target = "_blank"; a.rel = "noopener noreferrer"; }
    return a;
  };
  const boton = (texto, clase, accion) => {
    const b = el("button", clase, texto);
    b.type = "button";
    b.addEventListener("click", accion);
    return b;
  };
  const lista = (tag, textos) => el(tag, null, textos.map(x => el("li", null, x)));

  let datos = null, guia = "", tipo = "", nose = false, sigue = "", paso = 1;
  const ruta = $(".ruta"), borrador = $(".borrador"), atras = $(".atras"), progreso = $(".progreso");
  const preguntas = Array.from(caja.querySelectorAll(".pregunta"));
  const form = document.getElementById("borrador-form");

  const fijarDireccion = () => {
    history.replaceState(null, "", location.pathname + location.search + (guia ? "#caso=" + guia : ""));
  };

  function mostrar(n, enfocar) {
    paso = n;
    for (const p of preguntas) p.hidden = Number(p.dataset.paso) !== n;
    ruta.hidden = n !== 4;
    if (n !== 4) borrador.hidden = true;
    atras.hidden = n === 1;
    progreso.textContent = n === 4 ? "Listo: esta es tu ruta." : n + " de 3";
    document.body.classList.toggle("con-ruta", n === 4);
    if (n === 4) pintar();
    if (enfocar) (n === 4 ? ruta : preguntas[n - 1]).querySelector("h2").focus();
  }

  function elegirGuia(id, enfocar) {
    guia = id; tipo = datos.guias[id].fijo || ""; nose = false; sigue = "";
    form.reset();
    mostrar(tipo ? 3 : 2, enfocar);
  }

  for (const p of preguntas) {
    p.addEventListener("click", ev => {
      const b = ev.target.closest(".opcion");
      if (!b) return;
      const v = b.dataset.valor;
      if (p.dataset.paso === "1") { elegirGuia(v, true); fijarDireccion(); }
      else if (p.dataset.paso === "2") { nose = v === "nose"; tipo = nose ? "privado" : v; mostrar(3, true); }
      else { sigue = v; mostrar(4, true); }
    });
  }
  atras.addEventListener("click", () => {
    const n = paso === 4 ? 3 : paso === 3 && datos.guias[guia].fijo ? 1 : paso - 1;
    if (n === 1) { guia = ""; fijarDireccion(); }
    mostrar(n, true);
  });

  const reiniciar = () => { guia = ""; form.reset(); fijarDireccion(); mostrar(1, true); };

  function botonesCanal(c) {
    const p = el("p", "botones");
    if (c.url) p.append(enlace(c.url, c.accion + " ↗", "boton"));
    if (c.telefono) p.append(c.tel ? enlace("tel:" + c.tel, "Llamar: " + c.telefono, "boton secundario")
      : el("span", null, "Teléfono: " + c.telefono));
    return [p, el("p", "chico", [el("span", c.oficial ? "chip" : "chip alerta", c.oficial ? "Sitio oficial" : "Sitio no oficial"),
      " " + c.verificado])];
  }

  function detalleCanal(c, porQue) {
    const chips = (c.gratis === true ? ["Gratis"] : []).concat(c.modo);
    return [
      el("h4", null, enlace("#" + c.id, c.nombre)),
      el("p", "por-que", porQue + "."),
      chips.length ? el("p", "chips", chips.map(x => el("span", "chip", x))) : null,
      el("p", null, c.resumen),
      c.costo && c.gratis !== true ? el("p", null, "Costo: " + c.costo) : null
    ].concat(botonesCanal(c));
  }

  function seccion(titulo, hijos) {
    return el("li", "ruta-paso", [el("h3", null, titulo)].concat(hijos));
  }

  function pintar() {
    const g = datos.guias[guia], r = g.rutas[tipo], elegida = r[sigue];
    const canales = elegida ? elegida.canales.map(x => ({ c: datos.canales[x.id], porQue: x.por_que })) : [];
    ruta.textContent = "";
    const titulo = el("h2", null, "Tu ruta: " + g.etiqueta);
    titulo.tabIndex = -1;
    ruta.append(titulo);
    if (nose) ruta.append(el("p", "ojo", "Como no sabes, te mostramos la ruta de una empresa privada. Si tu empleador es una entidad pública o una casa, vuelve atrás y elígelo."));
    if (tipo === "micro") ruta.append(el("p", "ojo", "No toda microempresa pasa al gobierno regional: depende de que figure en el listado regional. Revisa la ficha del canal."));

    if (r.alerta || r.plazos.length) {
      const s = el("section", "ruta-plazo", el("h3", null, "Ojo con el tiempo"));
      if (r.alerta) s.append(el("p", "alerta", r.alerta));
      // A la vista: el primero y el de demandar por despido, que es corto y no se recupera
      const otros = el("details", "otros-plazos", el("summary", null, "Otros plazos"));
      r.plazos.forEach((p, i) => {
        (i && !p.clave ? otros : s).append(el("div", "un-plazo", [
          el("h4", null, p.titulo), el("p", p.plazo.length > 30 ? "plazo-grande largo" : "plazo-grande", p.plazo),
          el("p", null, "Se cuenta: " + p.desde),
          p.aviso ? el("p", "ojo", p.aviso) : null,
          p.ojo ? el("details", null, [el("summary", null, "Ojo con este plazo"), el("p", null, p.ojo)]) : null,
          el("p", "fuente", [p.url ? enlace(p.url, "Fuente ↗") : null, " " + p.verificado])
        ]));
      });
      if (otros.children.length > 1) s.append(otros);
      ruta.append(s);
    }

    const pasos = el("ol", "ruta-pasos");
    if (g.pruebas.length) {
      pasos.append(seccion("Junta esto", [el("ul", "pruebas", g.pruebas.map(x => {
        const casilla = el("input");
        casilla.type = "checkbox"; casilla.autocomplete = "off";
        return el("li", null, el("label", null, [casilla, " ", el("span", null, x)]));
      })), el("p", "chico", "Las marcas no se guardan.")]));
    }
    if (!canales.length) {
      pasos.append(seccion("Elige un canal", el("p", null, "Mira la lista de todos los canales, más abajo.")));
    } else {
      const uno = canales[0], c = uno.c;
      pasos.append(seccion("Empieza aquí", detalleCanal(c, uno.porQue).concat([
        c.ten_a_mano.length ? el("div", "ten-a-mano", [el("h5", null, "Ten a mano"), lista("ul", c.ten_a_mano)]) : null,
        c.pasos.length ? el("div", "como", [el("h5", null, "Cómo hacerlo"), el("ol", "pasos", c.pasos.map(p =>
          el("li", null, p.detalle ? [el("strong", null, p.titulo), el("p", null, p.detalle)] : el("p", null, p.titulo))))]) : null,
        c.no_sirve_para ? el("p", null, "No sirve para: " + c.no_sirve_para) : null
      ])));
      if (canales.length > 1) {
        pasos.append(seccion("Si no se resuelve", canales.slice(1).map(x =>
          el("div", "siguiente-canal", detalleCanal(x.c, x.porQue)))));
      }
    }
    const despues = [];
    if (canales.length) {
      const c = canales[0].c;
      if (c.que_pasa_despues) despues.push(el("p", null, c.que_pasa_despues));
      if (c.seguimiento) despues.push(el("p", null, enlace(c.seguimiento, "Ver cómo va mi denuncia ↗", "boton secundario")));
      if (c.si_no_responden) despues.push(el("p", null, "Si no te responden: " + c.si_no_responden));
    }
    for (const q of datos.respuestas[sigue]) {
      despues.push(el("details", null, [el("summary", null, q.pregunta), el("p", null, q.respuesta)]));
    }
    despues.push(el("p", null, enlace("derechos/" + guia + ".html", "Lee la guía completa: " + g.titulo, "mas")));
    pasos.append(seccion("Qué pasa después", despues));
    ruta.append(pasos);

    const aviso = el("span", "aviso-ruta");
    aviso.setAttribute("role", "status");
    ruta.append(el("p", "botones", [
      boton("Copiar mi ruta", null, () => copiar(textoRuta(g, r, canales), aviso, "Ruta copiada.")),
      boton("Compartir", "secundario", () => compartir(aviso)),
      boton("Imprimir", "secundario", () => window.print()),
      boton("Empezar de nuevo", "secundario", reiniciar), aviso
    ]), el("p", "chico", "Es orientación, no asesoría legal."));

    const clase = elegida && elegida.borrador;
    borrador.hidden = !clase;
    if (clase) {
      $("#h-borrador").textContent = clase === "denuncia" ? "Escribe tu denuncia"
        : clase === "carta" ? "Escribe tu carta" : "Ordena tu caso para la consulta";
      const virtual = esVirtual(elegida);
      $(".copiar-descripcion").hidden = !virtual;
      $(".cuenta").hidden = !virtual;
      vista();
    }
  }

  function textoRuta(g, r, canales) {
    const L = ["Mi ruta: " + g.etiqueta, ""];
    if (r.alerta) L.push(r.alerta, "");
    for (const p of r.plazos) L.push("Plazo (" + p.titulo + "): " + p.plazo);
    if (g.pruebas.length) L.push("", "Juntar:", ...g.pruebas.map(x => "- " + x));
    canales.forEach((x, i) => {
      L.push("", (i + 1) + ". " + x.c.nombre + " - " + x.porQue + ".");
      if (x.c.url) L.push(x.c.url);
      if (x.c.telefono) L.push("Teléfono: " + x.c.telefono);
    });
    L.push("", "Guía: " + new URL("derechos/" + guia + ".html", location.href).href);
    return L.join("\n");
  }

  async function copiar(texto, aviso, listo) {
    try { await navigator.clipboard.writeText(texto); aviso.textContent = listo; }
    catch (err) { aviso.textContent = "No se pudo copiar. Selecciona el texto y cópialo."; }
  }

  async function compartir(aviso) {
    const url = location.href.split("#")[0] + "#caso=" + guia;
    try {
      if (navigator.share) { await navigator.share({ title: document.title, url }); return; }
      await navigator.clipboard.writeText(url);
      aviso.textContent = "Enlace copiado. No incluye tus respuestas ni lo que escribiste.";
    } catch (err) {
      if (err && err.name !== "AbortError") aviso.textContent = "Copia la dirección de la barra del navegador.";
    }
  }

  function textoBorrador() {
    const g = datos.guias[guia], elegida = g.rutas[tipo][sigue];
    const v = (id, hueco) => document.getElementById("b-" + id).value.trim() || "[" + hueco + "]";
    const primero = elegida.canales[0] && elegida.canales[0].id;
    const titulo = elegida.borrador === "carta" ? "CARTA A MI EMPLEADOR"
      : elegida.borrador === "consulta" ? "RESUMEN DE MI CASO"
      : primero === "gobierno-regional-microempresa" ? "DENUNCIA LABORAL ANTE EL GOBIERNO REGIONAL"
      : "DENUNCIA LABORAL ANTE SUNAFIL";
    const L = [titulo, "", "Asunto: " + g.etiqueta,
      "Empleador: " + v("empresa", "nombre de la empresa"),
      "RUC: " + v("ruc", "RUC de la empresa"),
      "Dirección del centro de trabajo: " + v("direccion", "dirección"),
      "Mi cargo: " + v("cargo", "tu cargo"),
      "Fechas: " + v("fechas", "fechas"),
      "Situación: " + (sigue === "si" ? "sigo trabajando ahí" : "ya no trabajo ahí"),
      "", "Qué pasó:", v("hechos", "cuenta qué pasó, en orden"),
      "", "Qué pido:", v("pido", "qué pides")];
    return L.join("\n");
  }
  // El portal de SUNAFIL pide los demás datos por separado y deja poco espacio para contar el caso
  const MAXIMO = 800;
  const esVirtual = r => !!r && r.borrador === "denuncia" && !!r.canales[0] && r.canales[0].id === "sunafil-denuncia-virtual";
  function descripcion() {
    const v = id => document.getElementById("b-" + id).value.trim();
    return [v("fechas") && "Fechas: " + v("fechas"), v("hechos"), v("pido") && "Pido: " + v("pido")].filter(Boolean).join("\n");
  }
  function vista() {
    $(".borrador-vista").textContent = textoBorrador();
    const n = descripcion().length;
    $(".cuenta").textContent = "El formulario de SUNAFIL acepta hasta " + MAXIMO + " caracteres para contar tu caso. Llevas " + n
      + (n > MAXIMO ? ": recorta " + (n - MAXIMO) + "." : ".");
    $(".cuenta").classList.toggle("pasado", n > MAXIMO);
    $(".copiar-descripcion").disabled = !n;
  }
  form.addEventListener("input", vista);
  form.addEventListener("change", vista);
  form.addEventListener("submit", ev => ev.preventDefault());
  $(".copiar-descripcion").addEventListener("click", () =>
    copiar(descripcion(), $(".aviso-borrador"), "Copiado. Pégalo donde el formulario pide contar los hechos."));
  $(".copiar-borrador").addEventListener("click", () =>
    copiar(textoBorrador(), $(".aviso-borrador"), "Texto copiado."));

  const desdeDireccion = enfocar => {
    const m = /^#caso=([a-z0-9-]+)$/.exec(location.hash);
    if (m && Object.prototype.hasOwnProperty.call(datos.guias, m[1])) { elegirGuia(m[1], enfocar); return true; }
    return false;
  };

  fetch(caja.dataset.datos).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
    datos = d;
    caja.hidden = false;
    const fijo = document.querySelector(".primer-paso");
    if (fijo) fijo.hidden = true;
    if (!desdeDireccion(false)) mostrar(1, false);
    window.addEventListener("hashchange", () => desdeDireccion(true));
  }).catch(() => { /* sin datos se queda la lista fija */ });
})();
