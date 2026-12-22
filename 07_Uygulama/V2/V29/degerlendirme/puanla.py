r"""Doldurulmus kor dosyalari anahtarla birlestirir. Puanlama bitince calistirin:

  python puanla.py dosya1.xlsx dosya2.xlsx

- Payda her sistemde 50 kayittir; cikti yoksa kayit basarisiz sayilir.
- Kabul (kati): Anlam 2 ve hicbir boyut H degil. Kabul (esnek): Anlam >= 1.
- Insan ve yapay zeka puanlari ayri raporlanir, birlestirilmez.
"""
import json, random, sys
from collections import Counter
from math import comb
from pathlib import Path
B = Path(__file__).resolve().parent
ANAHTAR = B / "ANAHTAR_PUANLAMA_BITMEDEN_ACMAYIN" / "anahtar.json"
BOYUT = ("Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayısal bilgi")

def dosya_oku(yol):
    from openpyxl import load_workbook
    wb = load_workbook(yol, data_only=True); s = {}; eksik = []
    kim = (str(wb["Yönerge"]["B3"].value or "").strip(), str(wb["Yönerge"]["B4"].value or "").strip())
    if not all(kim):
        eksik.append("Yönerge: değerlendirici adı veya türü boş")
    for ad in ("Metin", "Kritik"):
        r = list(wb[ad].iter_rows(values_only=True)); bas = r[0]
        for x in r[1:]:
            if not x[0]: continue
            d = dict(zip(bas, x))
            bos = [b for b in bas[3:] if b != "Not" and d[b] in (None, "")]
            if bos: eksik.append(f"{ad} {x[0]}: {', '.join(bos)}")
            s[x[0]] = {k: (int(v) if str(v).strip().isdigit() else v) for k, v in d.items() if k not in ("Kod", "Kaynak metin")}
    if eksik:
        raise SystemExit(f"{yol}: {len(eksik)} eksik satır var, puanlanmadı.\n  " + "\n  ".join(eksik[:15]))
    return {"kim": kim[0], "tur": kim[1], "puan": s}

def mcnemar(a, b):
    k, l = sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b)); n = k + l
    return {"kazanc": k, "kayip": l, "p": round(min(1, 2 * sum(comb(n, i) for i in range(min(k, l) + 1)) / 2 ** n), 4) if n else 1.0}

def ga(v):
    R = random.Random(0); o = sorted(sum(R.choices(v, k=len(v))) / len(v) for _ in range(5000)); return [round(o[125], 3), round(o[4874], 3)]

def ozet(puan, eslesme, ids=None):
    """puan: {kod: {"Anlam (0-2)": .., ...}}; eksik boyutlar atlanir (yalniz anlam okumasi icin)."""
    S = {}; K = {}
    for s in dict.fromkeys(e["sistem"] for e in eslesme):
        e = sorted((x for x in eslesme if x["sistem"] == s and (ids is None or x["id"] in ids)), key=lambda x: x["id"])
        m = [puan[x["metin_kodu"]] if x["cikti_var"] else None for x in e]
        k = [puan.get(x["kritik_kodu"]) if x["cikti_var"] else None for x in e]
        kati = [bool(p) and p["Anlam (0-2)"] == 2 and not any(p.get(b) == "H" for b in BOYUT) for p in m]
        var = [p for p in m if p]; o = lambda a, L: round(sum(p[a] for p in L) / len(L), 2) if L and all(a in p for p in L) else None
        K[s] = kati
        S[s] = {"n": len(e), "cikti_yok": m.count(None), "kabul_kati": sum(kati), "kabul_kati_oran": round(sum(kati) / len(e), 3), "ga95": ga(kati),
                "kabul_esnek": sum(bool(p) and p["Anlam (0-2)"] >= 1 for p in m), "agir_anlam_hatasi": sum(p["Anlam (0-2)"] == 0 for p in var),
                "sunulanlarda_kati_oran": round(sum(kati) / len(var), 3) if var else None,
                "boyut_hatasi": {b: sum(p.get(b) == "H" for p in var) for b in BOYUT if any(b in p for p in var)},
                "en_agir_hata": dict(Counter(p.get("En ağır hata") for p in var if p["Anlam (0-2)"] < 2)),
                "sadelik": o("Sadelik (1-5)", var), "akicilik": o("Akıcılık (1-5)", var)}
        kv = [p for p in k if p]
        if kv:
            S[s]["kritik"] = {"dogru_2": sum(p["Doğruluk (0-2)"] == 2 for p in kv), "tam_2": sum(p["Tamlık (0-2)"] == 2 for p in kv), "ikisi_de_2": sum(p["Doğruluk (0-2)"] == 2 == p["Tamlık (0-2)"] for p in kv), "payda": len(e), "uydurma": sum(p["Uydurma var mı"] == "E" for p in kv)}
    a = list(K); S["eslestirilmis"] = {f"{x} - {y}": mcnemar(K[x], K[y]) for i, x in enumerate(a) for y in a[:i]}
    return S

def kappa(a, b, agirlik=False):
    d = sorted(set(a) | set(b)); n = len(a); w = lambda x, y: ((x - y) ** 2 if agirlik else x != y)
    g = sum(w(x, y) for x, y in zip(a, b)) / n; A, C = Counter(a), Counter(b)
    c = sum(A[x] * C[y] * w(x, y) for x in d for y in d) / n ** 2
    return round(1 - g / c, 3) if c else None

def main(yollar):
    E = json.loads(ANAHTAR.read_text(encoding="utf-8"))["eslesme"]; D = [dosya_oku(y) for y in yollar]; C = {"degerlendiriciler": []}
    for d in D:
        C["degerlendiriciler"].append({"kim": d["kim"], "tur": d["tur"], "insan": d["tur"] in ("İnsan", "Hukukçu"), "sonuc": ozet(d["puan"], E)})
    if len(D) == 2:
        a, b = D[0]["puan"], D[1]["puan"]; m = sorted(k for k in a if k[0] == "M"); f = lambda k, x: x[k]["Anlam (0-2)"]
        C["uyum"] = {"insan_insan": all(x["insan"] for x in C["degerlendiriciler"]), "anlam_agirlikli_kappa": kappa([f(k, a) for k in m], [f(k, b) for k in m], True),
                     "boyut_kappa": {q: kappa([a[k][q] for k in m], [b[k][q] for k in m]) for q in BOYUT}, "uzlasma_gereken": [k for k in m if f(k, a) != f(k, b)]}
    p = B / "puanlama_sonucu.json"; p.write_text(json.dumps(C, ensure_ascii=False, indent=2), encoding="utf-8"); print(json.dumps(C, ensure_ascii=False, indent=1)); print(p)

if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) in (2, 3) else sys.exit(__doc__)
