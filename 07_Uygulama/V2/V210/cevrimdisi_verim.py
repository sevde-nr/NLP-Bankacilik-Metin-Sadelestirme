"""Deney D ve E'nin uretim gerektirmeyen kismi: V2.9 GPU kayitlarindan."""
import json, sys
from collections import Counter
from math import comb
from pathlib import Path
B = Path(__file__).resolve().parent; sys.path[:0] = [str(B.parent / "V29/deneyler")]
import ortak as o
G = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((o.V29 / "sonuclar/gpu_val").glob("*.json"))]
sn = lambda a: a.get("sure_sn") or 0
Y = [g for g in G if len(g["adaylar"]) > 1]; ek = sum(sn(a) for g in Y for a in g["adaylar"][1:]); e2 = [a for g in Y for a in g["adaylar"] if a["yontem"] == "YEDEK"]
top = sum(g["sure_sn"] for g in G)
C = {"D_yedeksiz": {"E2_deneme": len(e2), "E2_gecen": sum(g["sonuc"]["yontem"] == "YEDEK" for g in G), "E2_gecis_ust_sinir_%95_tek_yon": round(1 - .05 ** (1 / len(e2)), 2),
     "degisen_nihai_cikti": sum(g["sonuc"]["yontem"] == "YEDEK" for g in G), "kazanc_sn": round(sum(map(sn, e2))), "yeniden_uretim_payi": round(sum(map(sn, e2)) / ek, 2), "toplam_sure_payi": round(sum(map(sn, e2)) / top, 2)}}
# Metin once uretiliyor: metin KALDI ise kritik bolumu uretmeden durulabilir.
kayip = erken = 0
for g in Y:
    for a, r in zip(g["adaylar"], g["sonuc"]["aday_raporlari"]):
        if r["teknik_durum"] == "KALDI" and a["yontem"] != "YEDEK":
            k = a["ham"].find('"kritik_bilgiler"')
            if k > 0:
                kayip += 1; erken += sn(a) * (1 - k / len(a["ham"]))
C["E_erken_durdurma"] = {"metni_kalan_aday": kayip, "kazanilabilir_sn_yaklasik": round(erken), "varsayim": "sure karakter payiyla orantili; dogrulama suresi haric"}
tav = [(g["id"], a["yontem"], a["token_sayisi"], round(sn(a))) for g in G for a in g["adaylar"] if a.get("kesildi")]
C["tavana_varan"] = tav
C["yeniden_uretim_nedene_gore"] = {n: v for n, v in Counter((x.split("/")[0] if not x.startswith("taraf") else x, g["sonuc"]["teknik_durum"] != "KALDI") for g in Y for x in g["sonuc"]["aday_raporlari"][0]["red_nedenleri"]).items()}
C["yeniden_uretim_nedene_gore"] = {f"{a}/{'gecti' if b else 'kaldi'}": n for (a, b), n in C["yeniden_uretim_nedene_gore"].items()}
p = lambda k, l: round(min(1, 2 * sum(comb(k + l, i) for i in range(min(k, l) + 1)) / 2 ** (k + l)), 3)
C["mcnemar_p"] = {f"+{k}/-{l}": p(k, l) for k, l in ((6, 0), (8, 1), (10, 2), (12, 3), (12, 4), (14, 5))}
(B / "sonuclar/cevrimdisi_verim.json").write_text(json.dumps(C, ensure_ascii=False, indent=2), encoding="utf-8"); print(json.dumps(C, ensure_ascii=False, indent=1))
