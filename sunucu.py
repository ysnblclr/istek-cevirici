"""İstek çevirici: sayfayı açar ve istekleri bu bilgisayardaki Qwen'e iletir.

Yalnızca Python standart kütüphanesini kullanır. Ayar gerekmez; istenirse
ayarlar.json ile adres, model ve port sabitlenebilir.
"""
import base64
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

KOK = Path(__file__).resolve().parent
KIMLIK = "istek-cevirici"
# (ad, adres, tür)
ADAYLAR = [
    ("LM Studio", "http://127.0.0.1:1234", "openai"),
    ("Ollama", "http://127.0.0.1:11434", "ollama"),
    ("llama.cpp", "http://127.0.0.1:8080", "openai"),
]
EN_BUYUK_ISTEK = 1_000_000
# Yerel adreslere sistem vekil sunucusu üzerinden gidilmesin
ACICI = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def ayarlari_oku():
    dosya = KOK / "ayarlar.json"
    if not dosya.exists():
        return {}
    try:
        veri = json.loads(dosya.read_text(encoding="utf-8-sig"))
        return veri if isinstance(veri, dict) else {}
    except (OSError, ValueError) as hata:
        print(f"ayarlar.json okunamadı, varsayılanlar kullanılıyor: {hata}")
        return {}


AYAR = ayarlari_oku()


def json_al(adres, veri=None, sure=2.5):
    govde = None if veri is None else json.dumps(veri).encode()
    istek = urllib.request.Request(adres, govde, {"Content-Type": "application/json"})
    with ACICI.open(istek, timeout=sure) as cevap:
        return json.load(cevap)


def adaylar():
    adres = str(AYAR.get("adres") or "").rstrip("/")
    if not adres:
        return ADAYLAR
    if adres.endswith("/v1"):
        adres = adres[:-3]
    tur = AYAR.get("tur") or ("ollama" if urlsplit(adres).port == 11434 else "openai")
    return [("Qwen sunucusu", adres, tur)]


def model_sirasi(ad):
    """Qwen 3.6 önce, diğer Qwen'ler sonra, kalanlar en sonda."""
    k = ad.lower().replace("-", "").replace("_", "").replace(" ", "")
    return (0 if "qwen3.6" in k else 1 if "qwen" in k else 2, ad.lower())


def bul():
    """Çalışan sunucuyu ve modellerini bulur, yoksa None döner."""
    for ad, adres, tur in adaylar():
        try:
            if tur == "ollama":
                modeller = [m["name"] for m in json_al(adres + "/api/tags").get("models", [])]
            else:
                modeller = [m["id"] for m in json_al(adres + "/v1/models").get("data", [])]
        except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
            continue
        modeller = sorted((m for m in modeller if "embed" not in m.lower()), key=model_sirasi)
        if not modeller:
            continue
        secili = AYAR.get("model")
        return {"ad": ad, "adres": adres, "tur": tur, "modeller": modeller,
                "model": secili if secili in modeller else modeller[0]}
    return None


