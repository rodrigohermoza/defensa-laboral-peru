import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import ayuda
import revisar_enlaces


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"x")
        elif self.path == "/mueve":
            self.send_response(301)
            self.send_header("Location", "/ok")
            self.end_headers()
        elif self.path == "/prohibido":
            self.send_response(403)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


class Enlaces(unittest.TestCase):
    def test_estados(self):
        srv = HTTPServer(("127.0.0.1", 0), Manejador)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"
        try:
            esperado = {"/ok": "ok", "/mueve": "redirige", "/prohibido": "bloqueado", "/nada": "caído"}
            for ruta, estado in esperado.items():
                self.assertEqual(revisar_enlaces.revisar(base + ruta, 5)[0], estado, ruta)
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(revisar_enlaces.revisar("http://127.0.0.1:1/", 2)[0], "caído")

    def test_recolectar_y_informe(self):
        urls = revisar_enlaces.recolectar(ayuda.DATOS)
        self.assertGreater(len(urls), 5)
        md = revisar_enlaces.informe([("https://a.invalid/", "caído", "DNS", ["x"])], "2026-01-01")
        self.assertIn("## caído (1)", md)


if __name__ == "__main__":
    unittest.main()
