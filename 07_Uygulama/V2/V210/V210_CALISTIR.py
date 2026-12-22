r"""V2.10 / nihai motor Windows calistiricisi.
  python V210_CALISTIR.py KOMUT

dogrula   : sabitlenen dosyalari ve E3 adaptorunu SHA-256 ile denetler
test      : V2.10 ve nihai uygulama testleri (GPU gerekmez)
regresyon : eski surum testleri + yukaridakiler
uygulama  : Streamlit uygulamasi (yalniz bu bilgisayarda acilir)
metrikler : nihai/metrikler.json ve tablolar
grafikler : nihai/*.png
deney     : kol A uretimi (tamamlandi; eksik kayit yoksa yeniden uretmez)
"""
import hashlib, json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path
B = Path(__file__).resolve().parent; KOK = B.parent.parent.parent
ORTAM = {**os.environ, "HF_HOME": os.environ.get("HF_HOME") or str(KOK / "hf_cache"), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
TESTLER = ("testler.test_v210", "testler.test_nihai")


def ozet(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while x := f.read(1 << 22): h.update(x)
    return h.hexdigest()


def dogrula():
    M = json.loads((B / "NIHAI_SHA256.json").read_text(encoding="utf-8"))["dosyalar"]
    kotu = [ad for ad, h in M.items() if not (KOK / ad).is_file() or ozet(KOK / ad) != h]
    print(f"Nihai motor: {len(M) - len(kotu)}/{len(M)} dosya dogrulandi" + (f" | FARKLI: {kotu}" if kotu else "")); return not kotu


def calistir(*k, **kw): return subprocess.run([sys.executable, *map(str, k)], env=ORTAM, **{"cwd": B, **kw})


def testler():
    toplam, hatali = 0, []
    for m in TESTLER:
        r = calistir("-m", "unittest", m, "-v", capture_output=True, text=True, encoding="utf-8", errors="replace"); c = r.stdout + r.stderr
        n = re.search(r"^Ran (\d+) test", c, re.M); atla = re.search(r"skipped=(\d+)", c); toplam += int(n[1]) if n else 0
        print("OK  " if r.returncode == 0 else "HATA", n[1] if n else 0, m, f"(atlanan {atla[1]})" if atla else "", flush=True)
        if r.returncode: hatali.append(m); print(c[-4000:])
    return toplam, hatali


def regresyon():
    r = calistir(B.parent / "V29/V29_CALISTIR.py", "test", cwd=B.parent / "V29", stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace"); print(r.stdout)
    e = re.search(r"^TOPLAM (\d+)", r.stdout, re.M); t, h = testler()
    s = {"zaman": datetime.now().isoformat(timespec="seconds"), "eski": int(e[1]) if e else 0, "eski_gecti": r.returncode == 0, "yeni": t, "yeni_hatali": h}
    p = B / "nihai" / f"regresyon_{datetime.now():%Y%m%d_%H%M%S}.json"; p.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = s["eski_gecti"] and not h; print("GENEL TOPLAM", s["eski"] + t, "| BASARILI" if ok else "| HATA VAR", "|", p); return ok


if __name__ == "__main__":
    is_ = sys.argv[1] if len(sys.argv) == 2 else ""
    if is_ not in ("dogrula", "test", "regresyon", "uygulama", "metrikler", "grafikler", "deney"): sys.exit(__doc__)
    if not dogrula(): sys.exit("Sabitlenen dosyalar degismis; islem durduruldu.")
    if is_ == "dogrula": sys.exit(0)
    if is_ == "test": sys.exit(bool(testler()[1]))
    if is_ == "regresyon": sys.exit(not regresyon())
    if is_ == "uygulama": sys.exit(calistir("-m", "streamlit", "run", B / "uygulama.py", "--server.address", "localhost", "--browser.gatherUsageStats", "false", "--client.toolbarMode", "viewer").returncode)
    sys.exit(calistir(B / {"metrikler": "nihai_metrikler.py", "grafikler": "nihai_grafikler.py", "deney": "deney_v210.py"}[is_], *(["--calistir"] if is_ == "deney" else [])).returncode)
