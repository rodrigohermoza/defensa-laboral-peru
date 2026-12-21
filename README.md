# Defensa laboral Perú

Página gratuita para quien tiene un **problema en el trabajo** en el Perú: guías con sus derechos y qué hacer, dónde denunciar paso a paso, y un buscador de leyes, resoluciones de SUNAFIL y plazos. Escribes lo que te pasó con tus palabras ("me botaron", "no me pagan las horas extras") y te lleva a la fuente oficial. También sirve para agentes de IA.

**Página:** https://rodrigohermoza.github.io/defensa-laboral-peru/

Es una herramienta independiente: no es un sitio del Estado ni da asesoría legal.

## Qué guarda y qué no
- Guarda fichas con un resumen propio y el enlace a la fuente. No copia textos completos ni PDF.
- Cada ficha dice cuándo se verificó, o que está sin verificar.
- No pide nombre, DNI, empresa ni correo. La búsqueda corre en tu navegador; no hay cookies ni analítica.

## Para agentes de IA
- `llms.txt`: cómo usar los datos y reglas para citarlos.
- `datos/indice.json`: todas las fichas.
- `temas/<tema>.md`: un Markdown por tema, sin JavaScript.
- En la terminal: `python3 -I scripts/buscar.py "me despidieron embarazada" --json --limite 5`

## Uso local
Solo necesita Python estándar (y Node para una prueba).
```bash
make probar      # pruebas
make construir   # valida las fichas y arma _site/
make ver         # http://127.0.0.1:8770
make enlaces     # comprueba los enlaces
```

Las fichas están en `data/manual/`; para agregar o corregir una, sigue [`docs/03-esquema-datos.md`](docs/03-esquema-datos.md). Documentación en [`docs/`](docs/README.md).

## Licencia
- Código: MIT ([`LICENSE`](LICENSE)).
- Fichas (`data/manual/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Puedes reutilizarlas citando "Defensa laboral Perú". Las normas y resoluciones enlazadas son de sus fuentes.
