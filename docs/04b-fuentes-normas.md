# Fuentes de normas laborales (probadas el 2026-12-19)

Pruebas hechas con `curl` y un User-Agent de navegador. Ningún portal pidió CAPTCHA ni bloqueó la lectura. No se usó el navegador integrado.

## 1. El Peruano: "Normas Legales Actualizadas" (la mejor para nosotros)
- Lista de normas compiladas: https://diariooficial.elperuano.pe/Normas/normasactualizadas
- Cada texto actualizado es un PDF con texto extraíble: `https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=35` (TUO D. Leg. 728). Otros ids usados: 1 Constitución, 37 CTS, 38 Ley 29783, 47 Ley 28806, 48 NLPT, 120048 jornada.
- Enlaces estables: el `idNorma` parece fijo, pero el PDF se reemplaza cuando se actualiza la compilación (cambia la fecha de la portada). Anotar siempre la fecha de la compilación.
- Búsqueda por URL: sí, vía JSON. Ejemplo probado: `https://diariooficial.elperuano.pe/Normas/consultarNormasActualizadas?Titulo=jornada&NroNorma=&PalabrasClave=&IdMateria=` devuelve la lista con `IdNorma`. Con todos los filtros vacíos devuelve 157 normas pero pesa 38 MB (incluye imágenes de portada): evitar, filtrar siempre por `Titulo`.
- Lectura automática: permitida. `robots.txt` solo bloquea `/NormasElperuano/`, `/EdicionDigital/`. Los PDF de dos columnas salen entrelazados con `gs -sDEVICE=txtwrite`; conviene separar columnas (se logró con `-dTextFormat=0`).
- Cuidado: la fecha de la portada puede ser vieja (p. ej. 2016 o 2018 para algunas normas). Un texto compilado no es el texto oficial de publicación.

## 2. El Peruano: buscador de normas (busquedas.elperuano.pe)
- URL: https://busquedas.elperuano.pe/ ; la página de cada norma, p. ej. https://busquedas.elperuano.pe/normaslegales/ley-del-regimen-laboral-agrario-y-de-incentivos-para-el-sect-ley-n-31110-1916568-7/ , trae el texto completo en el HTML (se leyó sin JavaScript).
- Enlaces estables: sí (el sufijo numérico `1916568-7` identifica la edición y el dispositivo). También hay `https://busquedas.elperuano.pe/dispositivo/NL/1939453-3` y `/download/url/<slug>` para el PDF.
- Búsqueda por parámetro: la portada es una aplicación JavaScript (React). Parámetros vistos en su código: `?fechaIni=&fechaFin=&tipoPublicacion=&ci=ONLY&start=0`. Un parámetro de palabra clave no se pudo confirmar (probé `?q=` y devolvió la portada sin resultados en el HTML). No usar para búsqueda automática; sí para abrir una norma ya conocida.
- Bloqueo: no. `robots.txt` permite todo y publica un `sitemap.xml`.

## 3. Congreso: Archivo Digital de la Legislación del Perú
- https://leyes.congreso.gob.pe/ (normas con rango de ley desde 1904: leyes, decretos legislativos, DU; no decretos supremos).
- PDF directos estables. Leyes antiguas: `https://leyes.congreso.gob.pe/Documentos/Leyes/27321.pdf` (probado; también responden 29783, 28806, 27735, 27942, 29497, 26644, 29409, 28518). Leyes recientes devuelven 404 con ese patrón (30709, 31047, 31572). Textos consolidados: `.../Documentos/2016_2021/ADLP/Texto_Consolidado/31110-TXM.pdf` y `.../2021_2026/ADLP/Texto_Consolidado/32353-TXM.pdf` (probados).
- Algunos PDF antiguos son páginas escaneadas de El Peruano con texto ilegible para buscadores (Ley 27321): hubo que mirarlos como imagen.
- Búsqueda por parámetro: no. El formulario es ASP.NET con `POST` y `__VIEWSTATE`; no hay URL de búsqueda.
- Bloqueo: no se encontró bloqueo, pero `robots.txt` no existe (404).

## 4. gob.pe
- https://www.gob.pe/busquedas?term=ley%2029783&contenido[]=normas_legales (el buscador de la plataforma del Estado).
- Búsqueda por parámetro: sí, y es fácil de automatizar. Mismo URL con `.json`: `https://www.gob.pe/busquedas.json?term=ley%2029783&contenido[]=normas_legales` devuelve JSON con `results`, `total_count` y `filters`. Probado: devuelve resultados de "Ley N.° 29783". Los resultados mezclan normas, noticias y publicaciones de instituciones, y copias en sitios de terceros; hay que filtrar por entidad (MTPE, SUNAFIL).
- Enlaces estables: las páginas de normas en gob.pe suelen serlo, pero la ruta `/institucion/trabajo/normas-legales` dio 404 (usar la búsqueda).
- Bloqueo: no. `robots.txt` solo bloquea `/admin/` y parámetros `sheet`.

## 5. SPIJ (Ministerio de Justicia)
- https://spij.minjus.gob.pe/ redirige a `https://spij.minjus.gob.pe/spij-ext-web/#/inicio`, una aplicación de una sola página con rutas con `#`.
- No se pudo comprobar con `curl`: no devuelve contenido ni acepta búsqueda por parámetro en la URL. Su `robots.txt` da 404. Requiere navegador; no se usó. Tratarlo como no apto para lectura automática hasta probarlo.

## 6. SUNAFIL
- https://www.sunafil.gob.pe/ redirige a https://www.gob.pe/sunafil (200). No se revisó en este trabajo qué publica de resoluciones.

## Recomendación
1. Texto de una norma: compilación de El Peruano (id fijo) o su página en busquedas.elperuano.pe.
2. Leyes con consolidado: Congreso.
3. Descubrir una norma por palabra: `gob.pe/busquedas.json`.
4. Guardar siempre: URL abierta, fecha de apertura y fecha de la compilación.
