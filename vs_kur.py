"""İstek çeviriciyi Visual Studio (ve varsa VS Code) sohbetine ekler veya --kaldir ile çıkarır."""
import json
import os
import shutil
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
DOSYALAR = ("mcp_sunucu.py", "sunucu.py", "outlook.ps1")
AD = "istek-cevirici"


def hedefler(ev, appdata):
    """(program, ayar dosyası). VS Code yalnızca kuruluysa eklenir."""
    h = [("Visual Studio", ev / ".mcp.json")]
    for ad, klasor in (("VS Code", "Code"), ("VS Code Insiders", "Code - Insiders")):
        if (appdata / klasor / "User").is_dir():
            h.append((ad, appdata / klasor / "User" / "mcp.json"))
    return h


def ayara_yaz(dosya, kayit):
    """Diğer sunuculara dokunmadan kaydı ekler; kayit None ise çıkarır. Dosya okunamıyorsa False döner."""
    veri = {}
    if dosya.exists():
        metin = dosya.read_text(encoding="utf-8-sig")
        if metin.strip():
            try:
                veri = json.loads(metin)
            except ValueError:
                return False
        if not isinstance(veri, dict) or not isinstance(veri.get("servers", {}), dict):
            return False
    elif kayit is None:
        return True
    yeni = {**veri, "servers": {k: v for k, v in veri.get("servers", {}).items() if k != AD}}
    if kayit is not None:
        yeni["servers"][AD] = kayit
    if yeni == veri:
        return True
    if dosya.exists():
        shutil.copy2(dosya, dosya.with_name(dosya.name + ".istek-yedek"))
    dosya.write_text(json.dumps(yeni, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if os.name != "nt":
        sys.exit("Bu kurulum Windows içindir. Elle kurulum README dosyasında.")
    kaldir = "--kaldir" in sys.argv
    yer = Path(os.environ["LOCALAPPDATA"]) / "IstekCevirici"
    kayit = None
    if not kaldir:
        yer.mkdir(parents=True, exist_ok=True)
        for d in DOSYALAR:
            shutil.copy2(KOK / d, yer / d)
        kayit = {"type": "stdio", "command": sys.executable, "args": ["-X", "utf8", str(yer / "mcp_sunucu.py")]}
    sorun = False
    for ad, dosya in hedefler(Path.home(), Path(os.environ["APPDATA"])):
        if ayara_yaz(dosya, kayit):
            print(f"  {ad}: {'çıkarıldı' if kaldir else 'eklendi'} ({dosya})")
        else:
            sorun = True
            print(f"  {ad}: {dosya} okunamadı, dosyaya dokunulmadı.")
            if kayit:
                print("  İçindeki \"servers\" bölümüne şunu elle ekle:")
                print(json.dumps({AD: kayit}, ensure_ascii=False, indent=2))
    if kaldir:
        shutil.rmtree(yer, ignore_errors=True)
    else:
        print("\n  Şimdi Visual Studio'yu kapatıp aç. Sohbette Agent modunu seç,\n"
              "  Tools (araçlar) listesinden istek-cevirici kutularını işaretle.")
    sys.exit(1 if sorun else 0)


if __name__ == "__main__":
    main()
