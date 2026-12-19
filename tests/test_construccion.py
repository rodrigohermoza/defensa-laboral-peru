import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

import ayuda
import construir


class Construccion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "_site"
        with contextlib.redirect_stdout(io.StringIO()):
            cls.codigo = construir.main(["--datos", str(ayuda.DATOS), "--salida", str(cls.out)])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_archivos(self):
        self.assertEqual(self.codigo, 0)
        for f in ("index.html", "estilo.css", "buscador.js", "sinonimos.json", "pesos.json", "etiquetas.json",
                  "llms.txt", ".nojekyll", "datos/indice.json", "datos/normas.json", "datos/plazos.json",
                  "datos/canales.json", "datos/resoluciones.json", "temas/despido.md", "temas/index.md"):
            self.assertTrue((self.out / f).exists(), f)

    def test_indice(self):
        i = json.loads((self.out / "datos" / "indice.json").read_text(encoding="utf-8"))
        self.assertEqual(i["total"], 9)
        self.assertEqual({r["clase"] for r in i["registros"]}, {"plazo", "norma", "resolucion", "canal"})
        self.assertRegex(i["generado"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn("asesoría legal", i["aviso"])

    def test_tema_md(self):
        md = (self.out / "temas" / "despido.md").read_text(encoding="utf-8")
        self.assertIn("SIN VERIFICAR", md)
        self.assertIn("(oficial)", md)
        self.assertLess(md.index("## Plazos"), md.index("## Leyes y normas"))

    def test_llms(self):
        t = (self.out / "llms.txt").read_text(encoding="utf-8")
        for s in ("datos/indice.json", "verificado", "enlace", "buscar.py"):
            self.assertIn(s, t)

    def test_rutas_relativas_y_sin_externos(self):
        for f in ("index.html", "buscador.js", "estilo.css"):
            txt = (self.out / f).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"""(src|href)=["']/(?!/)""", txt), f)
            self.assertIsNone(re.search(r"""fetch\(["']/""", txt), f)
            self.assertIsNone(re.search(r"""(src|href)=["']https?://""", txt), f)
            self.assertNotIn("@import", txt)
            self.assertNotIn("document.cookie", txt)
            self.assertNotIn("innerHTML", txt)

    def test_salida_segura(self):
        self.assertFalse(construir.salida_segura(ayuda.RAIZ, ayuda.RAIZ))
        self.assertFalse(construir.salida_segura(ayuda.SITIO, ayuda.SITIO))
        self.assertFalse(construir.salida_segura(ayuda.RAIZ.parent, ayuda.RAIZ))
        self.assertTrue(construir.salida_segura(ayuda.RAIZ / "_site", ayuda.RAIZ, ayuda.SITIO))

    def test_datos_invalidos_no_generan(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for a, d in ayuda.copia_datos().items():
                if a == "normas":
                    d[0]["temas"] = ["x"]
                (t / f"{a}.json").write_text(json.dumps(d), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(construir.main(["--datos", str(t), "--salida", str(t / "o")]), 1)
            self.assertFalse((t / "o").exists())


if __name__ == "__main__":
    unittest.main()