def lm_studio_baslat():
    """LM Studio kuruluysa yerel sunucusunu açmayı dener."""
    ad = "lms.exe" if os.name == "nt" else "lms"
    yol = shutil.which("lms") or str(Path.home() / ".lmstudio" / "bin" / ad)
    if not Path(yol).exists():
        return False
    print("LM Studio sunucusu açılıyor...")
    try:
        return subprocess.run([yol, "server", "start"], timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


OUTLOOK_KILIDI = threading.Lock()
OUTLOOK_HATALARI = {
    "yok": "Klasik Outlook bulunamadı. Yeni Outlook dışarıdan aramaya izin vermiyor. "
           "Klasik Outlook'a geç veya postanın metnini kopyalayıp yapıştır.",
    "windows": "Outlook araması yalnızca Windows'ta çalışır. Postanın metnini kopyalayıp yapıştır.",
}


def outlook_ara(kelimeler, gun, hepsi, betik=KOK / "outlook.ps1"):
    """Klasik Outlook'ta arar. Bilgisayardaki Outlook'u okur, internete bir şey göndermez."""
    if os.name != "nt":
        return {"hata": OUTLOOK_HATALARI["windows"]}
    kabuk = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    girdi = base64.b64encode(json.dumps({"kelimeler": kelimeler, "gun": gun, "hepsi": hepsi}).encode())
    try:
        with OUTLOOK_KILIDI:
            s = subprocess.run([str(kabuk), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                "-File", str(betik)], input=girdi, capture_output=True, timeout=180,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        d = json.loads(base64.b64decode(s.stdout.strip(), validate=True))
    except subprocess.TimeoutExpired:
        return {"hata": "Outlook zamanında cevap vermedi. Outlook'ta açık bir uyarı penceresi varsa kapat, "
                        "sonra daha kısa bir tarih aralığıyla dene."}
    except (OSError, ValueError):
        return {"hata": "Outlook araması başlatılamadı. Şirket güvenlik ayarı PowerShell'i engelliyor olabilir."}
    if d.get("hata"):
        return {"hata": OUTLOOK_HATALARI.get(d["hata"]) or f"Outlook hata verdi: {d.get('ayrinti', '')}"}
    return d


def ollama_baglami(adres, model, en_az=16384):
    """Yüklü modelin bağlamını korur; küçükse en_az kadar ister (Ollama'nın varsayılanı 4K olabilir)."""
    try:
        for m in json_al(adres + "/api/ps").get("models", []):
            if m.get("name") == model and int(m.get("context_length") or 0) >= min(en_az, 32768):
                return int(m["context_length"])
    except (OSError, ValueError, TypeError, AttributeError, http.client.HTTPException):
        pass
    return en_az


def qwen_akisi(b, model, metin, dusun, uzun=False):
    """Qwen'in cevabını ("metin" | "dusunce" | "kesildi", parça) çiftleri olarak verir."""
    ornekleme = {"temperature": 1.0, "top_p": 0.95} if dusun else {"temperature": 0.7, "top_p": 0.8}
    mesajlar = [{"role": "user", "content": metin}]
    if b["tur"] == "ollama":
        adres = b["adres"] + "/api/chat"
        veri = {"model": model, "messages": mesajlar, "stream": True, "think": dusun,
                "options": {**ornekleme, "top_k": 20, "num_ctx": ollama_baglami(b["adres"], model, 32768 if uzun else 16384)}}
    else:
        adres = b["adres"] + "/v1/chat/completions"
        veri = {"model": model, "messages": mesajlar, "stream": True, **ornekleme, "top_k": 20,
                "max_tokens": (12000 if dusun else 4000) + (4000 if uzun else 0),
                "chat_template_kwargs": {"enable_thinking": dusun}}
    istek = urllib.request.Request(adres, json.dumps(veri).encode(), {"Content-Type": "application/json"})
    # Model ilk istekte belleğe yüklenebilir, bu yüzden süre uzun
    with ACICI.open(istek, timeout=600) as cevap:
        for satir in cevap:
            satir = satir.decode("utf-8", "replace").strip()
            if b["tur"] != "ollama":
                if not satir.startswith("data:"):
                    continue
                satir = satir[5:].strip()
                if satir == "[DONE]":
                    return
            if not satir:
                continue
            p = json.loads(satir)
            if p.get("error"):
                h = p["error"]
                raise RuntimeError(h.get("message", str(h)) if isinstance(h, dict) else str(h))
            if b["tur"] == "ollama":
                m, neden = p.get("message") or {}, p.get("done_reason")
                dusunce = m.get("thinking")
            else:
                sec = (p.get("choices") or [{}])[0]
                m, neden = sec.get("delta") or {}, sec.get("finish_reason")
                dusunce = m.get("reasoning_content") or m.get("reasoning")
            if dusunce:
                yield "dusunce", ""
            if m.get("content"):
                yield "metin", m["content"]
            if neden == "length":
                yield "kesildi", ""


class Istek(BaseHTTPRequestHandler):
    server_version = "IstekCevirici"

    def log_message(self, *_):
        pass

    def yerel_mi(self):
        """Başka sitelerin tarayıcı üzerinden bu sunucuyu kullanmasını engeller."""
        port = self.server.server_address[1]
        izinli = {f"127.0.0.1:{port}", f"localhost:{port}"}
        kaynak = self.headers.get("Origin")
        return self.headers.get("Host") in izinli and (
            kaynak is None or kaynak in {"http://" + i for i in izinli})

    def yaz(self, kod, govde, tur="application/json; charset=utf-8"):
        if not isinstance(govde, bytes):
            govde = json.dumps(govde, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                         "connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):
        if not self.yerel_mi():
            return self.yaz(403, {"hata": "İzin yok"})
        yol = urlsplit(self.path).path
        if yol == "/":
            return self.yaz(200, (KOK / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if yol == "/api/durum":
            b = bul()
            return self.yaz(200, {"uygulama": KIMLIK, "bagli": bool(b), "ad": b and b["ad"],
                                  "model": b and b["model"], "modeller": b["modeller"] if b else []})
        self.yaz(404, {"hata": "Bulunamadı"})

    def do_POST(self):
        if not self.yerel_mi() or self.headers.get_content_type() != "application/json":
            return self.yaz(403, {"hata": "İzin yok"})
        yol = urlsplit(self.path).path
        if yol not in ("/api/cevir", "/api/outlook"):
            return self.yaz(404, {"hata": "Bulunamadı"})
        try:
            boy = int(self.headers.get("Content-Length", 0))
            if not 0 < boy <= EN_BUYUK_ISTEK:
                return self.yaz(413, {"hata": "Metin çok uzun"})
            veri = json.loads(self.rfile.read(boy))
            if yol == "/api/outlook":
                kelimeler = [k.strip()[:100] for k in veri["kelimeler"] if k.strip()][:10]
                if not kelimeler:
                    raise ValueError
                return self.yaz(200, outlook_ara(kelimeler, max(0, int(veri.get("gun") or 0)), bool(veri.get("hepsi"))))
            metin = veri["metin"]
            if not isinstance(metin, str) or not metin.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.yaz(400, {"hata": "İstek okunamadı"})
        b = bul()
        if not b:
            return self.yaz(503, {"hata": "Qwen bulunamadı"})
        model = veri.get("model") if veri.get("model") in b["modeller"] else b["model"]
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        def gonder(**p):
            self.wfile.write((json.dumps(p, ensure_ascii=False) + "\n").encode())
            self.wfile.flush()

        try:
            try:
                for tur, parca in qwen_akisi(b, model, metin, bool(veri.get("dusun")), bool(veri.get("uzun"))):
                    gonder(tur=tur, parca=parca)
                gonder(tur="bitti")
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                raise
            except urllib.error.HTTPError as hata:
                gonder(tur="hata", parca=f"{b['ad']} hata verdi ({hata.code}): "
                                         + hata.read(400).decode("utf-8", "replace"))
            except (OSError, ValueError, RuntimeError, http.client.HTTPException) as hata:
                gonder(tur="hata", parca=f"{b['ad']}: {hata}")
        except OSError:
            pass  # Kullanıcı durdurdu veya sayfayı kapattı


class Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    # Windows'ta aynı portu iki programın birden açmasını önler
    allow_reuse_address = os.name != "nt"


def zaten_acik(port):
    try:
        return json_al(f"http://127.0.0.1:{port}/api/durum", sure=10).get("uygulama") == KIMLIK
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return False


def tarayici_ac(adres):
    if not os.environ.get("TARAYICI_ACMA"):
        webbrowser.open(adres)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    port = int(AYAR.get("port") or 8765)
    adres = f"http://127.0.0.1:{port}/"
    try:
        sunucu = Sunucu(("127.0.0.1", port), Istek)
    except OSError:
        if zaten_acik(port):
            print("İstek çevirici zaten açık, sayfa gösteriliyor.")
            return tarayici_ac(adres)
        sys.exit(f"{port} numaralı portu başka bir program kullanıyor. "
                 "ayarlar.json dosyasına farklı bir port yaz.")
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    b = bul() or (not AYAR.get("adres") and lm_studio_baslat() and bul()) or None
    print("-" * 56)
    print(f"  İstek çevirici açık: {adres}")
    print(f"  Bağlanan model: {b['model']} ({b['ad']})" if b else
          "  Qwen bulunamadı. LM Studio veya Ollama'yı aç,\n  sonra sayfadaki 'Yeniden dene' düğmesine bas.")
    print("  Kapatmak için bu pencereyi kapat.")
    print("-" * 56, flush=True)
    tarayici_ac(adres)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
