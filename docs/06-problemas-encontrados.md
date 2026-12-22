# Problemas encontrados

| N.° | Síntoma | Causa | Solución |
|---|---|---|---|
| P-01 | La ficha de hostilidad decía que los 30 días corren desde el hecho | Solo se había leído el art. 36 del TUO; el art. 57 del reglamento los cuenta desde que vence el plazo dado al empleador | Ficha corregida con las dos reglas. Lección: leer ley **y** reglamento antes de publicar un plazo |
| P-02 | Los botones de copiar salían sin haber buscado | El `display` del CSS anulaba `hidden` | Regla `[hidden]` en `estilo.css` |
| P-03 | Completar una frase clave casi no subía el puntaje | Peso 20 en una escala de cientos | `frase_clave: 2000` |
| P-04 | SUNAFIL muestra siempre tres mismas resoluciones en cualquier búsqueda | Son fichas fijas de la página | Avisado en `llms.txt`; descartarlas si se automatiza |
| P-05 | Las páginas de LP Derecho responden 403 a lectura automática | Bloqueo del sitio | No se evade; se usa solo como enlace de apoyo, marcado no oficial |
| P-06 | El revisor daba por caídos los 99 enlaces | El Python de python.org no trae certificados raíz (igual que P-05 de Mapa-crimen) | Usa `curl`, con la verificación de certificados activa |
| P-07 | La ficha de la Ley 32353 (y la web publicada) daba CTS y gratificaciones también a la microempresa | Se resumió el art. 44 sin distinguir el inciso 44.3, que es solo para la pequeña empresa | Ficha corregida. Lección: en un artículo con incisos, anotar a quién se aplica cada uno |
| P-08 | La ficha de CAS no mencionaba la CTS | La Ley 32563 (marzo de 2026) la agregó como inciso n), lejos del resto del artículo | Ficha corregida |
| P-09 | "Quiero denunciar a mi jefe" mostraba accidentes; "afp no pagada" casi nada | Todas las palabras pesaban igual y no había guías | Las palabras raras pesan más, se tolera una letra mal escrita y hay consultas reales en las pruebas |
| P-10 | Tras actualizar, el navegador mostraba el HTML nuevo con el estilo viejo | Copia guardada de `estilo.css` | `?v=` con la huella del contenido en CSS, JS y datos |
| P-11 | `make enlaces` tardaba varios minutos y daba por caído un PDF lento del Congreso | Pausa de 2 s tras cada enlace y espera máxima de 15 s | Ritmo de 0,8 s por sitio, sitios en paralelo y espera de 30 s: unos 45 s |
| P-12 | La publicación en GitHub falló en el último paso: "No artifacts named github-pages" | Fallo pasajero: el paquete se subió, pero el paso siguiente no lo encontró | `gh run rerun ID` con el mismo commit, sin cambiar nada |
| P-13 | La ficha de SUNAFIL decía "pide la reserva de tu identidad" | Los términos del portal dicen otra cosa: la denuncia es confidencial, y en hostilidad, accidente, discriminación o sin vínculo piden permiso para revelar el nombre | Ficha y pregunta frecuente corregidas, leídas en el portal el 2026-12-22 |
| P-14 | Al acortar la ficha de SUNAFIL, "quiero denunciar a mi jefe" puso primero la denuncia penal por acoso | El buscador puntuaba también los requisitos, y se borró ahí la palabra "denunciar" | `cuando_usarlo` con las palabras de la gente. Las consultas reales de las pruebas lo detectaron |
