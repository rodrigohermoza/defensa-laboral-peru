import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import ayuda
import construir


def errores_de(datos):
    return construir.validar(datos, ayuda.etiquetas())[0]


class Validacion(unittest.TestCase):
    def test_datos_de_ejemplo_validos(self):
        e, _ = construir.validar(ayuda.cargar_datos(), ayuda.etiquetas())
        self.assertEqual(e, [])

    def test_falta_campo(self):
        d = ayuda.copia_datos()
        del d["normas"][0]["resumen"]
        self.assertTrue(any("falta el campo 'resumen'" in m for m in errores_de(d)))

    def test_tema_fuera_de_lista(self):
        d = ayuda.copia_datos()
        d["plazos"][0]["temas"] = ["inventado"]
        self.assertTrue(any("lista cerrada" in m for m in errores_de(d)))

    def test_id_repetido_entre_archivos(self):
        d = ayuda.copia_datos()
        d["canales"][0]["id"] = d["normas"][0]["id"]
        self.assertTrue(any("id repetido" in m for m in errores_de(d)))

    def test_fechas(self):
        for mala in ("2026-02-30", "15/01/2026", "2999-01-01"):
            d = ayuda.copia_datos()
            d["normas"][0]["verificado"] = mala
            self.assertTrue(errores_de(d), mala)

    def test_urls_no_http(self):
        for mala in ("javascript:alert(1)", "ftp://x.org/a", "https://", "no es url"):
            d = ayuda.copia_datos()
            d["normas"][0]["enlaces"][0]["url"] = mala
            self.assertTrue(any("URL no válida" in m for m in errores_de(d)), mala)

    def test_enum_y_bool(self):
        d = ayuda.copia_datos()
        d["resoluciones"][0]["organo"] = "otro"
        d["resoluciones"][1]["precedente"] = "si"
        self.assertEqual(len(errores_de(d)), 2)

    def test_archivo_faltante(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "normas.json").write_text("[]", encoding="utf-8")
            salida = t / "out"
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                sin = construir.main(["--datos", str(t), "--salida", str(salida)])
                con = construir.main(["--datos", str(t), "--salida", str(salida), "--borrador"])
            self.assertNotEqual(sin, 0)
            self.assertEqual(con, 0)

    def test_etiquetas_coinciden_con_el_documento(self):
        doc = ayuda.RAIZ / "docs" / "03-esquema-datos.md"
        if not doc.exists():
            self.skipTest("sin documento")
        lineas = doc.read_text(encoding="utf-8").splitlines()
        for titulo, clave in (("## Temas", "temas"), ("## Regímenes", "regimenes")):
            i = next(k for k, ln in enumerate(lineas) if ln.startswith(titulo))
            usados = set(re.findall(r"`([a-z-]+)`", lineas[i + 1]))
            self.assertEqual(usados, set(ayuda.etiquetas()[clave]), clave)


if __name__ == "__main__":
    unittest.main()
