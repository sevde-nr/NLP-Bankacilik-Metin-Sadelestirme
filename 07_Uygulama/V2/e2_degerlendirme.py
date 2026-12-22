"""E2: uc adaptor, iki val surumu, ortak pilot. Egitim ve test yok."""

import argparse
import difflib
import hashlib
import json
import re
import secrets
import statistics
import sys

from argparse import Namespace
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE.parent))

import gelistirme_pilotu_v25 as g  # noqa: E402

KOK = BASE.parent.parent
E1 = (KOK / "05_Nihai_Sonuclar" / "E1_qlora_3b_20261218_144624"
      / "adapter_e1_qlora")
MEVCUT = (KOK / "05_Nihai_Sonuclar" / "nlp_sonuclar_tum (1)" / "sonuclar_3b"
          / "adapter_tam")
SHA = {  # 2026-12-18'de dogrulandi
    "e1": "36f0fbdc9db33f09300e462c66a59cc8a03c4f0173dfd8a5d5ac39f27b95bb8d",
    "mevcut": "00ba1675243d6a1966b322bf54f17259269ea4dacd560e54bc9f22b200b330d6",
}
E2 = KOK / "05_Nihai_Sonuclar/E2_qlora_3b_20261219_165258/adapter_e2_qlora"
VERI2 = KOK / "10_Veri_Surumleri/E2_FINAL"
SHA["e2"] = "1e9354fb102b46a28280641513d04b84a7f88a3a4bc8256107e28dfc7e9b2d15"
MODELLER = {"mevcut": MEVCUT, "e1": E1, "e2": E2}
CIKTI = g.CIKTI / "e2"
ESKI_KAYIP = g.CIKTI / "kayip_karsilastirma.json"
ESKI_MEVCUT_URETIM = (g.CIKTI
                      / "uretim_pilot_nf4_fp16_ceza-1.05_istem-egitim_fs0_bs4.jsonl")
ESKI_KOR = g.CIKTI / "elle_inceleme_pilot_kor.json"
# Onceki pilotun temel ayariyla birebir ayni (NF4, FP16, ceza 1,05, few-shot yok).
AYAR = dict(kume="pilot", quant="nf4", hesap="fp16", ceza=[1.05], toplu=4,
            istem="egitim", fewshot=0)
KARAR_DISI = {303}   # pilottan once belirlendi (taramadaki 26 ve 75'e yakin)
ESIK = 11            # pilottan once sabitlendi: 15 kayittan en az 11 K
OKUMA = CIKTI / "e2_kor_okuma.md"
KARARLAR = CIKTI / "e2_kor_kararlar.json"
ANAHTAR = CIKTI / "e2_kor_anahtar.json"   # okuma bitmeden ACILMAZ


def sha(yol):
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def adaptor_sec(ad):
    """Adaptor dosyasini dogrular, yolu yalnizca bu surecte yonlendirir."""
    import uretim_motoru_v2 as u
    yol = MODELLER[ad]
    h = sha(yol / "adapter_model.safetensors")
    if h != SHA[ad]:
        raise SystemExit(f"{ad}: adaptor SHA-256 beklenenden farkli: {h}")
    u.v1.ADAPTER = yol
    print(f"adaptor: {ad} -> {yol}", flush=True)
    return u


def dogrula():
    for ad, yol in MODELLER.items():
        assert sha(yol / "adapter_model.safetensors") == SHA[ad], ad
        print(ad, "SHA OK")
    for yol, bilgi_ad, veri in [(E1, "E1_BILGI.json", g.VERI), (E2, "E2_BILGI.json", VERI2)]:
        bilgi = json.loads((yol / bilgi_ad).read_text(encoding="utf-8"))
        for ad, h in bilgi["veri_sha256"].items():
            assert sha(veri / ad) == h, ad
            print(bilgi_ad, ad, "SHA OK")
    val1, val2 = g.oku("val"), satirlar(VERI2 / "val.jsonl")
    assert len(val1) == len(val2) == 50
    assert {r["id"]: r["orijinal"] for r in val1} == {r["id"]: r["orijinal"] for r in val2}
    k = json.loads(g.KUME.read_text(encoding="utf-8"))
    assert len(k["pilot"]) == 16 and len(set(k["pilot"]) - KARAR_DISI) == 15
    print("VAL: 50/50 | PILOT: 15 | DOGRULAMA OK")


def kayip(ad):
    import time
    import torch
    u = adaptor_sec(ad)
    m = u.motor_yukle(quantization="nf4", hesap_tipi="fp16")
    rapor = {"adaptor": ad}
    for etiket, val in [("v1", g.oku("val")), ("v2", satirlar(VERI2 / "val.jsonl"))]:
        torch.cuda.reset_peak_memory_stats()
        t = time.perf_counter()
        o = g.kayip_olc(m.model, m.tok, val)
        o["sure_sn"] = round(time.perf_counter() - t, 1)
        o["gpu_peak_gb"] = round(torch.cuda.max_memory_allocated() / 1024**3, 3)
        rapor[etiket] = {"idler": [r["id"] for r in val], "nf4_fp16": o}
        print(ad, etiket, "LOSS:", o["val_loss"], flush=True)
    CIKTI.mkdir(parents=True, exist_ok=True)
    g.yaz(CIKTI / f"kayip_{ad}.json", rapor)


