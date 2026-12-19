# Defensa-laboral: solo Python estándar
PY = python3 -I

.PHONY: construir borrador probar enlaces ver

# Valida data/manual y arma _site/ (falla si falta un archivo o hay errores)
construir:
	$(PY) scripts/construir.py

# Igual, pero un archivo de datos faltante es solo un aviso
borrador:
	$(PY) scripts/construir.py --borrador

probar:
	$(PY) -m unittest discover -s tests -v

# Pide cada URL (con pausa) y escribe results/enlaces.md; no cambia los datos
enlaces:
	$(PY) scripts/revisar_enlaces.py

# Ver el sitio en http://127.0.0.1:8770/ (Ctrl+C para cerrar)
ver: construir
	@echo "Abre http://127.0.0.1:8770/"
	$(PY) -m http.server 8770 --bind 127.0.0.1 --directory _site
