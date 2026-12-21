# Retomar

**Última actualización:** 2026-12-21 (sesión 2). Leer primero `../CLAUDE.md`.

## Estado
- **Página:** https://rodrigohermoza.github.io/defensa-laboral-peru/ . Cada push a `main` prueba, construye y publica. La versión 2 está publicada desde el 2026-12-21.
- 143 fichas: 20 guías, 39 normas, 23 plazos, 35 resoluciones y 26 canales. Además, 10 preguntas y una comparación por tipo de trabajo.
- 46 pruebas; 166 enlaces revisados el 2026-12-21.
- Ningún abogado ha revisado el contenido.

## Próximos pasos
Lista completa en `07-pendientes.md`. Lo que tiene fecha:
1. Desde el 1-1-2027: retiro de CTS, jornales de construcción civil y URP 2027.
2. Primer semestre de 2027: segundo aumento del sueldo mínimo.

## Cómo trabajar
- Tras cada push, comprobar con `gh run list --limit 1` que la publicación terminó bien. Si falla solo el último paso, `gh run rerun ID` (P-12).
- Las guías citan fichas por id: primero la ficha verificada, después la guía. Diseño en `09-diseno.md`.
- Editar `data/manual/*.json` → `make probar` → `make construir` → `make ver`.
- Tras agregar enlaces: `make enlaces`.

## Prompt para una sesión nueva
```text
Continúa el proyecto Defensa-laboral, en /Proyectos-Casa/Defensa-laboral: una página pública que explica sus derechos a quien tiene un problema laboral en el Perú, le dice dónde denunciar y busca leyes y resoluciones de SUNAFIL. También sirve a agentes de IA. Ya está publicada en https://rodrigohermoza.github.io/defensa-laboral-peru/

Lee en este orden: CLAUDE.md, docs/00-retomar.md, docs/07-pendientes.md y la última entrada de BITACORA.md.

Tarea de hoy:
1. Confirma en una fuente oficial si se prorrogó el retiro del 100% de la CTS y corrige lo que lista docs/07-pendientes.md.
2. Actualiza los datos que cambian con el año: jornales de construcción civil, valor de la URP y sueldo mínimo.
3. Confirma si ya se publicó el reglamento de la Ley 32353 (MYPE).
4. Avanza con los demás pendientes de contenido.

Reglas: nada de memoria, cada dato sale de una página abierta y lleva su fecha en `verificado`. Para un plazo, lee la ley y su reglamento. No instales ni descargues nada sin mi aprobación. Puedes usar subagentes Sonnet y Haiku; revisa su trabajo contra la fuente y regístralo en docs/08-agentes.md. Commits con el seudónimo ya configurado y sin menciones a Claude. Muéstrame los cambios antes de hacer push, porque el push publica la página, y después comprueba que la publicación terminó bien.

Al terminar, corre make probar y make enlaces, y actualiza BITACORA.md y docs/00-retomar.md.
```