def eski_uretimleri_al():
    import shutil
    CIKTI.mkdir(parents=True, exist_ok=True)
    for ad in ("e1", "mevcut"):
        yollar = list((CIKTI.parent / "e1").glob(f"uretim_pilot_{ad}_*.jsonl"))
        assert len(yollar) == 1, ad
        p = yollar[0]
        hedef = CIKTI / p.name
        if hedef.exists():
            assert sha(hedef) == sha(p), hedef
        else:
            shutil.copy2(p, hedef)
        print(ad, "ESKI URETIM KOPYALANDI", sha(hedef))


def uret(ad):
    adaptor_sec(ad)
    CIKTI.mkdir(parents=True, exist_ok=True)
    g.CIKTI = CIKTI
    asil = g.ayar_adi
    g.ayar_adi = lambda a, c: asil(a, c).replace(f"{a.kume}_", f"{a.kume}_{ad}_", 1)
    g.uret(Namespace(**AYAR))
    if ad == "mevcut" and ESKI_MEVCUT_URETIM.exists():
        yeni = uretim_oku(ad)
        eski = {s["id"]: s["ham"] for s in satirlar(ESKI_MEVCUT_URETIM)}
        ayni = sum(yeni[i]["ham"] == eski.get(i) for i in yeni)
        print(f"belirlenimcilik: onceki temel ciktiyla birebir ayni {ayni}/{len(yeni)}")


def satirlar(yol):
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s]


def uretim_oku(ad):
    yol = list(CIKTI.glob(f"uretim_pilot_{ad}_*.jsonl"))
    if len(yol) != 1:
        raise SystemExit(f"{ad}: {len(yol)} uretim dosyasi bulundu, 1 bekleniyordu")
    return {s["id"]: s for s in satirlar(yol[0])}


def degerlendir():
    g.CIKTI = CIKTI
    g.degerlendir(Namespace(kume="pilot", nli=True))   # onceki pilotla ayni


def ayristir(ham):
    from metrikler import cikti_ayristir
    return cikti_ayristir(ham)


