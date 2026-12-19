# Retomar

**Última actualización:** 2026-12-19 (sesión 1). Leer primero `../CLAUDE.md`.

## Estado
- **Publicada:** https://rodrigohermoza.github.io/defensa-laboral-peru/ . Cada push a `main` prueba, construye y publica.
- 97 fichas: 32 normas, 20 plazos, 35 resoluciones (28 de Sala Plena) y 10 canales. 3 resoluciones sin verificar y 4 sin enlace oficial.
- 31 pruebas; 99 enlaces revisados el 2026-12-19 (`results/enlaces.md`).
- Ningún abogado ha revisado el contenido. La revisión contra los textos oficiales fue por muestra.

## Próximos pasos
1. **Desde el 31-12-2026:** confirmar si se prorrogó el retiro del 100% de la CTS (Ley 32322) y corregir `ds-001-97-tr` y `depositos-cts`.
2. Buscar un laboralista que revise los 20 plazos antes de difundir la página.
3. Completar las fichas sin verificar o sin enlace oficial, y revisar cambios en las compilaciones de 2016 a 2021 (`07-pendientes.md`).
4. Script que avise de nuevas Salas Plenas en gob.pe (`04a-fuentes-resoluciones.md`).

## Cómo trabajar
- Editar `data/manual/*.json` → `make probar` → `make construir` → `make ver`.
- Tras agregar enlaces: `make enlaces`.

## Prompt para una sesión nueva
```text
Continúa el proyecto Defensa-laboral, en /Proyectos-Casa/Defensa-laboral: un buscador público de leyes laborales y resoluciones de SUNAFIL del Perú, para trabajadores y agentes de IA. Ya está publicado en https://rodrigohermoza.github.io/defensa-laboral-peru/

Lee en este orden: CLAUDE.md, docs/00-retomar.md, docs/07-pendientes.md y la última entrada de BITACORA.md.

Tarea de hoy:
1. Si ya pasó el 31-12-2026, confirma en una fuente oficial si se prorrogó el retiro del 100% de la CTS (Ley 32322) y corrige las fichas ds-001-97-tr y depositos-cts.
2. Confirma si ya se publicó el reglamento de la Ley 32353 (MYPE) y actualiza sus fichas.
3. Revisa los cambios posteriores de las normas con compilación antigua que lista docs/07-pendientes.md.
4. Intenta verificar las 3 resoluciones sin confirmar y hallar el enlace oficial de las 4 que no lo tienen.

Reglas: nada de memoria, cada dato sale de una página abierta y lleva su fecha en `verificado`. Para un plazo, lee la ley y su reglamento. No instales ni descargues nada sin mi aprobación. Puedes usar subagentes Sonnet y Haiku; revisa su trabajo contra la fuente y regístralo en docs/08-agentes.md. Commits con el seudónimo ya configurado y sin menciones a Claude. Muéstrame los cambios antes de hacer push, porque el push publica la página.

Al terminar, corre make probar y make enlaces, y actualiza BITACORA.md y docs/00-retomar.md.
```
