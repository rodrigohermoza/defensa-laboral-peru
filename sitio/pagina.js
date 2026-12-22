"use strict";
/* Mejoras de las páginas de texto: compartir, imprimir y tabla. No envía ni guarda nada. */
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
