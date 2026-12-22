"""BERTScore (yerel uyarlama): tanim standart (belirtec eslestirme, IDF yok, olcekleme yok); kodlayici projedeki mDeBERTa-v3 NLI modeli, 10. katman.

V1 kayitlarindaki BERTScore bert-base-multilingual-cased ile hesaplanmisti; degerler BIRBIRIYLE KARSILASTIRILMAZ.
Cikti yoksa kayit 0 sayilir ("tum"); yalniz sunulanlarin ortalamasi ayri verilir. Yeni model indirilmez.
"""
import statistics as st, sys
import torch
import rapor_metrikleri as r
from transformers import AutoModel, AutoTokenizer
AD, KATMAN = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli", 10
tok = AutoTokenizer.from_pretrained(AD, local_files_only=True); mdl = AutoModel.from_pretrained(AD, local_files_only=True).eval().float(); _C, kesik = {}, set()


def gom(m):
    if m not in _C:
        n = len(tok(m)["input_ids"]); kesik.add(m) if n > 512 else None
        with torch.inference_mode(): h = mdl(**tok(m, return_tensors="pt", truncation=True, max_length=512), output_hidden_states=True).hidden_states[KATMAN][0, 1:-1]
        _C[m] = torch.nn.functional.normalize(h, dim=-1)
    return _C[m]


def skor(a, b):
    if not a: return None
    s = gom(a) @ gom(b).T; p, q = s.max(1).values.mean().item(), s.max(0).values.mean().item(); return 2 * p * q / (p + q)


def toplu(ids, D, sis):
    x = [skor(sis[i][0], D[i]["sade"]) for i in ids]; v = [a for a in x if a is not None]
    return {"n": len(ids), "tum": sum(v) / len(x), "sunulan": st.mean(v), "sunulan_n": len(v)}


def main(bolum):
    g, nm = r.g, r.nm; f = r.CIK / "ham/bertscore.json"; C = r.oku(f) if f.exists() else {"model": AD, "katman": KATMAN}; ham = lambda m: r.ayristir(m) or (None, None)
    if bolum == "val":
        nm.val(); S = g.SISTEM; C["val"] = {**{s: toplu(g.IDS, g.D, S[s]) for s in ("E3_ham", "V2.8", "Nihai")}, "kaynak_kopyasi": toplu(g.IDS, g.D, {i: (g.D[i]["orijinal"], {}) for i in g.IDS})}
    elif bolum == "pilot":
        nm.val(); h = g.o.pilot(); ids = sorted(map(int, g.o.kararlar())); S = {m: {i: ham(h[m][i]["ham"]) for i in ids} for m in g.o.MODELLER}
        for v in ("26", "27", "28"): S[f"V2.{v[1]}"] = {x["id"]: g.tas(x["sonuc"]["inceleme_taslagi"]) for x in r.oku(g.o.E3 / f"hibrit_v{v}_pilot/sonuc.json")}
        S["Nihai"] = {i: g.SISTEM["Nihai"][i] for i in ids}; C["pilot"] = {s: toplu(ids, g.D, d) for s, d in S.items()}
    else:
        C["test"] = {}
        for s, x in r.oku(r.V2 / "olcum_v28/nihai_degerlendirme/sonuc.json").items():
            D = {k["id"]: {"sade": k["referans_sade"]} for k in x}; C["test"][s] = toplu(sorted(D), D, {k["id"]: g.tas(k["cikti"]) if s == "C_HIBRIT_V28" else ham(k["ham_model"]) for k in x})
    C.setdefault("512_belirtece_kesilen", {})[bolum] = len(kesik); r.yaz("bertscore.json", C); print(bolum, C[bolum], len(kesik))


if __name__ == "__main__": main(sys.argv[1])
