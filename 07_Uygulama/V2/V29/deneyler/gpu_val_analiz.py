"""50 val kaydi: E3 ham, V2.8, V2.9 ve ablasyon. Uretim yapmaz, test.jsonl acmaz.
EASSE_YOLU verilirse SARI, EASSE kaynak koduyla karsilastirilir."""
import json, os, random, re, statistics as st
from collections import Counter
from difflib import SequenceMatcher
import ortak as o
import metrikler_v29 as y
o.sys.path.insert(0, str(o.VERI)); import metrikler as v1
from bozuk_uretim_v29 import ayristir

D = {r["id"]: r for r in o.oku("val")}; IDS = sorted(D)
G = {i: json.loads((o.V29 / f"sonuclar/gpu_val/{i}.json").read_text(encoding="utf-8")) for i in IDS}
V28 = {i: json.loads((o.V29 / f"sonuclar/gpu_val_v28/{i}.json").read_text(encoding="utf-8")) for i in IDS}
ham = lambda a: ayristir(a["ham"]) or (None, None)
tas = lambda c: (c["sadelestirilmis_metin"], c["kritik_bilgiler"]) if c else (None, None)

def yalniz_e3(i):
    s = G[i]["sonuc"]
    return tas(s["inceleme_taslagi"]) if s["yontem"] == "E3" else (None, None)

SISTEM = {"E3_ham": {i: ham(G[i]["adaylar"][0]) for i in IDS},
          "V2.8": {i: tas(V28[i]["cikti"]) for i in IDS},
          "V2.9_yeniden_uretimsiz": {i: yalniz_e3(i) for i in IDS},
          "V2.9": {i: tas(G[i]["sonuc"]["inceleme_taslagi"]) for i in IDS}}

def sari(ids, s):
    return y.sari_derlem([D[i]["orijinal"] for i in ids], [SISTEM[s][i][0] for i in ids], [D[i]["sade"] for i in ids])["SARI"]

_V = {}
def _vektor(i, s):
    """Kaydin n-gram sayimlari; derlem SARI bunlarin toplamindan hesaplanir."""
    if (i, s) not in _V:
        S0, C0, R0 = (y._tok(x or "") for x in (D[i]["orijinal"], SISTEM[s][i][0], D[i]["sade"])); v = []
        for n in range(1, 5):
            S, C, R = y._ng(S0, n), y._ng(C0, n), y._ng(R0, n); e, ea = set(C) - set(S), set(R) - set(S)
            v += [len(e & ea), len(e), len(ea), sum((S & C & R).values()), sum((S & C).values()), sum((S & R).values()),
                  sum(((S - C) & (S - R)).values()), sum((S - C).values()), sum((S - R).values())]
        _V[(i, s)] = v
    return _V[(i, s)]

def sari_hizli(ids, s):
    t = [sum(x) for x in zip(*(_vektor(i, s) for i in ids))]
    return 25 * sum(y._f1(*t[j:j + 3]) for j in range(0, 36, 3)) / 3

def etiket(ids, s):
    return v1.etiket_skorlari([SISTEM[s][i][1] for i in ids], [D[i]["kritik"] for i in ids])

