# Esquema de datos

Todo lo escrito a mano vive en `data/manual/*.json` (UTF-8, una lista de objetos por archivo). `scripts/construir.py` lo valida y arma el sitio en `_site/`.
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

## plazos.json
`id`, `titulo`, `plazo` (texto: "30 días hábiles"), `desde_cuando`, `temas`, `regimenes`, `base_legal`, `enlaces`, `advertencia` (o null), `verificado`.

## Regla de oro
Nada de memoria: cada número, fecha, criterio y plazo sale de una página que se abrió. Si no se pudo abrir, `verificado: null` y se explica en `notas`. Menos fichas y seguras antes que muchas y dudosas.
