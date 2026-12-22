# Defensa-laboral: buscador de leyes laborales y resoluciones de SUNAFIL

Si se hizo /clear o /compact, leer en este orden: este archivo, `docs/00-retomar.md` y las últimas entradas de `BITACORA.md`.

Responder siempre en **español**.

**Al terminar cada sesión:** entrada en `BITACORA.md`, actualizar `docs/00-retomar.md` y, si aplica, los docs 04 a 08.

## Objetivo
Página pública y gratuita para que un trabajador del Perú, o el agente de IA que lo ayuda, encuentre con palabras comunes la ley, la resolución, el plazo y el canal de denuncia que le sirven, siempre con enlace a la fuente oficial. Detalle en `docs/01-objetivos.md`.

## Estructura
| Ruta | Qué es |
|---|---|
| GitHub | https://github.com/rodrigohermoza/defensa-laboral-peru (**público**), rama `main`. Commits con el seudónimo **Defensa-laboral** y el correo privado de GitHub (ya en la configuración local de git); nunca nombre ni correo reales. |
| Página | https://rodrigohermoza.github.io/defensa-laboral-peru/ . `.github/workflows/pages.yml` prueba, construye y publica en cada push a `main`. |
| `docs/` | Cuaderno del proyecto. Índice en `docs/README.md`. |
| `BITACORA.md` | Log por sesión. |
| `data/manual/*.json` | Las fichas: `normas`, `resoluciones`, `plazos`, `canales`, `guias`, y además `preguntas`, `comparacion` y `rutas`. Única fuente de verdad; esquema en `docs/03-esquema-datos.md`. |
| `sitio/` | Web estática (HTML, CSS y JS sin dependencias) y `sinonimos.json`. |
| `scripts/construir.py` | Valida las fichas y arma `_site/` (web, `datos/`, `temas/*.md`, `llms.txt`). |
| `scripts/paginas.py` | Plantillas HTML: inicio, guías y derechos. |
| `scripts/denunciar.py` | Asistente para denunciar: rutas, borrador y todos los canales. |
| `scripts/decisiones.py` | Páginas de casos ya decididos. |
| `scripts/buscar.py` | El mismo buscador en la terminal, para agentes. |
| `scripts/revisar_enlaces.py` | Comprueba los enlaces → `results/enlaces.md`. |
| `tests/` | Pruebas con `unittest`; los datos de ejemplo son ficticios. |
| `Makefile` | `make construir`, `make probar`, `make enlaces`, `make ver` (http://127.0.0.1:8770). |
| `_site/` | Se regenera; fuera de git. |

Todo con Python estándar. Sin paquetes.

## Reglas de contenido
- **Nada de memoria:** cada número, fecha, artículo, criterio y plazo sale de una página abierta. Si no se abrió, `verificado: null`.
- Cada derecho de una guía cita el `id` de una ficha verificada. Lenguaje simple, de tú.
- Solo fichas, resúmenes propios y enlaces. Ni textos completos ni PDF en el repositorio.
- Ningún nombre de trabajadores, aunque la resolución sea pública.
- La web no recoge ni envía datos: sin cookies, analítica ni servidor.
- Orienta, no asesora. No debe parecer un sitio del Estado.

## Reglas del autor (no negociables)
- **Todo gratis.**
- **No instalar ni descargar** sin aprobación, indicando qué es y cuánto pesa.
- Commits sin coautoría ni menciones a Claude.
- Si se usan agentes, reportar función, qué hizo, tokens y tiempo (`docs/08-agentes.md`).
- Presentar el plan antes de cambios grandes.
- No modificar otros proyectos (solo leer).
- Sin datos personales del autor en lo público.
