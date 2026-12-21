# Fuentes de resoluciones (probadas el 2026-12-19)

Todo se probó con `curl` y un User-Agent de navegador normal. No se evadió ningún bloqueo.

## 1. SUNAFIL en gob.pe (la mejor fuente, abierta)
- `sunafil.gob.pe` redirige a `https://www.gob.pe/sunafil`.
- Listado: `https://www.gob.pe/institucion/sunafil/normas-legales`
- Filtros del formulario: `filter[type]` (tipo de norma; 145 = Resolución de Sala Plena), `filter[terms]` (texto), `filter[start_date]`, `filter[end_date]`, `filter[order]` (`publication_desc`, `publication_asc`, `rule_title_asc`, `rule_title_desc`), `filter[per_page]` (25, 50, 100), `sheet` (página).
- Acepta parámetros en la URL. Ejemplo probado, devuelve las 58 Salas Plenas de 2021 a 2025 en una sola página:
  `https://www.gob.pe/institucion/sunafil/normas-legales?filter%5Btype%5D=145&filter%5Bper_page%5D=100&filter%5Border%5D=publication_asc`
- También probado: `...normas-legales?filter%5Bterms%5D=sala+plena` (texto libre).
- Formato: HTML estático (no hace falta JavaScript). Cada ficha, p. ej. `/institucion/sunafil/normas-legales/5639176-011-2024-sunafil-tfl`, trae número, fecha de publicación, sumilla (con los fundamentos que son precedente) y enlace al PDF en `cdn.www.gob.pe`.
- Bloqueo: ninguno ni CAPTCHA. Se leyeron unas 60 fichas con 0,5 s de pausa.
- Límite: el listado de Sala Plena llega hasta la 003-2025 (jun. 2025). Las 004-2025, 008-2025 y 010-2025 existen (El Peruano y LP Derecho) pero no aparecieron allí.
- Las resoluciones de la Primera Sala (recursos de revisión individuales) no están en este listado. No se halló un buscador oficial propio para ellas.

## 2. El Peruano
- Notas en `elperuano.pe/noticia/...` se leen por curl (HTML). Sirven como orientación, no como fuente primaria.
- `busquedas.elperuano.pe/normaslegales/?q=...` devolvió 404 con esa ruta; no se halló otro buscador estable. La sección "Precedentes vinculantes" de la edición del día publica las Salas Plenas completas.

## 3. Tribunal Constitucional
- Buscador: `https://jurisprudencia.sedetc.gob.pe/`. Es una aplicación JavaScript (Nuxt); con curl solo devuelve una página vacía, y `?q=` no filtra. No es automatizable sin navegador.
- Los PDF sí son directos y abiertos, con patrón `https://www.tc.gob.pe/jurisprudencia/AAAA/NNNNN-AAAA-AA.pdf` (probado con 0206-2005, 05057-2013, 01124-2001, 01956-2024). Algunos años o números dan 404 (p. ej. 00976-2001 con el año 2001).
- Los PDF antiguos son escaneos con OCR; el texto sale con errores.
- Basta con el número de expediente y el año para armar el enlace.

## 4. Poder Judicial
- `https://www.pj.gob.pe` redirige a `https://www.gob.pe/pj`; la ruta de jurisprudencia de la Corte Suprema probada dio redirección (302) y no se logró abrir un buscador.
- No se encontró listado oficial abierto de casaciones laborales ni de precedentes vinculantes laborales. Quedó pendiente probar el portal de jurisprudencia del PJ con navegador.
- Las casaciones se conocen hoy por notas de El Peruano y por LP Derecho.

## 5. LP Derecho (solo apoyo, no oficial)
- `img.lpderecho.pe/wp-content/uploads/...pdf`: los PDF se descargan (probado con varios). Las páginas `lpderecho.pe/...` respondieron 403 a curl. No usar como enlace principal.

## Viabilidad de recolectar el listado completo (solo metadatos y enlaces)
- Sala Plena SUNAFIL: sí, es viable y barato. Un listado con `per_page=100` más una visita por ficha para sumilla, fecha y PDF. Unas 60 peticiones.
- Plan sugerido: script en `scripts/` que cree `data/auto/` con número, fecha, sumilla y enlaces, y un curador humano que añada temas y resumen. Repetir cada mes.
- TC: solo viable por expediente conocido (patrón de PDF). El buscador requiere navegador.
- Primera Sala, Corte Suprema y Poder Judicial: no viable por ahora sin un buscador oficial abierto. Hay que alimentarlos a mano.
- Respetar pausas entre peticiones y no descargar PDF en masa; enlazar es suficiente.

## Notas de trabajo de la segunda vuelta (2026-12-19)
- Los 25 PDF de Sala Plena de gob.pe son texto, no imagen. Se leyeron los fundamentos citados en cada sumilla, en dos columnas: `gs -sDEVICE=txtwrite -dTextFormat=0` entrega las coordenadas y hay que separar columnas por posición x (la salida plana mezcla ambas).
- Leídos de verdad: las 25 Salas Plenas con PDF oficial, solo los fundamentos precedente (lectura parcial del resto). 008-2025 y 010-2025 se leyeron en la copia de LP Derecho.
- No leídos: 004-2025 (sin PDF abierto; LP Derecho da 403), 899-2023 y Cas. 1485-2021 (solo notas de prensa).
- Rangos exactos copiados de la sumilla de gob.pe. La 002-2024 no incluye el 6.38; la 024-2024 no incluye el 6.19.
- El inciso c) del art. 30 de la LPCL (traslado a otro lugar con el propósito de perjudicar) se confirmó en la 005-2024.
- `a_favor_de` cambió en: 004-2022, 007-2022, 008-2022, 009-2022, 004-2023, 005-2024, 007-2024, 022-2024, 024-2024, 025-2024, 001-2025, 002-2025, 008-2025 y 010-2025.

## Precedentes en El Peruano (probado el 2026-12-21)
- Ediciones por mes: `POST https://diariooficial.elperuano.pe/Jurisprudencia/Filtro` con `ddwANO` y `ddwMES`.
- PDF oficial de cada edición: `https://epdoc2.elperuano.pe/EpPo/Descarga.asp?Referencias=...` Así se hallaron las Salas Plenas 004, 008 y 010-2025, que no están en gob.pe.
