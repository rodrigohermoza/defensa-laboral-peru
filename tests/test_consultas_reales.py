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

# Consultas con las que la versión anterior fallaba: la primera guía debe ser esta
GUIAS = [
    ("afp no pagada", "afp-y-essalud"),
    ("cuanto me toca de liquidacion", "liquidacion"),
    ("estoy en negro", "sin-planilla"),
    ("trabajo 12 horas", "horas-extras"),
    ("soy practicante y no me pagan", "practicantes"),
    ("me discriminan por mi edad", "discriminacion"),
    ("no me dan vacaciones", "vacaciones"),
    ("me quieren hacer firmar mi renuncia", "hostilidad"),
    ("me accidente en la obra", "accidente-y-seguridad"),
    ("me despedieron", "despido"),
    ("liquidasion", "liquidacion"),
    ("vacasiones", "vacaciones"),
    ("gratificasion", "gratificaciones-y-cts"),
    ("essalu", "afp-y-essalud"),
    ("me botaron", "despido"),
    ("no me pagan mi sueldo", "sueldo-impago"),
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

    def cargar(self):
        cfg = nucleo.cargar_config()
        return cfg, nucleo.preparar_docs(nucleo.cargar_registros(nucleo.MANUAL), cfg)

    def test_denunciar(self):
        cfg, docs = self.cargar()
        r = [x for _, x in nucleo.buscar(docs, "quiero denunciar a mi jefe", cfg)]
        canales = [x["id"] for x in r if x["clase"] == "canal"]
        self.assertEqual(canales[0], "sunafil-denuncia-virtual")
        self.assertNotIn("accidente-notificacion-24-horas", [x["id"] for x in r])
        # En pantalla van guía, plazo y canal: no debe haber plazos delante del canal
        self.assertEqual([x["id"] for x in r if x["clase"] == "plazo"], [])
        self.assertIn("sunafil-denuncia-virtual", [x["id"] for _, x in nucleo.buscar(docs, "sunafyl", cfg)])

    def test_sin_falsos_positivos(self):
        cfg, docs = self.cargar()
        r = nucleo.buscar(docs, "cuanto me toca de liquidacion", cfg)
        ids = [x["id"] for _, x in r]
        self.assertNotIn("acoso-sexual", ids[:5])
        self.assertNotIn("hostigamiento-medidas-proteccion", ids)
        for consulta in ("horario nocturno", "sueldo minimo"):
            self.assertTrue(nucleo.buscar(docs, consulta, cfg), consulta)

    @unittest.skipUnless((nucleo.MANUAL / "guias.json").exists(), "todavía no existe data/manual/guias.json")
    def test_guia_principal(self):
        cfg, docs = self.cargar()
        for consulta, esperado in GUIAS:
            with self.subTest(consulta=consulta):
                r = nucleo.buscar(docs, consulta, cfg, clase="guia")
                self.assertTrue(r, "sin resultados")
                self.assertEqual(r[0][1]["id"], esperado)


if __name__ == "__main__":
    unittest.main()
