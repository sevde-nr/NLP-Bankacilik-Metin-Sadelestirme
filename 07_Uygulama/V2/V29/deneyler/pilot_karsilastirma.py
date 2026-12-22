"""15 val pilot kaydi: onceki surumler ve V2.9. Yeni uretim yapmaz."""
import json, ortak as o
from collections import Counter
from hibrit_v29 import hibrit_karar, aday_degerlendir, KALDI
import metrikler_v29 as y
o.sys.path.insert(0, str(o.VERI)); import metrikler as v1
from yeniden_uretim_v29 import aday_topla

D = {r["id"]: r for r in o.oku("val")}; K = o.kararlar(); P = o.pilot(); IDS = sorted(map(int, K))
js = lambda p: json.loads((o.E3 / p).read_text(encoding="utf-8-sig"))
coklu = js("coklu_aday_v1/sonuc.json")["records"]
S = {}
for m in o.MODELLER:
    S["ham_" + m] = {i: v1.cikti_ayristir(P[m][i]["ham"]) for i in IDS}
for v in ("v26", "v27", "v28"):
    S["hibrit_" + v] = {}
    for r in js(f"hibrit_{v}_pilot/sonuc.json"):
        c = r["sonuc"].get("cikti") or r["sonuc"].get("inceleme_taslagi")
        S["hibrit_" + v][r["id"]] = (c["sadelestirilmis_metin"], c["kritik_bilgiler"]) if c else (None, None)

def yedek(kaynak, adim):
    i = next(i for i in IDS if D[i]["orijinal"] == kaynak)
    if adim["ad"] == "YEDEK": return {"ham": P["e2"][i]["ham"], "kesildi": P["e2"][i]["kesildi"]}
    raise RuntimeError("GPU gerekli")
def coklu_uret(i): return [{"yontem": "E3" if n == 0 else f"E3_ORNEK_{n}", "ham": c["ham"], "kesildi": c["kesildi"]} for n, c in enumerate(coklu[str(i)]["candidates"])] if str(i) in coklu else [{"yontem": "E3", "ham": P["e3"][i]["ham"]}]
T = {}
for ad, f in {"v29_yalniz_e3": lambda i: [{"yontem": "E3", "ham": P["e3"][i]["ham"], "kesildi": P["e3"][i]["kesildi"]}],
              "v29_e3_yedek": lambda i: aday_topla(D[i]["orijinal"], yedek, ilk=P["e3"][i]),
              "v29_coklu_aday": coklu_uret}.items():
    T[ad] = {i: hibrit_karar(D[i]["orijinal"], f(i)) for i in IDS}
    S[ad] = {i: ((r["inceleme_taslagi"]["sadelestirilmis_metin"], r["inceleme_taslagi"]["kritik_bilgiler"]) if r["inceleme_taslagi"] else (None, None)) for i, r in T[ad].items()}

metin_etiket = {}
for m in o.MODELLER:
    for i in IDS:
        t = v1.cikti_ayristir(P[m][i]["ham"])[0]
        if t: metin_etiket[(i, t)] = K[str(i)][m]
C = {}
for ad, s in S.items():
    k = [D[i]["orijinal"] for i in IDS]; t = [s[i][0] for i in IDS]; r = [D[i]["sade"] for i in IDS]
    a = y.toplu(k, t, r); e = v1.etiket_skorlari([s[i][1] for i in IDS], [D[i]["kritik"] for i in IDS])
    insan = Counter(metin_etiket.get((i, s[i][0]), "etiketsiz" if s[i][0] else "yok") for i in IDS)
    C[ad] = {**{q: round(w, 3) if isinstance(w, float) else w for q, w in a.items()}, "baslik_F1": round(e["baslik_F1"], 3), "madde_chrF": round(e["madde_chrF"], 3), "insan_etiketi": dict(insan)}
    if ad in T:
        C[ad]["teknik_durum"] = dict(Counter(x["teknik_durum"] for x in T[ad].values())); C[ad]["yontem"] = dict(Counter(x["yontem"] for x in T[ad].values()))
# Metin denetiminin ayirt ediciligi: 60 etiketli cikti
g = Counter(); d = []
for m in o.MODELLER:
    for i in IDS:
        x = aday_degerlendir(D[i]["orijinal"], {"yontem": m, "ham": P[m][i]["ham"], "kesildi": P[m][i]["kesildi"]})
        g[(K[str(i)][m], x["teknik_durum"])] += 1; d.append((m, i, K[str(i)][m], x["teknik_durum"], x["red_nedenleri"]))
C["denetim_ayirimi_60"] = {f"{a}/{b}": n for (a, b), n in sorted(g.items())}
C["denetim_detay"] = d
o.yaz("pilot_karsilastirma.json", C); o.yaz("pilot_v29_kararlar.json", {a: {str(i): r for i, r in x.items()} for a, x in T.items()})
for a, b in C.items():
    if a != "denetim_detay": print(a, b)
for x in d:
    if x[3] == KALDI: print(x)
for a in T: print(a, {i: (r["yontem"], r["teknik_durum"], [z for z in r["insan_incelemesi"]["nedenler"][2:]]) for i, r in T[a].items()})
