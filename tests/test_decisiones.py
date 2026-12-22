"""Relaciones entre fichas y páginas de decisiones."""
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

import ayuda
import construir
import decisiones
import nucleo


def con_campos():
    d = ayuda.copia_datos()
    d["resoluciones"][0].update(
        pregunta="¿Me pueden botar si <b> estoy embarazada?", respuesta="No. Es un ejemplo inventado.",
        te_sirve="Ejemplo inventado.", normas=["ej-ley-despido"], guias=["sueldo-impago"],
        frases=["me corrieron encinta"])
    return d


class Relaciones(unittest.TestCase):
    def test_orden_de_casos(self):
        d = con_campos()
        rel = nucleo.relacionar(d)
        # La citada por la guía va antes que la que solo comparte tema, aunque esta sea precedente
        self.assertEqual(rel["despido"]["casos"], ["ej-res-a", "ej-res-b"])
        self.assertEqual(rel["sueldo-impago"]["casos"][0], "ej-res-a")
        self.assertEqual(rel["ej-res-a"]["guias"], ["sueldo-impago", "despido"])
        self.assertEqual(rel["ej-res-a"]["relacionadas"], ["ej-res-b"])
        self.assertIn("ej-res-a", rel["ej-ley-despido"]["casos"])
        self.assertIn("despido", rel["ej-ley-despido"]["guias"])

    def test_determinista_y_con_ids_reales(self):
        datos = {a: nucleo.leer_json(nucleo.MANUAL / f"{a}.json") for a in nucleo.ARCHIVOS}
        a = nucleo.relacionar(datos)
        b = nucleo.relacionar({k: list(reversed(v)) for k, v in datos.items()})
        self.assertEqual(a, b)
        ids = {r["id"] for v in datos.values() for r in v}
        resos = {r["id"] for r in datos["resoluciones"]}
        for rid, campos in a.items():
            for lista in campos.values():
                self.assertEqual(len(lista), len(set(lista)), rid)
                self.assertLessEqual(set(lista), ids, rid)
        for g in datos["guias"]:
            self.assertLessEqual(len(a[g["id"]]["casos"]), nucleo.MAX_CASOS)
        for r in resos:
            self.assertLessEqual(len(a[r]["relacionadas"]), nucleo.MAX_PARECIDAS)
            self.assertNotIn(r, a[r]["relacionadas"])

    def test_el_indice_lleva_las_relaciones(self):
        with tempfile.TemporaryDirectory() as t:
            construir.construir(con_campos(), ayuda.etiquetas(), Path(t) / "s", ayuda.SITIO)
            regs = {r["id"]: r for r in nucleo.cargar_indice(Path(t) / "s" / "datos" / "indice.json")}
            sueltas = nucleo.leer_json(Path(t) / "s" / "datos" / "guias.json")
        self.assertEqual(regs["despido"]["casos"], ["ej-res-a", "ej-res-b"])
        self.assertEqual(regs["ej-res-a"]["relacionadas"], ["ej-res-b"])
        self.assertIn("sueldo-impago", regs["ej-res-a"]["guias"])
        self.assertNotIn("casos", sueltas[0])

    def test_campos_nuevos_validos_y_mal_puestos(self):
        et = ayuda.etiquetas()
        self.assertEqual(construir.validar(con_campos(), et)[0], [])
        for campo, mala in (("pregunta", "x" * 81), ("respuesta", "Tal vez. x"), ("respuesta", "Sí. " + "x" * 170),
                            ("te_sirve", "x" * 201), ("normas", ["despido"]), ("guias", ["ej-ley-despido"]),
                            ("frases", [""])):
            d = con_campos()
            d["resoluciones"][0][campo] = mala
            self.assertTrue(any(f"'{campo}'" in m for m in construir.validar(d, et)[0]), (campo, mala))


class Lector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.etiquetas, self.enlaces, self.h1 = [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.etiquetas.append((tag, a))
        self.h1 += tag == "h1"
        if tag == "a":
            self.enlaces.append(a.get("href", ""))


class Paginas(unittest.TestCase):
    def test_genera_y_escapa(self):
        d = con_campos()
        with tempfile.TemporaryDirectory() as t:
            rutas = decisiones.generar(Path(t), d, ayuda.etiquetas(), "2026-01-15")
            self.assertEqual(rutas, ["decisiones/", "decisiones/ej-res-a.html", "decisiones/ej-res-b.html"])
            paginas = {n: (Path(t) / "decisiones" / n).read_text(encoding="utf-8")
                       for n in ("index.html", "ej-res-a.html", "ej-res-b.html")}
        for nombre, html in paginas.items():
            lector = Lector()
            lector.feed(html)
            self.assertEqual(lector.h1, 1, nombre)
            self.assertNotRegex(html, r"<b>|<script|\sstyle=|\son\w+=")
            for href in lector.enlaces:
                if re.match(r"(?!https?:|#)", href) and href.startswith("../decisiones/"):
                    self.assertIn(href[3:].replace("index.html", ""), rutas, nombre)
        a = paginas["ej-res-a.html"]
        self.assertIn("&lt;b&gt;", a)
        for trozo in ('data-veredicto="no"', "Para qué te sirve", "La ley que aplica", "Si te pasa esto",
                      "../derechos/sueldo-impago.html", "Casos parecidos", "Verificado el 2026-01-10"):
            self.assertIn(trozo, a)
        # Sin los campos nuevos, el título es el asunto
        self.assertIn(f"<h1>{d['resoluciones'][1]['asunto']}</h1>", paginas["ej-res-b.html"])


if __name__ == "__main__":
    unittest.main()
