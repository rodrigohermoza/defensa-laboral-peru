"""Rutas de denunciar.html y la página del asistente. Los datos de ejemplo son ficticios."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import ayuda
import denunciar
import nucleo


def canal(cid, publico, **extra):
    return {"id": cid, "nombre": f"Canal {cid}", "entidad": "Entidad de ejemplo", "para_que": "Ejemplo.",
            "publico": publico, "verificado": None, "temas": ["despido"],
            "enlaces": [{"titulo": "Ejemplo", "url": "https://ejemplo.invalid/", "oficial": True}], **extra}


def ruta(*ids):
    return {"borrador": None, "canales": [{"id": i, "por_que": "Porque es un ejemplo"} for i in ids]}


CANALES = [canal("ej-todos", ["todos"]), canal("ej-estado", ["estado"]),
           canal("sunafil-denuncia-virtual", ["privado", "hogar"])]
RUTAS = {"por_defecto": {"privado": ruta("ej-todos"), "estado": ruta("ej-estado"), "hogar": ruta("ej-todos")},
         "excepciones": {}}


class Validar(unittest.TestCase):
    def errores(self, cambio):
        r = copy.deepcopy(RUTAS)
        cambio(r)
        return " | ".join(denunciar.validar(r, ["despido", "otra"], CANALES))

    def test_ejemplo_valido(self):
        self.assertEqual(self.errores(lambda r: None), "")

    def test_errores(self):
        def poner(tipo, *ids, guia="otra"):
            return lambda r: r["excepciones"].update({guia: {tipo: ruta(*ids)}})
        self.assertIn("no existe", self.errores(poner("privado", "nada")))
        self.assertIn("no atiende", self.errores(poner("privado", "ej-estado")))
        self.assertIn("no atiende", self.errores(poner("estado", "sunafil-denuncia-virtual")))
        self.assertIn("1 a 3", self.errores(poner("privado")))
        self.assertIn("no hay una guía", self.errores(poner("privado", "ej-todos", guia="x")))
        self.assertIn("denuncia", self.errores(poner("privado", "sunafil-denuncia-virtual", guia="despido")))
        largo = lambda r: r["por_defecto"]["privado"]["canales"][0].update(por_que="a" * 121)
        self.assertIn("120", self.errores(largo))

    def test_micro_hereda_y_sustituye(self):
        r = copy.deepcopy(RUTAS)
        r["excepciones"]["otra"] = {"privado": ruta("sunafil-denuncia-virtual")}
        r["sustituir"] = {"micro": {"sunafil-denuncia-virtual": {"id": "ej-todos", "por_que": "x"}}}
        self.assertEqual(denunciar.resolver(r, "otra", "micro")["canales"][0]["id"], "ej-todos")
        self.assertEqual(denunciar.resolver(r, "otra", "privado")["canales"][0]["id"], "sunafil-denuncia-virtual")


class RutasReales(unittest.TestCase):
    def test_todas_las_combinaciones(self):
        rutas = denunciar.cargar_rutas()
        guias = [g["id"] for g in nucleo.leer_json(nucleo.MANUAL / "guias.json")]
        canales = nucleo.leer_json(nucleo.MANUAL / "canales.json")
        self.assertEqual(denunciar.validar(rutas, guias, canales), [])
        publico = {c["id"]: set(c.get("publico") or ["todos"]) for c in canales}
        for g in guias:
            for tipo in denunciar.TIPOS:
                for sigue in (True, False):
                    ids = [c["id"] for c in denunciar.resolver(rutas, g, tipo, sigue)["canales"]]
                    self.assertTrue(ids)
                    for i in ids:
                        self.assertTrue(publico[i] & {"todos", "privado" if tipo == "micro" else tipo}, (g, tipo, i))
                    if g == "despido":
                        self.assertNotIn(ids[0], denunciar.DENUNCIAS_INSPECCION)


class Pagina(unittest.TestCase):
    def test_pagina_y_datos(self):
        datos = ayuda.copia_datos()
        datos["canales"] += [canal("ej-todos", ["todos"], resumen="Resumen", gratis=True, modo=["internet"],
                                  ten_a_mano=["DNI"], pasos=[{"titulo": "<b>Uno", "detalle": "Dos"}, "Tres"])]
        por_id = {r["id"]: r for a in nucleo.ARCHIVOS for r in datos.get(a) or []}
        with tempfile.TemporaryDirectory() as t:
            denunciar.generar(Path(t), datos, ayuda.etiquetas(), por_id, "2026-01-01", RUTAS)
            html = (Path(t) / "denunciar.html").read_text(encoding="utf-8")
            js = json.loads((Path(t) / "datos" / "rutas.json").read_text(encoding="utf-8"))
        self.assertIn('id="ej-todos"', html)
        self.assertIn("&lt;b&gt;Uno", html)
        self.assertNotIn("<b>Uno", html)
        self.assertNotIn(" style=", html)
        self.assertNotIn(" name=\"b-", html)
        self.assertEqual(js["guias"]["despido"]["rutas"]["privado"]["si"]["canales"][0]["id"], "ej-todos")
        self.assertEqual(js["canales"]["ej-todos"]["pasos"][1], {"titulo": "Tres", "detalle": ""})

    def test_js_no_guarda_ni_envia(self):
        js = (ayuda.SITIO / "denunciar.js").read_text(encoding="utf-8")
        for prohibido in ("innerHTML", "localStorage", "sessionStorage", "document.cookie", "sendBeacon",
                          "XMLHttpRequest"):
            self.assertNotIn(prohibido, js)
        self.assertEqual(js.count("fetch("), 1)


if __name__ == "__main__":
    unittest.main()
