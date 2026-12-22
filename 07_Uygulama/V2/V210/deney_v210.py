"""Kol A: YAPAY ZEKA DEGERLENDIRMESINE DAYALI KESIFSEL DENEY.

  python deney_v210.py               kuru calisma: girdileri kurar, GPU kullanmaz
  python deney_v210.py --calistir    K0 ve A uretimi (kaldigi yerden surer)

Ilk tasarim insan puani istiyordu; insan degerlendirmesi kapsamdan cikarildigi
icin protokol DENEY_PLANI.md'de yeniden tanimlandi. Her sonuc dosyasi bu
siniri tasir. test.jsonl acilmaz, egitim yapilmaz, V2.9 dosyalarina yazilmaz.

Normalizasyon 50 val kaydindan yalniz 16'sinin girdisini degistirir. Digerlerinde
iki kol ayni olacagindan yalniz bu kayitlar iki kolda da uretilir.
"""
import argparse, json, sys, time
from pathlib import Path
B = Path(__file__).resolve().parent
sys.path[:0] = [str(B.parent / "V29/deneyler")]
import ortak as o
sys.path.insert(0, str(B))
from motor_v210 import VERSION, sadelestir
from taraf_normalize_v210 import normalize
KOLLAR = {"K0": False, "A": True}
KAPSAM = {"tur": "kesifsel", "degerlendirme": "yapay_zeka", "insan_degerlendirmesi": False, "veri": "val (gelistirme verisi)"}


def main():
    a = argparse.ArgumentParser(); a.add_argument("--calistir", action="store_true"); a = a.parse_args()
    D = {r["id"]: r["orijinal"] for r in o.oku("val")}
    ids = [i for i in sorted(D) if normalize(D[i])["metin"] != D[i]]
    print(f"Etkilenen kayit: {len(ids)}/{len(D)} {ids}")

    if not a.calistir:
        print("KURU CALISMA: uretim yapilmadi."); return

    from gpu_val_v29 import yukle
    uret = None
    # Kollar kayit bazinda ardisik: sicaklik/surucu etkisi iki kola esit dagilir.
    for no, i in enumerate(ids, 1):
        for kol, norm in KOLLAR.items():
            f = B / "sonuclar/kol_a" / kol / f"{i}.json"
            if f.exists(): continue
            f.parent.mkdir(parents=True, exist_ok=True)
            uret = uret or yukle(); t = time.perf_counter()
            r = sadelestir(D[i], uret, normalizasyon=norm, yedek=False)
            g = f.with_suffix(".tmp")
            g.write_text(json.dumps({"id": i, "kol": kol, "kapsam": KAPSAM, "surum": VERSION, "sure_sn": round(time.perf_counter() - t, 1), "sonuc": r}, ensure_ascii=False, indent=2), encoding="utf-8"); g.replace(f)
            print(f"[{no}/{len(ids)}] ID {i} {kol} {r['yontem']} {r['teknik_durum']} aday={len(r['adaylar'])} {time.perf_counter() - t:.0f} sn", flush=True)
    print("TAMAMLANDI:", B / "sonuclar/kol_a")


if __name__ == "__main__":
    main()
