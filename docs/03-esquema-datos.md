# Esquema de datos

Todo lo escrito a mano vive en `data/manual/*.json` (UTF-8, una lista de objetos por archivo, salvo `comparacion.json`, que es un objeto). `scripts/construir.py` lo valida y arma el sitio en `_site/`.
No se guardan textos completos ni PDF: solo ficha, resumen propio y enlace a la fuente oficial.

## Temas (lista cerrada)
`despido`, `renuncia-forzada`, `liquidacion-y-beneficios`, `cts`, `gratificaciones`, `vacaciones`, `horas-extras-y-jornada`, `remuneraciones`, `sin-contrato-o-planilla`, `recibos-por-honorarios`, `contratos-temporales`, `tercerizacion`, `hostigamiento-sexual`, `hostilidad-laboral`, `discriminacion-e-igualdad-salarial`, `maternidad-y-licencias`, `seguridad-y-salud`, `accidente-de-trabajo`, `sindicatos-y-huelga`, `seguro-y-pensiones`, `modalidades-formativas`, `trabajo-del-hogar`, `teletrabajo`, `inspeccion-y-denuncia`

## Regímenes (lista cerrada)
`general` (D. Leg. 728), `mype`, `agrario`, `hogar`, `construccion-civil`, `cas`, `publico`, `formativo`, `todos`

## normas.json
| Campo | Tipo | Nota |
|---|---|---|
| `id` | texto | único, en minúsculas con guiones: `ds-003-97-tr` |
| `tipo` | texto | `ley`, `decreto-legislativo`, `decreto-supremo`, `constitucion`, `otro` |
| `numero` | texto | `D.S. N.° 003-97-TR` |
| `titulo` | texto | nombre oficial |
| `nombre_comun` | texto o null | como la conoce la gente |
| `fecha` | `AAAA-MM-DD` o null | publicación; null si no se confirmó |
| `temas`, `regimenes` | listas | solo valores de las listas cerradas |
| `resumen` | texto | 1 a 3 frases propias, en lenguaje llano |
| `articulos` | lista | `{"numero": "Art. 34", "que_dice": "frase propia"}`; solo artículos leídos en la fuente |
| `palabras_clave` | lista | como lo diría un trabajador: "me botaron", "no me pagan" |
| `estado` | texto | `vigente`, `modificada`, `derogada`, `sin-confirmar` |
| `enlaces` | lista | `{"titulo", "url", "oficial": true/false}` |
| `verificado` | `AAAA-MM-DD` o null | día en que alguien abrió el enlace y comprobó que corresponde; null si no |
| `notas` | texto o null | dudas, cambios recientes |

## resoluciones.json
Igual que normas, sin `tipo`, `nombre_comun`, `articulos`, `titulo`, y con:
| Campo | Nota |
|---|---|
| `numero` | `Resolución de Sala Plena N.° 001-2021-SUNAFIL/TFL` |
| `organo` | `tfl-sala-plena`, `tfl-primera-sala`, `corte-suprema`, `tribunal-constitucional`, `sunafil-otro` |
| `asunto` | una frase: de qué trata |
| `criterio` | 1 a 3 frases propias: qué decidió |
| `precedente` | true si es de observancia obligatoria o precedente vinculante |
| `a_favor_de` | `trabajador`, `empleador`, `mixto`, `no-aplica` |

Nunca nombres de trabajadores. `resumen` se omite (lo cubre `criterio`).

## canales.json
`id`, `nombre`, `entidad`, `para_que`, `cuando_usarlo`, `costo`, `requisitos` (lista), `telefono` (o null), `enlaces`, `temas`, `verificado`, `notas`.

