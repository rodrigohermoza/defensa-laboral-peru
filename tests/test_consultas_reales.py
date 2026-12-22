"""Frases comunes sobre las fichas reales: la ficha clave debe salir primera en su clase."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import ayuda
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

# Lo que ve la persona: la guía de la tarjeta de respuesta (None = no se presenta ninguna como "tu caso")
TARJETA = [
    ("me botaron estando embarazada", "embarazo-y-licencias"), ("no me pagan hace 2 meses", "sueldo-impago"),
    ("me tienen sin hacer nada", "hostilidad"), ("me cambiaron de sede", "hostilidad"),
    ("me mandaron a otra ciudad", "hostilidad"), ("me pagan por recibo", "sin-planilla"), ("me botaron", "despido"),
    ("me quieren hacer renunciar", "hostilidad"), ("mi jefe me grita", "hostilidad"),
    ("mi jefe me acosa", "acoso-sexual"), ("no me depositan la cts", "gratificaciones-y-cts"),
    ("no me pagaron la grati", "gratificaciones-y-cts"), ("no tengo contrato", "sin-planilla"),
    ("me bajaron el sueldo", "hostilidad"), ("no me renovaron el contrato", "contrato-temporal"),
    ("soy CAS y no me renuevan", "estado-cas"), ("trabajo en una casa y no me dan descanso", "trabajo-del-hogar"),
    ("me pagan menos que a un compañero varón", "discriminacion"),
    ("me botaron por afiliarme al sindicato", "sindicato"), ("trabajo por una service", "tercerizacion"),
    ("soy practicante y me hacen trabajar de más", "practicantes"),
    ("me obligan a dormir en la mina", "hostilidad"), ("no me dan licencia de paternidad", "embarazo-y-licencias"),
    ("me suspendieron sin sueldo", "sueldo-impago"), ("estoy en planilla pero no me aportan a la afp", "afp-y-essalud"),
    ("receta de ceviche", None),
]
NO_LABORALES = ["receta de ceviche", "precio del dolar hoy", "como sacar mi dni", "alquiler de departamento",
                "futbol peruano", "mi vecino hace ruido", "me robaron el celular", "asdfgh qwerty"]

JS = r"""
const fs = require("fs");
const B = require(process.argv[2] + "/buscador.js");
const leer = f => JSON.parse(fs.readFileSync(f, "utf8"));
const s = n => leer(process.argv[2] + "/" + n);
const cfg = B.prepararConfig(s("pesos.json"), s("sinonimos.json"), s("etiquetas.json"));
const registros = leer(process.argv[3]);
const docs = B.prepararDocs(registros, cfg), porId = new Map(registros.map(r => [r.id, r]));
const sug = B.prepararSugerencias(registros, cfg);
console.log(JSON.stringify(JSON.parse(process.argv[4]).map(q => {
  const v = B.armar(B.buscar(docs, q, cfg), porId, { texto: q, minimo: cfg.pesos.guia_principal_pct });
  return { guia: v.guia && v.guia.id, casos: v.casos.map(r => r.id), canales: v.canales.map(r => r.id),
    decisiones: v.decisiones.map(r => r.id), sugerencias: B.sugerir(sug, q, cfg).map(x => x.id) };
})));
"""


def ver(consultas):
    """Corre en node la lógica que decide qué se muestra, con las fichas reales y sus relaciones."""
    datos = {a: nucleo.leer_json(nucleo.MANUAL / f"{a}.json") for a in nucleo.ARCHIVOS}
    rel = nucleo.relacionar(datos)
    regs = [{**r, **rel.get(r["id"], {})} for r in nucleo.cargar_registros(nucleo.MANUAL)]
    with tempfile.TemporaryDirectory() as t:
        idx, js = Path(t) / "r.json", Path(t) / "v.js"
        idx.write_text(json.dumps(regs), encoding="utf-8")
        js.write_text(JS, encoding="utf-8")
        out = subprocess.run(["node", str(js), str(ayuda.SITIO), str(idx), json.dumps(consultas)],
                             capture_output=True, text=True, check=True).stdout
    return dict(zip(consultas, json.loads(out)))


@unittest.skipUnless(shutil.which("node"), "node no está instalado")
class LoQueSeVe(unittest.TestCase):
    def test_tarjeta_y_casos(self):
        vistas = ver([q for q, _ in TARJETA])
        for consulta, guia in TARJETA:
            with self.subTest(consulta=consulta):
                v = vistas[consulta]
                self.assertEqual(v["guia"], guia)
                self.assertLessEqual(len(v["casos"]), 3)
                self.assertEqual(len(set(v["casos"])), len(v["casos"]))
                self.assertFalse(set(v["casos"]) & set(v["decisiones"]))
        self.assertIn("rsp-012-2022", vistas["me botaron estando embarazada"]["casos"])
        self.assertEqual(vistas["me tienen sin hacer nada"]["casos"][0], "rsp-004-2024")
        self.assertIn("rsp-005-2024", vistas["me cambiaron de sede"]["casos"])

    def test_sugerencias(self):
        vistas = ver(["me bota", "embaraz", "me cambiaron de sede", "vacac", "a", "zzzz"])
        self.assertEqual(vistas["me bota"]["sugerencias"][0], "despido")
        self.assertIn("embarazo-y-licencias", vistas["embaraz"]["sugerencias"])
        self.assertIn("hostilidad", vistas["me cambiaron de sede"]["sugerencias"])
        self.assertEqual(vistas["vacac"]["sugerencias"][0], "vacaciones")
        self.assertEqual(vistas["a"]["sugerencias"], [])
        self.assertEqual(vistas["zzzz"]["sugerencias"], [])
        self.assertTrue(all(len(v["sugerencias"]) <= 6 for v in vistas.values()))


class NoEsLaboral(unittest.TestCase):
    def test_aviso(self):
        cfg = nucleo.cargar_config()
        docs = nucleo.preparar_docs(nucleo.cargar_registros(nucleo.MANUAL), cfg)
        for q in NO_LABORALES:
            self.assertTrue(nucleo.dudosa(docs, q, cfg), q)
        for q, guia in TARJETA:
            if guia:
                self.assertFalse(nucleo.dudosa(docs, q, cfg), q)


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
