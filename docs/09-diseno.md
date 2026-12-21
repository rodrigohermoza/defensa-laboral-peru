# Diseño de la página (versión 2, 2026-12-21)

## Para quién
Una persona con un problema en el trabajo, en un celular modesto, nerviosa y sin vocabulario legal. En menos de un minuto debe saber: qué derecho tiene, cuánto tiempo le queda y a dónde ir.

## Páginas
| Página | Qué responde | Origen |
|---|---|---|
| `index.html` | "¿Qué te pasó?": buscador y situaciones comunes | plantilla + `guias.json` |
| `derechos/index.html` | Todas las guías, los derechos básicos y la comparación por tipo de trabajo | `guias.json`, `comparacion.json` |
| `derechos/<id>.html` | Una guía por problema: derechos, plazo, pasos, pruebas, dónde reclamar | `guias.json` + fichas |
| `denunciar.html` | Dónde y cómo: orientador de dos preguntas, pasos por portal, preguntas frecuentes | `canales.json`, `preguntas.json` |

Todo es HTML ya construido: se lee sin JavaScript. El JavaScript solo agrega buscador, filtros y compartir.

## Datos nuevos (`data/manual/`)
**guias.json** (lista):
`id`, `orden` (entero), `destacada` (bool: sale en el inicio), `etiqueta` (3 a 6 palabras, la situación), `titulo`, `en_corto` (1 a 3 frases), `alerta` (texto o null), `derechos` [{`texto`, `fuentes` [{`id` de una ficha, `articulo` texto o null}]}], `pasos` [{`titulo`, `detalle`}], `pruebas` [texto], `plazos`, `canales`, `normas`, `resoluciones`, `relacionadas` (listas de id; `relacionadas` apunta a guías), `temas`, `regimenes`, `palabras_clave`, `verificado`.

**comparacion.json**: {`verificado`, `nota`, `regimenes` [{`id`, `nombre`, `quien`}], `filas` [{`derecho`, `celdas` {id de régimen: texto}, `fuentes` [{`id`,`articulo`}]}]}.

**preguntas.json** (lista): `id`, `pregunta`, `respuesta`, `fuentes` [{`id`,`articulo`}], `verificado`.

**canales.json**, campos nuevos y opcionales: `pasos` [texto], `enlace_directo` (URL), `accion` (texto del botón), `horario`, `que_pasa_despues`, `publico` [privado, estado, hogar, todos], `necesidad` [denunciar, demandar, orientacion, acoso, seguro-pension, averiguar, urgente].

Todo id citado debe existir: si no, la construcción falla.

## Reglas visuales
- Letrero de seguridad de obra: tinta casi negra, amarillo de casco y blanco. Nada que se parezca a gob.pe (rojo y blanco, escudos).
- El amarillo se reserva para la portada y para los plazos. Azul petróleo para enlaces y botones.
- Una sola familia del sistema; títulos muy gruesos. Sin fuentes, imágenes ni librerías externas.
- Contraste AA, botones de 44 px o más, teclado completo, claro y oscuro, imprimible.
- Lenguaje: de tú, frases cortas, sin latinismos. Si hay un término legal, se explica ahí mismo.
