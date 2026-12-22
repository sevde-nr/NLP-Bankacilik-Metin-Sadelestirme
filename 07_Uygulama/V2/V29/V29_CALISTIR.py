r"""V2.9 calistirici. Etkinlestirme veya ilke degisikligi gerekmez:

  python V29_CALISTIR.py test
  python V29_CALISTIR.py pilot
  python V29_CALISTIR.py val

test : eski ve yeni tum testler. Eski testler gecici bir kopyada calisir; bu
       sayede sinir_durumlari_raporu.json gibi eski raporlarin uzerine yazilmaz.
pilot: 15 kayit, GPU. val: 50 kayit, GPU. Egitim yok; test.jsonl acilmaz.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime
from pathlib import Path

V29 = Path(__file__).resolve().parent
V2 = V29.parent
KOK = V2.parent.parent
ORTAM = {**os.environ, "HF_HOME": os.environ.get("HF_HOME") or str(KOK / "hf_cache"), "HF_HUB_OFFLINE": "1",
         "TRANSFORMERS_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}


def test(modul, dizin):
    r = subprocess.run([sys.executable, "-m", "unittest", modul], cwd=dizin, env=ORTAM,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    c = r.stdout + r.stderr
    n = re.search(r"^Ran (\d+) test", c, re.M)
    s = {"modul": modul, "adet": int(n[1]) if n else 0, "gecti": r.returncode == 0}
    if not s["gecti"]:
        s["cikti"] = c[-3000:]
    print("OK  " if s["gecti"] else "HATA", s["adet"], modul, flush=True)
    return s


def testler():
    sonuc = []
    with tempfile.TemporaryDirectory(prefix="v29_test_") as g:
        ust = Path(g) / "07_Uygulama"
        v2 = ust / "V2"
        v2.mkdir(parents=True)
        for f in V2.parent.glob("*.py"):
            shutil.copy2(f, ust)
        for f in V2.glob("*.py"):
            shutil.copy2(f, v2)
        shutil.copytree(V2 / "hibrit_v26", v2 / "hibrit_v26", ignore=shutil.ignore_patterns("__pycache__"))
        yerel = {"test_guvenli_sade", "test_kritik_cikar", "test_kritik_v27"}
        for f in sorted(v2.glob("test_*.py")):
            # Bu iki dosya unittest icermez; model deneme betikleridir.
            if f.stem not in ("test_nli_model", "test_nli_normalizasyon"):
                sonuc.append(test(f.stem, v2))
        for f in sorted((v2 / "hibrit_v26").glob("test_*.py")):
            sonuc.append(test(f.stem, v2 / "hibrit_v26") if f.stem in yerel
                         else test("hibrit_v26." + f.stem, v2))
    for m in ("testler.test_v29", "testler.test_gpu_akisi"):
        sonuc.append(test(m, V29))
    ozet = {"zaman": datetime.now().isoformat(timespec="seconds"), "toplam": sum(s["adet"] for s in sonuc),
            "hatali_modul": [s["modul"] for s in sonuc if not s["gecti"]], "moduller": sonuc}
    p = V29 / "sonuclar" / f"regresyon_{datetime.now():%Y%m%d_%H%M%S}.json"
    p.write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOPLAM", ozet["toplam"], "| HATALI MODUL", ozet["hatali_modul"] or "yok", "|", p)
    return bool(ozet["hatali_modul"])


if __name__ == "__main__":
    is_ = sys.argv[1] if len(sys.argv) == 2 else ""
    if is_ == "test":
        sys.exit(testler())
    if is_ in ("pilot", "val"):
        sys.exit(subprocess.run([sys.executable, str(V29 / "deneyler/gpu_val_v29.py"), "--kapsam", is_], env=ORTAM).returncode)
    sys.exit(__doc__)
