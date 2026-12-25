"""Sahte LM Studio ve Ollama ile uçtan uca testler: python -m unittest discover testler"""
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sunucu

GELEN = []


class Sahte(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def yaz(self, *satirlar):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"".join(s.encode() + b"\n" for s in satirlar))

    def do_GET(self):
        self.yaz(json.dumps({
            "/v1/models": {"data": [{"id": "text-embedding-nomic"}, {"id": "gemma"}, {"id": "qwen/qwen3.6-35b-a3b"}]},
            "/api/tags": {"models": [{"name": "llama3:8b"}, {"name": "qwen3.6:35b"}]},
            "/api/ps": {"models": [{"name": "qwen3.6:35b", "context_length": 4096}]},
        }.get(self.path, {})))

    def do_POST(self):
        GELEN.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        if self.path == "/api/chat":
            return self.yaz(json.dumps({"message": {"thinking": "hmm"}}),
                            json.dumps({"message": {"content": "AMAÇ: ollama"}}),
                            json.dumps({"message": {}, "done": True, "done_reason": "length"}))
        d = [{"reasoning_content": "hmm"}, {"content": "AMAÇ: "}, {"content": "şema"}]
        self.yaz(*("data: " + json.dumps({"choices": [{"delta": x}]}) for x in d), "", "data: [DONE]")


def ac(sinif, cls):
    s = cls(("127.0.0.1", 0), sinif)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"


class Testler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sahte, cls.arka = ac(Sahte, ThreadingHTTPServer)
        cls.srv, cls.on = ac(sunucu.Istek, sunucu.Sunucu)

    @classmethod
    def tearDownClass(cls):
        for s in (cls.sahte, cls.srv):
            s.shutdown()
            s.server_close()

    def setUp(self):
        GELEN.clear()
        sunucu.AYAR.clear()
        sunucu.AYAR["adres"] = self.arka

    def iste(self, yol, veri=None, **baslik):
        i = urllib.request.Request(self.on + yol, None if veri is None else json.dumps(veri).encode(),
                                   {"Content-Type": "application/json", **baslik})
        with sunucu.ACICI.open(i, timeout=10) as c:
            return c.read().decode()

    def cevir(self, **v):
        return [json.loads(s) for s in self.iste("/api/cevir", {"metin": "merhaba", **v}).splitlines()]

    def kod(self, *a, **k):
        with self.assertRaises(urllib.error.HTTPError) as h:
            self.iste(*a, **k)
        h.exception.close()
        return h.exception.code

    def test_sayfa(self):
        self.assertIn("İstek çevirici", self.iste("/"))

    def test_qwen_one_cikar(self):
        d = json.loads(self.iste("/api/durum"))
        self.assertEqual(d["model"], "qwen/qwen3.6-35b-a3b")
        self.assertNotIn("text-embedding-nomic", d["modeller"])

    def test_openai_akisi(self):
        p = self.cevir()
        self.assertEqual("".join(x["parca"] for x in p if x["tur"] == "metin"), "AMAÇ: şema")
        self.assertEqual(p[-1]["tur"], "bitti")
        self.assertFalse(GELEN[0]["chat_template_kwargs"]["enable_thinking"])

    def test_ollama_akisi(self):
        sunucu.AYAR["tur"] = "ollama"
        p = self.cevir(dusun=True)
        self.assertIn("kesildi", [x["tur"] for x in p])
        self.assertTrue(GELEN[0]["think"])
        self.assertEqual(GELEN[0]["options"]["num_ctx"], 16384)

    def test_qwen_yoksa(self):
        sunucu.AYAR["adres"] = "http://127.0.0.1:9"
        self.assertFalse(json.loads(self.iste("/api/durum"))["bagli"])
        self.assertEqual(self.kod("/api/cevir", {"metin": "x"}), 503)

    def test_baska_siteler_engellenir(self):
        self.assertEqual(self.kod("/api/cevir", {"metin": "x"}, Origin="https://kotu.example"), 403)
        self.assertEqual(self.kod("/api/durum", Host="kotu.example"), 403)

    def test_uzun_dokuman_baglami(self):
        sunucu.AYAR["tur"] = "ollama"
        self.cevir(uzun=True)
        self.assertEqual(GELEN[0]["options"]["num_ctx"], 32768)

    def test_outlook_istegi(self):
        eski, gelen = sunucu.outlook_ara, []
        sunucu.outlook_ara = lambda *a: gelen.append(a) or {"sonuc": []}
        try:
            self.iste("/api/outlook", {"kelimeler": [" satış ", ""], "gun": 90, "hepsi": True})
            self.assertEqual(gelen, [(["satış"], 90, True)])
            self.assertEqual(self.kod("/api/outlook", {"kelimeler": [" "]}), 400)
        finally:
            sunucu.outlook_ara = eski

    @unittest.skipUnless(os.name == "nt", "Yalnızca Windows")
    def test_outlook_betigi(self):
        sahte = Path(__file__).with_name("outlook_sahte.ps1")
        d = sunucu.outlook_ara(["mutabakat"], 90, True, sahte)
        self.assertEqual([m["konu"] for m in d["sonuc"]], ["Mutabakat raporu"], d)
        self.assertEqual(d["sonuc"][0]["kimden"], "Ayşe")
        self.assertEqual(d["sonuc"][0]["metin"], "Tablo: O'Brien\n\nSon")
        self.assertFalse(d["eksik"])
        self.assertEqual(len(sunucu.outlook_ara(["mutabakat"], 0, True, sahte)["sonuc"]), 2)
        self.assertEqual(len(sunucu.outlook_ara(["o'brien"], 0, False, sahte)["sonuc"]), 1)
        # Bu makinede Outlook yoksa anlaşılır bir hata dönmeli
        self.assertTrue({"hata", "sonuc"} & set(sunucu.outlook_ara(["x"], 1, True)))

    def test_bozuk_istek(self):
        self.assertEqual(self.kod("/api/cevir", {"metin": 5}), 400)


if __name__ == "__main__":
    unittest.main()
