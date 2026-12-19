"""Frases comunes sobre las fichas reales: la ficha clave debe salir primera en su clase."""
import unittest

import ayuda  # noqa: F401
import nucleo

ESPERADO = [
    ("me botaron", "plazo", "impugnar-despido"),
    ("me botaron", "norma", "ds-003-97-tr"),
    ("me botaron por estar embarazada", "resolucion", "rsp-012-2022"),
    ("no me pagan horas extras", "norma", "ds-007-2002-tr"),
    ("trabajo con recibo por honorarios", "resolucion", "rsp-014-2024"),
    ("mi jefe me humilla", "plazo", "hostilidad-emplazar-6-dias"),
    ("no me dieron mi liquidación", "plazo", "liquidacion-48-horas"),
    ("no me depositan CTS", "norma", "ds-001-97-tr"),
    ("mi jefe me acosa sexualmente", "canal", "trabaja-sin-acoso"),
    ("trabajo en una service", "plazo", "tercerizacion-responsabilidad"),
    ("soy trabajadora del hogar", "norma", "ley-31047"),
    ("me accidenté en la obra", "plazo", "accidente-notificacion-24-horas"),
    ("practicante sin pago", "norma", "ley-28518"),
    ("no me dan vacaciones", "norma", "dleg-713"),
    ("home office", "norma", "ley-31572"),
]


class ConsultasReales(unittest.TestCase):
    def test_primera_de_su_clase(self):
        cfg = nucleo.cargar_config()
        docs = nucleo.preparar_docs(nucleo.cargar_registros(nucleo.MANUAL), cfg)
        for consulta, clase, esperado in ESPERADO:
            with self.subTest(consulta=consulta, clase=clase):
                r = nucleo.buscar(docs, consulta, cfg, clase=clase)
                self.assertTrue(r, "sin resultados")
                self.assertEqual(r[0][1]["id"], esperado)


if __name__ == "__main__":
    unittest.main()
