# Problemas encontrados

| N.° | Síntoma | Causa | Solución |
|---|---|---|---|
| P-01 | La ficha de hostilidad decía que los 30 días corren desde el hecho | Solo se había leído el art. 36 del TUO; el art. 57 del reglamento los cuenta desde que vence el plazo dado al empleador | Ficha corregida con las dos reglas. Lección: leer ley **y** reglamento antes de publicar un plazo |
| P-02 | Los botones de copiar salían sin haber buscado | El `display` del CSS anulaba `hidden` | Regla `[hidden]` en `estilo.css` |
| P-03 | Completar una frase clave casi no subía el puntaje | Peso 20 en una escala de cientos | `frase_clave: 2000` |
| P-04 | SUNAFIL muestra siempre tres mismas resoluciones en cualquier búsqueda | Son fichas fijas de la página | Avisado en `llms.txt`; descartarlas si se automatiza |
| P-05 | Las páginas de LP Derecho responden 403 a lectura automática | Bloqueo del sitio | No se evade; se usa solo como enlace de apoyo, marcado no oficial |
| P-06 | El revisor daba por caídos los 99 enlaces | El Python de python.org no trae certificados raíz (igual que P-05 de Mapa-crimen) | Usa `curl`, con la verificación de certificados activa |
