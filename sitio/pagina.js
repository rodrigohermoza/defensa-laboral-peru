"use strict";
/* Mejoras de las páginas de texto: compartir, imprimir, orientador y tabla. No envía ni guarda nada. */
(function () {
  const $ = id => document.getElementById(id);
  for (const n of document.querySelectorAll(".solo-js")) n.hidden = false;

  const compartir = $("compartir");
  if (compartir) compartir.addEventListener("click", async () => {
    const url = location.href.split("#")[0];
    const aviso = $("aviso-compartir");
    try {
      if (navigator.share) { await navigator.share({ title: document.title, url }); return; }
      await navigator.clipboard.writeText(url);
      aviso.textContent = "Enlace copiado.";
    } catch (err) {
      if (err && err.name !== "AbortError") aviso.textContent = "Copia la dirección de la barra del navegador.";
    }
  });
  const imprimir = $("imprimir");
  if (imprimir) imprimir.addEventListener("click", () => window.print());
  // Al imprimir se abre lo plegado
  window.addEventListener("beforeprint", () => { for (const d of document.querySelectorAll("details")) d.open = true; });

  const orientador = $("orientador");
  if (orientador) {
    const tarjetas = Array.from(document.querySelectorAll(".canal-entero"));
    const elegido = nombre => {
      const x = orientador.querySelector('input[name="' + nombre + '"]:checked');
      return x ? x.value : "";
    };
    const filtrar = () => {
      const p = elegido("publico"), n = elegido("necesidad");
      let cuantos = 0;
      for (const t of tarjetas) {
        const publico = t.dataset.publico.split(" ");
        const ok = (!p || p === "nose" || publico.includes("todos") || publico.includes(p))
          && (!n || t.dataset.necesidad.split(" ").includes(n));
        t.hidden = !ok;
        if (ok) cuantos++;
      }
      for (const g of document.querySelectorAll(".grupo-canales")) g.hidden = !g.querySelector(".canal-entero:not([hidden])");
      // Con pocos resultados se muestran los pasos de una vez
      const visibles = tarjetas.filter(t => !t.hidden);
      for (const t of visibles) t.querySelector("details").open = visibles.length <= 3 || t.id === "sunafil-denuncia-virtual";
      document.querySelector(".distingue").hidden = Boolean(p || n);
      $("cuantos").textContent = !p && !n ? "" : cuantos === 0 ? "No hay un canal para esa combinación. Prueba con «Ver todos»."
        : cuantos + (cuantos === 1 ? " canal para tu caso." : " canales para tu caso.");
    };
    orientador.addEventListener("change", filtrar);
    orientador.addEventListener("submit", ev => ev.preventDefault());
    orientador.addEventListener("reset", () => setTimeout(filtrar, 0));
    // Un enlace a una tarjeta filtrada la vuelve a mostrar
    const abrirEnlazada = () => {
      const t = $(location.hash.slice(1));
      if (!t || !t.classList.contains("canal-entero")) return;
      if (t.hidden) orientador.reset();
      setTimeout(() => { t.querySelector("details").open = true; t.scrollIntoView(); }, 0);
    };
    window.addEventListener("hashchange", abrirEnlazada);
    abrirEnlazada();
  }

  const selector = $("regimen-tabla");
  if (selector && window.matchMedia) {
    const angosto = window.matchMedia("(max-width: 47.99rem)");
    const caja = selector.closest(".elegir");
    const mostrar = () => {
      caja.hidden = !angosto.matches;
      for (const c of document.querySelectorAll("#comparacion [data-col]")) {
        c.hidden = angosto.matches && c.dataset.col !== selector.value;
      }
      $("comparacion").classList.toggle("una-columna", angosto.matches);
    };
    selector.addEventListener("change", mostrar);
    angosto.addEventListener("change", mostrar);
    window.addEventListener("beforeprint", () => { for (const c of document.querySelectorAll("#comparacion [data-col]")) c.hidden = false; });
    window.addEventListener("afterprint", mostrar);
    mostrar();
  }
})();