def main():
    C = {"n": 50}
    for s, d in SISTEM.items():
        t = [d[i][0] for i in IDS]; k = [D[i]["orijinal"] for i in IDS]; e = etiket(IDS, s)
        a = y.toplu(k, t, [D[i]["sade"] for i in IDS]); var = [i for i in IDS if d[i][0]]
        ko = y.toplu(*[[f(i) for i in var] for f in (lambda i: D[i]["orijinal"], lambda i: d[i][0], lambda i: D[i]["sade"])])
        ben = [SequenceMatcher(None, D[i]["orijinal"].split(), d[i][0].split(), autojunk=False).ratio() for i in var]
        C[s] = {**a, "baslik_F1": e["baslik_F1"], "madde_chrF": e["madde_chrF"], "baslik_F1_detay": e["baslik_F1_detay"],
                "V1_SARI": st.mean(v1.sari(D[i]["orijinal"], d[i][0] or "", D[i]["sade"]) for i in IDS),
                "kosullu": {"n": len(var), "SARI": ko["SARI"], "KBKO_mikro": ko["KBKO_mikro"], **{q: etiket(var, s)[q] for q in ("baslik_F1", "madde_chrF")}},
                "benzerlik_medyan": st.median(ben), "neredeyse_kopya_0.95": sum(b >= .95 for b in ben),
                "atesman": st.mean(v1.atesman(d[i][0]) for i in var)}
    C["temel_cizgi"] = {"kaynak_kopyasi_SARI": y.sari_derlem([D[i]["orijinal"] for i in IDS], [D[i]["orijinal"] for i in IDS], [D[i]["sade"] for i in IDS])["SARI"],
        "tum_basliklar_F1": v1.etiket_skorlari([{c: ["x"] for c in v1.KATEGORILER}] * 50, [D[i]["kritik"] for i in IDS])["baslik_F1"],
        "atesman_kaynak": st.mean(v1.atesman(D[i]["orijinal"]) for i in IDS), "atesman_referans": st.mean(v1.atesman(D[i]["sade"]) for i in IDS)}
    assert all(abs(sari_hizli(IDS, s) - sari(IDS, s)) < 1e-9 for s in SISTEM)
    # Eslestirilmis bootstrap (kayit duzeyi)
    R = random.Random(0); B = {}
    orn = [R.choices(IDS, k=50) for _ in range(2000)]
    for a, b in (("V2.9", "E3_ham"), ("V2.9", "V2.9_yeniden_uretimsiz"), ("V2.9", "V2.8")):
        for ad, f in (("SARI", sari_hizli), ("chrF", lambda x, s: etiket(x, s)["madde_chrF"])):
            if ad == "chrF":
                tek = {s: {i: v1.etiket_skorlari([SISTEM[s][i][1]], [D[i]["kritik"]])["madde_chrF"] * sum(map(len, D[i]["kritik"].values())) for i in IDS} for s in (a, b)}
                ag = {i: sum(map(len, D[i]["kritik"].values())) for i in IDS}
                f = lambda x, s: sum(tek[s][i] for i in x) / sum(ag[i] for i in x)
            f0 = sorted(f(x, a) - f(x, b) for x in orn)
            B[f"{a} - {b} {ad}"] = [round(f(IDS, a) - f(IDS, b), 3), round(f0[50], 3), round(f0[1949], 3)]
    C["bootstrap_fark_%95"] = B
    # Yeniden uretim
    Y = []
    for i in IDS:
        g = G[i]
        if len(g["adaylar"]) > 1:
            Y.append({"id": i, "secilen": g["sonuc"]["yontem"], "adimlar": [{"ad": a["yontem"], "durum": r["teknik_durum"], "red": r["red_nedenleri"], "sn": a.get("sure_sn"), "token": a.get("token_sayisi")} for a, r in zip(g["adaylar"], g["sonuc"]["aday_raporlari"])]})
    C["yeniden_uretim"] = {"tetiklenen": len(Y), "adim_basari": {ad: [sum(x["ad"] == ad and x["durum"] != "KALDI" for k in Y for x in k["adimlar"]), sum(x["ad"] == ad for k in Y for x in k["adimlar"])] for ad in ("E3_IPUCU", "E3_ORNEK_1", "E3_ORNEK_2", "YEDEK")},
        "ek_sure_sn": round(sum(x["sn"] for k in Y for x in k["adimlar"][1:]), 1), "ilk_uretim_sn": round(sum(G[i]["adaylar"][0].get("sure_sn") or 0 for i in IDS), 1), "kayitlar": Y}
    ilk = [G[i]["sonuc"]["aday_raporlari"][0] for i in IDS]
    C["hata_dagilimi_E3_ilk"] = {"teknik": Counter(r["teknik_durum"] for r in ilk), "red": Counter(n for r in ilk for n in set(r["red_nedenleri"])), "uyari": Counter(n for r in ilk for n in set(r["uyarilar"])), "denetlenmeyen": Counter(n for r in ilk for n in r["denetlenmeyen"])}
    at = [x for i in IDS for x in G[i]["sonuc"]["kritik_izi"]["atilan"]]; ky = [x for i in IDS if G[i]["sonuc"]["inceleme_taslagi"] for x in G[i]["sonuc"]["kritik_izi"]["kaynaklar"]]
    C["kritik"] = {"atilan": len(at), "neden": Counter(n for x in at for n in x["neden"]), "koken": Counter(x["koken"] for x in ky)}
    C["V2.8_neden"] = Counter(v["neden"] for v in V28.values()); C["V2.8_kaynak"] = Counter(v["kaynak"] for v in V28.values())
    if os.environ.get("EASSE_YOLU"):
        o.sys.path.insert(0, os.environ["EASSE_YOLU"]); from easse.sari import get_corpus_sari_operation_scores as es
        from sayi_normalizasyonu import tr_lower
        T = lambda s: " ".join(re.findall(r"\w+|[^\w\s]", tr_lower(s or ""))); E = {}
        for s, d in SISTEM.items():
            k, t, r = [D[i]["orijinal"] for i in IDS], [d[i][0] or "" for i in IDS], [D[i]["sade"] for i in IDS]
            b = y.sari_derlem(k, t, r); x = es([*map(T, k)], [*map(T, t)], [[*map(T, r)]], lowercase=False, tokenizer="none"); z = es(k, t, [r])
            E[s] = {"V2.9": b["SARI"], "EASSE_ayni_token": sum(x) / 3, "en_buyuk_bilesen_farki": max(abs(p - q) for p, q in zip((b["ekleme"], b["koruma"], b["silme"]), x)), "EASSE_varsayilan_13a": sum(z) / 3}
        C["SARI_EASSE"] = E
    o.yaz("gpu_val_analiz.json", C)
    return C

if __name__ == "__main__":
    f = lambda x: round(x, 3) if isinstance(x, float) else {k: f(v) for k, v in x.items()} if isinstance(x, dict) else [f(v) for v in x] if isinstance(x, list) else x
    for k, v in main().items():
        if k == "yeniden_uretim": v = {a: b for a, b in v.items() if a != "kayitlar"}
        print(k, f(v))
