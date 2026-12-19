import unittest

import ayuda
import nucleo


class Normalizacion(unittest.TestCase):
    def setUp(self):
        self.cfg = nucleo.cargar_config()

    def test_tildes_y_mayusculas(self):
        self.assertEqual(nucleo.normalizar("  DESPIDO Árbitrario, Ñandú! "), "despido arbitrario nandu")

    def test_plurales(self):
        for a, b in (("leyes", "ley"), ("despidos", "despido"), ("mujeres", "mujer"), ("nombres", "nombre")):
            self.assertEqual(nucleo.raiz(a), nucleo.raiz(b), a)

    def test_palabras_vacias(self):
        self.assertEqual(nucleo.tokens("me despidieron de la empresa sin carta", self.cfg), ["despidieron", "carta"])

    def test_sinonimos(self):
        t, _ = nucleo.terminos("me botaron", self.cfg)
        self.assertEqual(t["despido"], 60)
        t, _ = nucleo.terminos("trabajo en un service", self.cfg)
        self.assertIn("tercerizacion", t)
        t, _ = nucleo.terminos("me pagan con recibo por honorarios", self.cfg)
        self.assertIn("desnaturalizacion", t)


class Orden(unittest.TestCase):
    def test_me_botaron(self):
        self.assertEqual(ayuda.buscar_ids("me botaron")[0], "ej-ley-despido")

    def test_precedente_sube(self):
        self.assertEqual(ayuda.buscar_ids("despido embarazada", clase="resolucion"), ["ej-res-b", "ej-res-a"])

    def test_derogada_baja(self):
        ids = ayuda.buscar_ids("despido arbitrario", clase="norma")
        self.assertLess(ids.index("ej-ley-despido"), ids.index("ej-dleg-vieja"))

    def test_solo_filtros_ordenan_por_clase(self):
        ids = ayuda.buscar_ids("", tema="despido")
        clase = {r["id"]: r["clase"] for r in nucleo.cargar_registros(ayuda.DATOS)}
        clases = [clase[i] for i in ids]
        self.assertEqual(clases, sorted(clases, key=nucleo.CLASES.index))

    def test_filtros(self):
        self.assertEqual(ayuda.buscar_ids("cts", regimen="mype"), ["ej-plazo-cts"])
        self.assertEqual(ayuda.buscar_ids("despido", clase="canal"), ["ej-canal-denuncia"])
        self.assertEqual(ayuda.buscar_ids("despido", tema="cts"), [])

    def test_sin_nada(self):
        self.assertEqual(ayuda.buscar_ids(""), [])
        self.assertEqual(ayuda.buscar_ids("de la"), [])
        self.assertEqual(ayuda.buscar_ids("zzzz qqqq"), [])


if __name__ == "__main__":
    unittest.main()
