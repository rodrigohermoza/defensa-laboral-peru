import contextlib
import io
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import ayuda
import construir
import nucleo


class Etiquetas(HTMLParser):
    """Junta las etiquetas de una página con sus atributos."""

    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, {k: v or "" for k, v in attrs}))

    @classmethod
    def leer(cls, ruta):
        x = cls()
        x.feed(ruta.read_text(encoding="utf-8"))
        return x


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
                  "datos/canales.json", "datos/resoluciones.json", "datos/guias.json", "datos/preguntas.json",
                  "datos/comparacion.json", "temas/despido.md", "temas/index.md", "derechos/index.html",
                  "derechos/despido.html", "derechos/sueldo-impago.html", "denunciar.html", "404.html",
                  "sitemap.xml", "robots.txt", "pagina.js"):
            self.assertTrue((self.out / f).exists(), f)

    def test_indice(self):
        i = json.loads((self.out / "datos" / "indice.json").read_text(encoding="utf-8"))
        self.assertEqual(i["total"], 11)
        self.assertEqual({r["clase"] for r in i["registros"]}, {"guia", "plazo", "norma", "resolucion", "canal"})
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

    def paginas(self):
        return sorted(self.out.rglob("*.html"))

    def test_scripts_y_estilos_sin_externos(self):
        for f in ("buscador.js", "pagina.js", "estilo.css"):
            txt = (self.out / f).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"""(src|href)=["']/""", txt), f)
            self.assertIsNone(re.search(r"""fetch\(["'](/|https?:)""", txt), f)
            if f == "estilo.css":
                self.assertNotIn("url(", txt)
            for prohibido in ("@import", "document.cookie", "innerHTML", "localStorage", "sessionStorage",
                              "sendBeacon"):
                self.assertNotIn(prohibido, txt, f)

    def test_un_h1_y_titulo_unico(self):
        titulos, descripciones = [], []
        for p in self.paginas():
            txt = p.read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r"<h1[ >]", txt)), 1, p.name)
            titulos.append(re.search(r"<title>(.*?)</title>", txt).group(1))
            descripciones.append(re.search(r'<meta name="description" content="(.*?)"', txt).group(1))
            self.assertIn('property="og:title"', txt)
            self.assertNotIn("{{", txt)
        self.assertEqual(len(titulos), len(set(titulos)))
        self.assertEqual(len(descripciones), len(set(descripciones)))

    def test_sin_recursos_externos_ni_codigo_en_linea(self):
        for p in self.paginas():
            x = Etiquetas.leer(p)
            for tag, a in x.tags:
                if tag == "script":
                    self.assertFalse(a.get("src", "http").startswith(("http", "//")), p.name)
                if tag == "link" and a.get("rel") != "canonical":
                    self.assertFalse(a["href"].startswith(("http", "//")), p.name)
                self.assertNotIn(tag, ("iframe", "style"), p.name)
                if tag == "img":
                    self.assertIn("alt", a, p.name)
                    self.assertFalse(a["src"].startswith(("http", "//")), p.name)
                self.assertFalse([k for k in a if k == "style" or k.startswith("on")], f"{p.name} {tag}")
                if tag == "a" and a["href"].startswith("http"):
                    self.assertEqual(a.get("rel"), "noopener noreferrer", p.name)
                if tag == "input" and a.get("id") == "q":
                    self.assertNotIn("name", a)

    def test_enlaces_internos_existen(self):
        ids = {p: {a["id"] for _, a in Etiquetas.leer(p).tags if "id" in a} for p in self.paginas()}
        base = urlsplit(nucleo.BASE_URL).path
        for p in self.paginas():
            for tag, a in Etiquetas.leer(p).tags:
                ref = a.get("href") or a.get("src") or (a.get("action") if tag == "form" else None)
                if not ref or ref.startswith(("http", "data:", "tel:")) or a.get("rel") == "canonical":
                    continue
                ruta, _, ancla = ref.partition("#")
                ruta, _, version = ruta.partition("?")
                if ruta.endswith((".css", ".js", ".svg")):
                    self.assertRegex(version, r"^v=[0-9a-f]{10}$", f"{p.name}: {ref} sin versión")
                if ruta.startswith("/"):
                    self.assertTrue(ruta.startswith(base), ref)
                    destino = self.out / ruta[len(base):]
                else:
                    destino = (p.parent / ruta).resolve() if ruta else p
                if destino.is_dir():
                    destino = destino / "index.html"
                self.assertTrue(destino.exists(), f"{p.name}: {ref}")
                # #caso=<guía> es una orden para el asistente, no un ancla
                if ancla.startswith("caso="):
                    self.assertTrue((self.out / "derechos" / f"{ancla[5:]}.html").exists(), ref)
                elif ancla:
                    clave = next(k for k in ids if k.resolve() == destino.resolve())
                    self.assertIn(ancla, ids[clave], f"{p.name}: {ref}")

    def test_sitemap_y_contenido(self):
        mapa = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(nucleo.BASE_URL + "derechos/despido.html", mapa)
        self.assertNotIn("404", mapa)
        guia = (self.out / "derechos" / "despido.html").read_text(encoding="utf-8")
        for s in ("Tu plazo", "art. 1", 'type="checkbox"', "tel:010000000", "https://ejemplo.invalid/directo"):
            self.assertIn(s, guia)
        den = (self.out / "denunciar.html").read_text(encoding="utf-8")
        self.assertIn('id="ej-canal-denuncia"', den)
        self.assertIn('data-publico="privado hogar"', den)
        self.assertEqual(den.count('<article class="canal-entero"'), 1)
        self.assertIn("Sin verificar", den)

    def test_guias_en_llms_y_temas(self):
        self.assertIn("datos/guias.json", (self.out / "llms.txt").read_text(encoding="utf-8"))
        md = (self.out / "temas" / "despido.md").read_text(encoding="utf-8")
        self.assertIn("## Guías", md)
        self.assertIn("derechos/despido.html", md)
        self.assertIn("https://ejemplo.invalid/", md)

    def test_escape_de_html(self):
        malo = '<script>alert(1)</script>"&'
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            d = ayuda.copia_datos()
            g = d["guias"][0]
            for k in ("titulo", "etiqueta", "en_corto", "alerta"):
                g[k] = malo
            g["pruebas"] = [malo]
            g["derechos"][0] = {"texto": malo, "fuentes": [{"id": "ej-ley-despido", "articulo": malo}]}
            c = d["canales"][0]
            c.update(nombre=malo, para_que=malo, pasos=[malo], accion=malo, telefono=malo)
            d["preguntas"][0].update(pregunta=malo, respuesta=malo)
            d["comparacion"]["regimenes"][0]["nombre"] = malo
            d["plazos"][0]["advertencia"] = malo
            for a, x in d.items():
                (t / f"{a}.json").write_text(json.dumps(x), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(construir.main(["--datos", str(t), "--salida", str(t / "o")]), 0)
            for p in (t / "o").rglob("*.html"):
                self.assertNotIn("<script>alert", p.read_text(encoding="utf-8"), p.name)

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
