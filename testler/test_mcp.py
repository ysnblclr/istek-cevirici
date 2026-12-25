"""Visual Studio sürümü testleri"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
_cikis = sys.stdout
import mcp_sunucu as mcp
sys.stdout = _cikis
import vs_kur


class McpTestleri(unittest.TestCase):
    def konus(self, *istekler):
        girdi = "".join((i if isinstance(i, str) else json.dumps({"jsonrpc": "2.0", **i})) + "\n" for i in istekler)
        s = subprocess.run([sys.executable, str(KOK / "mcp_sunucu.py")], input=girdi.encode(), capture_output=True, timeout=30)
        return [json.loads(x) for x in s.stdout.decode().splitlines()]

    def test_protokol(self):
        c = self.konus({"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                       {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
                       {"id": 3, "method": "prompts/list"}, "bozuk", {"id": 4, "method": "yok"},
                       {"id": 5, "method": "tools/call", "params": {"name": "istek_hazirla", "arguments": {"cumle": "satış iki katı"}}},
                       {"id": 6, "method": "tools/call", "params": {"name": "dokuman_hazirla", "arguments": {"konu": "x", "tur": "olmaz"}}},
                       {"id": 7, "method": "prompts/get", "params": {"name": "outlook_dokuman", "arguments": {"konu": "Satış", "kelimeler": "satış, yükleme", "tur": "etl"}}})
        self.assertEqual([x["id"] for x in c], [1, 2, 3, None, 4, 5, 6, 7])
        self.assertEqual(len(c[1]["result"]["tools"]), 3)
        self.assertEqual(c[4]["error"]["code"], -32601)
        self.assertIn("satış iki katı", c[5]["result"]["content"][0]["text"])
        self.assertTrue(c[6]["result"]["isError"])
        self.assertIn('["satış", "yükleme"]', c[7]["result"]["messages"][0]["content"]["text"])

    def test_postalar(self):
        eski = mcp.outlook_ara
        mcp.outlook_ara = lambda *a: {"toplam": 9, "sonuc": [
            {"konu": f"k{i}", "kimden": "A", "tarih": "2026", "klasor": "G", "metin": "x" * 6000, "kisaldi": False} for i in range(9)]}
        try:
            metin, hata = mcp.arac_calistir("outlook_ara", {"kelimeler": "satış, stok"})
            self.assertFalse(hata)
            self.assertLess(len(metin), mcp.POSTA_BUTCESI + 2000)
            self.assertIn('<posta no="K5">', metin)
            mcp.outlook_ara = lambda *a: {"hata": "yok"}
            self.assertEqual(mcp.arac_calistir("outlook_ara", {"kelimeler": ["a"]}), ("yok", True))
        finally:
            mcp.outlook_ara = eski

    def test_sayfa_ile_ayni_kaliplar(self):
        h = (KOK / "web" / "index.html").read_text(encoding="utf-8")
        dt = re.search(r"const DT=\[(.*?)\];\n", h, re.S).group(1)
        self.assertEqual({a: (b, c) for a, b, c in re.findall(r"\['(\w+)','([^']+)','([^']+)'\]", dt)}, mcp.TURLER)
        dg = re.search(r"const DG=\[(.*?)\];\n", h, re.S).group(1).replace("\\'", "’")
        self.assertEqual({a: (c, d) for a, c, d in re.findall(r"\['(\w+)','[^']+','([^']+)','([^']*)'\]", dg)}, mcp.ISLER)

    def test_kurulum_digerlerini_korur(self):
        with tempfile.TemporaryDirectory() as g:
            d = Path(g) / ".mcp.json"
            self.assertTrue(vs_kur.ayara_yaz(d, None))
            self.assertFalse(d.exists())
            d.write_text('{"inputs": [], "servers": {"github": {"url": "u"}}}', encoding="utf-8")
            self.assertTrue(vs_kur.ayara_yaz(d, {"command": "x"}))
            v = json.loads(d.read_text(encoding="utf-8"))
            self.assertEqual(set(v["servers"]), {"github", "istek-cevirici"})
            self.assertTrue(vs_kur.ayara_yaz(d, None))
            self.assertEqual(json.loads(d.read_text(encoding="utf-8")), {"inputs": [], "servers": {"github": {"url": "u"}}})
            d.write_text("{ // yorum\n}", encoding="utf-8")
            self.assertFalse(vs_kur.ayara_yaz(d, {"command": "x"}))
            self.assertEqual(d.read_text(encoding="utf-8"), "{ // yorum\n}")
            self.assertEqual(len(vs_kur.hedefler(Path(g), Path(g))), 1)


if __name__ == "__main__":
    unittest.main()
