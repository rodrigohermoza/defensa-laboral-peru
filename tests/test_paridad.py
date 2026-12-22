"""El orden y los puntajes de JS (sitio/buscador.js) deben ser idénticos a los de Python."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import ayuda
import nucleo

CASOS = [
    ("me botaron", {}), ("me despidieron embarazada", {}), ("DESPIDO", {}), ("despído arbitrario", {}),
    ("estoy embarazada y me botaron", {"tema": "despido"}), ("recibo por honorarios", {}),
    ("service", {}), ("cts", {"regimen": "mype"}), ("", {"tema": "despido"}), ("", {"clase": "plazo"}),
    ("", {}), ("de la", {}), ("plazo", {"regimen": "general"}), ("leyes", {}), ("despidos", {"clase": "norma"}),
    ("denunciar", {}), ("desnaturalizacion", {}), ("locación de servicios", {"clase": "norma"}),
    ("no me pagan", {}), ("zzzz", {}), ("Ley EJEMPLO 001", {}), ("embar", {}),
    ("quiero denunciar a mi jefe", {}), ("afp no pagada", {}), ("cuanto me toca de liquidacion", {}),
    ("estoy en negro", {}), ("horario nocturno", {}), ("sueldo minimo", {}), ("trabajo 12 horas", {}),
    ("soy practicante y no me pagan", {}), ("me discriminan por mi edad", {}), ("no me dan vacaciones", {}),
    ("me quieren hacer firmar mi renuncia", {}), ("me accidente en la obra", {}), ("me despedieron", {}),
    ("me botaron estando embarazada", {}), ("me tienen sin hacer nada", {}), ("me cambiaron de sede", {}),
    ("me corrieron encinta", {}), ("estoy embarazada", {"clase": "resolucion"}), ("receta de ceviche", {}),
    ("futbol peruano", {}), ("liquidasion", {}), ("vacasiones", {}), ("gratificasion", {}), ("essalu", {}), ("sunafyl", {}),
]

JS = r"""
const fs = require("fs");
const B = require(process.argv[2] + "/buscador.js");
const leer = f => JSON.parse(fs.readFileSync(process.argv[2] + "/" + f, "utf8"));
const cfg = B.prepararConfig(leer("pesos.json"), leer("sinonimos.json"), leer("etiquetas.json"));
const indice = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const docs = B.prepararDocs(indice.registros, cfg);
const casos = JSON.parse(process.argv[4]);
console.log(JSON.stringify(casos.map(([q, f]) =>
  [B.dudosa(docs, q, cfg), B.buscar(docs, q, cfg, f).map(x => [x.reg.id, x.puntaje])])));
"""


@unittest.skipUnless(shutil.which("node"), "node no está instalado")
class Paridad(unittest.TestCase):
    def test_datos_de_ejemplo(self):
        self.comparar(ayuda.DATOS)

    def test_fichas_reales(self):
        self.comparar(nucleo.MANUAL)

    def test_campos_nuevos_de_resoluciones(self):
        """pregunta, respuesta y frases entran en la búsqueda igual en los dos lados."""
        regs = nucleo.cargar_registros(ayuda.DATOS)
        for r in regs:
            if r["id"] == "ej-res-a":
                r.update(pregunta="¿Me pueden botar embarazada?", respuesta="No. Ejemplo.",
                         frases=["me corrieron encinta"])
        cfg = nucleo.cargar_config()
        ids = [x["id"] for _, x in nucleo.buscar(nucleo.preparar_docs(regs, cfg), "me corrieron encinta", cfg)]
        self.assertEqual(ids[0], "ej-res-a")
        self.comparar(regs)

    def comparar(self, origen):
        cfg = nucleo.cargar_config()
        regs = origen if isinstance(origen, list) else nucleo.cargar_registros(origen)
        docs = nucleo.preparar_docs(regs, cfg)
        with tempfile.TemporaryDirectory() as t:
            idx = Path(t) / "indice.json"
            idx.write_text(json.dumps({"registros": regs}), encoding="utf-8")
            js = Path(t) / "p.js"
            js.write_text(JS, encoding="utf-8")
            out = subprocess.run(["node", str(js), str(ayuda.SITIO), str(idx), json.dumps(CASOS)],
                                 capture_output=True, text=True, check=True).stdout
        for (q, f), esperado in zip(CASOS, json.loads(out)):
            py = [[r["id"], p] for p, r in nucleo.buscar(docs, q, cfg, **f)]
            self.assertEqual([nucleo.dudosa(docs, q, cfg), py], esperado, f"{q!r} {f}")


if __name__ == "__main__":
    unittest.main()