def kor():
    if KARARLAR.exists() or ANAHTAR.exists():
        raise SystemExit("Korleme dosyalari zaten var; yeniden karistirilmaz.")
    u = {ad: uretim_oku(ad) for ad in ("e1", "mevcut", "e2")}
    k = json.loads(g.KUME.read_text(encoding="utf-8"))
    val = {r["id"]: r for r in g.oku("val")}
    idler = [i for i in k["pilot"] if i not in KARAR_DISI]
    for ad in u:
        eksik = set(idler) - set(u[ad])
        if eksik:
            raise SystemExit(f"{ad}: eksik uretim {sorted(eksik)}")
    rng = secrets.SystemRandom()
    rng.shuffle(idler)
    anahtar, md = {}, ["# E2 körlemeli okuma", "",
                       "Her kayıtta A, B ve C üç farklı modelin çıktısıdır; sıra kayıttan kayda rastgeledir.",
                       "Karar yalnızca kaynağa göre verilir: K = anlam korundu, H = hatalı (anlam, taraf, kip, "
                       "sayı, koşul, istisna veya olumsuzluk değişmiş/eksik ya da kaynakta olmayan bilgi), "
                       "Y = çıktı yok veya okunamaz.",
                       "Kararlar `e2_kor_kararlar.json` dosyasına yazılır. `e2_kor_anahtar.json` okuma bitene kadar açılmaz.", ""]
    for no, i in enumerate(idler, 1):
        sira = list(MODELLER)
        rng.shuffle(sira)
        anahtar[str(i)] = dict(zip("ABC", sira))
        md += [f"## {no}. kayıt (id {i})", "", "**Kaynak:**", "", val[i]["orijinal"], ""]
        for harf, ad in zip("ABC", sira):
            sade, kritik = ayristir(u[ad][i]["ham"])
            md += [f"**{harf}:**", ""]
            if sade is None:
                md += ["(ayrıştırılamadı; ham çıktı)", "", "```", u[ad][i]["ham"], "```", ""]
                continue
            md += [sade, ""]
            for baslik, maddeler in (kritik or {}).items():
                if isinstance(maddeler, list) and maddeler:
                    md.append(f"- {baslik}: " + " | ".join(map(str, maddeler)))
            md.append("")
    CIKTI.mkdir(parents=True, exist_ok=True)
    OKUMA.write_text("\n".join(md), encoding="utf-8")
    ANAHTAR.write_text(json.dumps({"okuma_sha256": sha(OKUMA), "anahtar": anahtar},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
    KARARLAR.write_text(json.dumps({
        "yontem": "Korlemeli okuma; anahtar ve metrikler gorulmeden. K/H/Y.",
        "okuyucu": "", "kararlar": {str(i): {"A": "", "B": "", "C": ""} for i in idler},
        "notlar": {str(i): "" for i in idler}}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print("OKUMA:", OKUMA, "\nKARARLAR:", KARARLAR, "\n(anahtar dosyasını açmayın)")


def benzerlik(a, b):
    from sayi_normalizasyonu import tr_lower
    w = lambda t: re.findall(r"\w+", tr_lower(t or ""))
    return difflib.SequenceMatcher(None, w(a), w(b)).ratio()


def ac():
    kd = json.loads(KARARLAR.read_text(encoding="utf-8"))
    karar = kd["kararlar"]
    hatali = [(i, h, v) for i, x in karar.items() for h, v in x.items()
              if v not in ("K", "H", "Y")]
    if hatali:
        raise SystemExit(f"Eksik veya geçersiz karar: {hatali[:5]} (toplam {len(hatali)})")
    an = json.loads(ANAHTAR.read_text(encoding="utf-8"))
    if an["okuma_sha256"] != sha(OKUMA):
        raise SystemExit("Okuma dosyası anahtar oluşturulduktan sonra değişmiş.")
    anahtar = an["anahtar"]
    if set(anahtar) != set(karar):
        raise SystemExit("Karar ve anahtar kayıtları farklı.")
    val = {r["id"]: r for r in g.oku("val")}
    u = {ad: uretim_oku(ad) for ad in ("e1", "mevcut", "e2")}
    model = {ad: {} for ad in u}
    for i, x in karar.items():
        for harf, ad in anahtar[i].items():
            model[ad][int(i)] = x[harf]
    dogr = sorted(CIKTI.glob("degerlendirme_pilot*.json"))
    dk = {}
    if dogr:
        d = json.loads(dogr[-1].read_text(encoding="utf-8"))
        for ad in u:
            ad_ayar = next((k for k in d if f"pilot_{ad}_" in k), None)
            if ad_ayar:
                dk[ad] = {x["id"]: x["karar"] for x in d[ad_ayar]["detay"]}
    n = len(karar)
    ozet = {}
    for ad, kk in model.items():
        sade = {i: ayristir(u[ad][i]["ham"])[0] for i in kk}
        k_say = sum(v == "K" for v in kk.values())
        ozet[ad] = {
            "anlam_korunan": f"{k_say}/{n}", "K": k_say,
            "H": sum(v == "H" for v in kk.values()),
            "Y": sum(v == "Y" for v in kk.values()),
            "olcut_11_15": k_say >= ESIK,
            "anlam_korunan_ve_sadelesen_ikincil": sum(
                v == "K" and sade[i] and benzerlik(val[i]["orijinal"], sade[i]) < 0.95
                for i, v in kk.items()),
            "dogrulama_kararlari_15": (
                {k: sum(1 for i in kk if dk[ad].get(i) == k)
                 for k in ("ONAY", "INCELEME", "RED")} if ad in dk else None),
            "K_iken_RED": (sum(1 for i, v in kk.items() if v == "K" and dk[ad].get(i) == "RED")
                           if ad in dk else None),
            "H_iken_ONAY": (sum(1 for i, v in kk.items() if v == "H" and dk[ad].get(i) == "ONAY")
                            if ad in dk else None),
        }
    rapor = {
        "olcut": f"Anlam korunan >= {ESIK}/{n}",
        "ozet": ozet,
        "kayit_kararlari": {str(i): {ad: model[ad][i] for ad in model} for i in sorted(model["e2"])},
        "okuyucu": kd.get("okuyucu"), "notlar": kd.get("notlar"),
        "sinirlar": ["Pilot gelistirme verisidir; bagimsiz test degildir.",
                     "n=15; tek okuyucu; hukukcu incelemesi degildir.",
                     "Mevcut ve E1 onceki uretimleri yeniden kullanildi."]
    }
    print(json.dumps({k: v for k, v in rapor.items()
                      if k not in ("kayit_kararlari", "notlar")}, ensure_ascii=False, indent=1))
    g.yaz(CIKTI / "e2_karsilastirma.json", rapor)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="komut", required=True)
    s.add_parser("dogrula")
    s.add_parser("eski_uretimleri_al")
    for ad in ("kayip", "uret"):
        x = s.add_parser(ad)
        x.add_argument("--adaptor", choices=list(MODELLER), required=True)
    for ad in ("degerlendir", "kor", "ac"):
        s.add_parser(ad)
    a = p.parse_args()
    if a.komut == "dogrula":
        dogrula()
    elif a.komut == "eski_uretimleri_al":
        eski_uretimleri_al()
    elif a.komut == "kayip":
        kayip(a.adaptor)
    elif a.komut == "uret":
        uret(a.adaptor)
    else:
        {"degerlendir": degerlendir, "kor": kor, "ac": ac}[a.komut]()


if __name__ == "__main__":
    main()
