"""Kol A okuma dosyasini hazirlar / puanlari anahtarla acar. Puanlar yapay zekaya aittir."""
import json, secrets, sys
from pathlib import Path
B = Path(__file__).resolve().parent; S = B / "sonuclar/kol_a"; Y = B / "yapay_zeka_degerlendirme/kol_a"


def cikti(kol, i):
    t = json.loads((S / kol / f"{i}.json").read_text(encoding="utf-8"))["sonuc"]["inceleme_taslagi"]
    return t["sadelestirilmis_metin"] if t else None


def karar(k0, a):
    """k0, a: {id: anlam 0-2 veya None (cikti yok)}"""
    kotu = lambda x: x in (None, 0); I = sorted(k0)
    d = sum(kotu(k0[i]) and not kotu(a[i]) for i in I); b = sum(kotu(a[i]) and not kotu(k0[i]) for i in I)
    yok = (sum(k0[i] is None for i in I), sum(a[i] is None for i in I))
    return {"n": len(I), "duzelen": d, "bozulan": b, "ciktisiz_K0_A": yok, "secim": "A" if d - b >= 3 and b <= 1 and yok[1] <= yok[0] else "K0"}


def main(is_):
    ids = sorted(int(p.stem) for p in (S / "K0").glob("*.json"))
    assert ids and ids == sorted(int(p.stem) for p in (S / "A").glob("*.json")), "Iki kolun uretimi tamamlanmadi"
    if is_ == "hazirla":
        assert not (Y / "anahtar.json").exists(), "Anahtar var; yeniden karistirilmaz"
        Y.mkdir(parents=True, exist_ok=True); R, O, A = secrets.SystemRandom(), [], {}
        for i in R.sample(ids, len(ids)):
            m = {}
            for kol in ("K0", "A"):
                t = cikti(kol, i)
                if t: m.setdefault(t, "A" + secrets.token_hex(3)); A[f"{i}/{kol}"] = m[t]
                else: A[f"{i}/{kol}"] = None
            k = json.loads((S / "K0" / f"{i}.json").read_text(encoding="utf-8"))["sonuc"]["kaynak_metin"]
            O.append({"kaynak": k, "adaylar": [{"kod": c, "metin": t} for t, c in R.sample(sorted(m.items()), len(m))]})
        (Y / "okuma.json").write_text(json.dumps(O, ensure_ascii=False, indent=1), encoding="utf-8")
        (Y / "anahtar.json").write_text(json.dumps(A, indent=1), encoding="utf-8"); print("okuma:", sum(len(x["adaylar"]) for x in O), "metin")
    elif is_ == "ac":
        P = json.loads((Y / "puan.json").read_text(encoding="utf-8")); assert P["insan"] is False
        A = json.loads((Y / "anahtar.json").read_text(encoding="utf-8")); f = lambda kol: {i: (P["puan"][A[f"{i}/{kol}"]] if A[f"{i}/{kol}"] else None) for i in ids}
        r = {"UYARI": "Yapay zeka okumasi, kesifsel", "K0": f("K0"), "A": f("A"), **karar(f("K0"), f("A"))}
        (Y / "karar.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