Campos opcionales (pueden faltar o ser null):
| Campo | Nota |
|---|---|
| `pasos` | lista de textos, en orden |
| `enlace_directo` | URL http/https al trámite; es el destino del botón. Si falta, se usa el primer enlace oficial |
| `accion` | texto del botón; si falta, "Ir al portal" |
| `horario`, `que_pasa_despues` | texto |
| `publico` | lista con `privado`, `estado`, `hogar`, `todos`; si falta, `todos` |
| `necesidad` | lista con `denunciar`, `demandar`, `orientacion`, `acoso`, `seguro-pension`, `averiguar`, `urgente`. La primera decide el grupo en `denunciar.html`; si falta, `orientacion` |

El chip "Sitio oficial" sale si el enlace del botón es `gob.pe` o está marcado `oficial: true`. El enlace `tel:` se arma con el primer número de `telefono`.

## plazos.json
`id`, `titulo`, `plazo` (texto: "30 días hábiles"), `desde_cuando`, `temas`, `regimenes`, `base_legal`, `enlaces`, `advertencia` (o null), `verificado`.

## guias.json
Una guía por problema; genera `derechos/<id>.html`. Todos los campos son obligatorios.
| Campo | Nota |
|---|---|
| `id` | único entre todas las fichas |
| `orden` | entero |
| `destacada` | true: sale en el inicio |
| `etiqueta` | la situación en 3 a 6 palabras |
| `titulo`, `en_corto` | textos; `en_corto` es además la descripción de la página |
| `alerta` | texto o null |
| `derechos` | [{`texto`, `fuentes` [{`id`, `articulo` texto o null}]}], cada uno con al menos una fuente |
| `pasos` | [{`titulo`, `detalle`}] |
| `pruebas` | lista de textos |
| `plazos`, `canales`, `normas`, `resoluciones` | listas de id de esa clase (pueden ir vacías) |
| `relacionadas` | ids de otras guías |
| `temas`, `regimenes`, `palabras_clave`, `verificado` | como en las demás fichas |

## comparacion.json
{`verificado`, `nota` (texto o null), `regimenes` [{`id`, `nombre`, `quien`}], `filas` [{`derecho`, `celdas` {id de régimen de esta tabla: texto}, `fuentes` [{`id`, `articulo`}]}]}. Una celda que falte se muestra como "Sin dato" (aviso).

## preguntas.json
Lista de {`id`, `pregunta`, `respuesta`, `fuentes` [{`id`, `articulo`}], `verificado`}. Sin fuentes solo da aviso.

`fuentes` cita normas, resoluciones, plazos o canales (no guías). Un id citado que no exista, o de otra clase, detiene la construcción.

## Regla de oro
Nada de memoria: cada número, fecha, criterio y plazo sale de una página que se abrió. Si no se pudo abrir, `verificado: null` y se explica en `notas`. Menos fichas y seguras antes que muchas y dudosas.

## Campos agregados el 2026-12-22
**resoluciones.json** (opcionales): `pregunta` (≤80, como la haría un trabajador), `respuesta` (≤170, empieza con "Sí.", "No." o "Depende."), `te_sirve` (≤200), `normas` y `guias` (ids), `frases` (cómo lo diría la gente; entran al buscador).

**canales.json** (opcionales): `resumen` (≤110), `gratis` (true, false o null si la fuente no lo dice), `modo` [internet, telefono, presencial], `ten_a_mano`, `no_sirve_para` (≤140), `si_no_responden`, `seguimiento` (URL para ver el estado). `pasos` acepta textos o {`titulo`, `detalle`}.

**rutas.json**: qué canales mostrar y en qué orden según guía y tipo de empleador (`privado`, `micro`, `estado`, `hogar`). `por_defecto` más `excepciones` por guía; `si_ya_no` cambia la ruta de quien ya salió; `sustituir.micro` cambia SUNAFIL por el gobierno regional. `scripts/denunciar.py` lo valida: un despido nunca empieza por una denuncia.

**Calculado al construir** (`nucleo.relacionar`, en `datos/indice.json`): `casos` de cada guía y norma, `relacionadas` y `guias` de cada resolución.
