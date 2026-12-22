"""V2.5 gelistirme deneyleri. Nihai test kumesi (test.jsonl) hic acilmaz.

kume         Tarama (8) ve pilot (16) kumelerini val'den, few-shot
             orneklerini train'den secer. GPU gerekmez.
hiz          Kisa hiz ve donanim teshisi (GPU).
uzun         Uzun train metinlerinde batch 1 ve 4 hizi (GPU, kalite olcmez).
kayip        Egitim logundaki val loss'un yerel modelle karsilastirilmasi
             (GPU, uretim yapmaz).
uret         Secilen ayarla deterministik uretim (GPU). Kaldigi yerden surer.
             --ceza birden cok deger alir; model bir kez yuklenir.
degerlendir  Uretilmis ciktilarin olcumu. --nli verilirse NLI (CPU) calisir.
"""

import argparse
import json
import statistics
import subprocess
import sys
import threading
import time

from collections import Counter
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
KOK = BASE.parent.parent
VERI = KOK / "01_Orijinal_Proje" / "nlp_proje_v2" / "nlp_proje"
CIKTI = BASE / "olcum_v25"
KUME = CIKTI / "gelistirme_kumesi.json"

sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE.parent))

# Test kumesindeki veya val'deki bir kayda yakin benzer train kayitlari.
YASAK_FEWSHOT = {6, 214}

# Genel anlam koruma kurallari; belirli bir ornege ozel ifade icermez.
EK_KURALLAR = """
Ek doğruluk kuralları:
- Hukuki terimi emin olmadığın bir kelimeyle değiştirme; metindeki terimi aynen kullan. Metinde veya Türkçede bulunmayan kelime üretme.
- Bir olayın adını ve tarihinin neye bağlı olduğunu değiştirme.
- "içinde", "itibaren", "önce" ve "sonra" ifadelerini birbirinin yerine kullanma.
- Bir şeyin zorunlu olmaması yasak olduğu anlamına gelmez; bir hak zorunluluk olarak yazılmaz.
- Tarafı metindeki adıyla yaz.
- Kritik bilgiler sade metinle ve kaynakla aynı anlamı taşımalı; kaynakta olmayan bilgi yazma."""


def oku(ad):
    if ad not in ("train", "val"):
        raise ValueError("Yalnizca train ve val okunabilir.")
    with open(VERI / f"{ad}.jsonl", encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def yaz(yol, veri):
    """Var olan sonucun uzerine yazmaz; zaman damgali yeni dosya acar."""
    yol.parent.mkdir(exist_ok=True)
    if yol.exists():
        yol = yol.with_name(
            f"{yol.stem}_{datetime.now():%Y%m%d_%H%M%S}{yol.suffix}"
        )
    yol.write_text(
        json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("RAPOR:", yol)


# --------------------------------------------------------------- kume

def ozellikler(r):
    return (
        {("kategori", r["kategori"]), ("banka", r["banka"])}
        | {("baslik", b) for b, v in r["kritik"].items() if v}
    )


def dengeli_sec(adaylar, adet):
    """Uc uzunluk diliminden sirayla, en az temsil edilen ozellikleri secer."""

    sirali = sorted(adaylar, key=lambda r: (len(r["orijinal"]), r["id"]))
    n = len(sirali)
    dilimler = [sirali[i * n // 3:(i + 1) * n // 3] for i in range(3)]
    sayac, secilen = Counter(), []

    while len(secilen) < adet:
        dilim = dilimler[len(secilen) % 3]
        r = max(dilim, key=lambda r: (
            sum(1 / (1 + sayac[o]) for o in ozellikler(r)), -r["id"]
        ))
        dilim.remove(r)
        secilen.append(r)
        sayac.update(ozellikler(r))

    return secilen


def kume_olustur():
    if KUME.exists():
        raise SystemExit("Kume zaten var; degistirilmedi.")

    val = oku("val")
    tarama = dengeli_sec(val, 8)
    ids = {r["id"] for r in tarama}
    pilot = dengeli_sec([r for r in val if r["id"] not in ids], 16)

    uygun = [
        r for r in oku("train")
        if len(r["orijinal"]) <= 450 and r["id"] not in YASAK_FEWSHOT
    ]
    ornekler = []
    for banka in sorted({r["banka"] for r in uygun}):
        ornekler.append(max(
            (r for r in uygun if r["banka"] == banka),
            key=lambda r: (sum(bool(v) for v in r["kritik"].values()),
                           -len(r["orijinal"]), -r["id"])
        ))

    yaz(KUME, {
        "aciklama": "Tarama: ayar secimi. Pilot: secilen ayarin olcumu. "
                    "Val daha once gelistirmede goruldu; bagimsiz test degildir.",
        "tarama": [r["id"] for r in tarama],
        "pilot": [r["id"] for r in pilot],
        "fewshot_train": [r["id"] for r in ornekler]
    })
    for ad, k in (("tarama", tarama), ("pilot", pilot)):
        print(ad, "uzunluk:", sorted(len(r["orijinal"]) for r in k))
        print("  ", dict(Counter(o[1] for r in k for o in ozellikler(r))))


def kume_oku(ad):
    k = json.loads(KUME.read_text(encoding="utf-8"))
    val = {r["id"]: r for r in oku("val")}
    train = {r["id"]: r for r in oku("train")}
    return [val[i] for i in k[ad]], [train[i] for i in k["fewshot_train"]]


# ------------------------------------------------------------ donanim

def donanim():
    import psutil

    b = psutil.sensors_battery()
    r = {
        "prize_takili": b.power_plugged if b else None,
        "pil_yuzde": b.percent if b else None,
        "cpu_mhz": getattr(psutil.cpu_freq(), "current", None),
        "cpu_yuzde": psutil.cpu_percent(interval=0.5),
        "ram_bos_gb": round(psutil.virtual_memory().available / 1024**3, 2),
        "takas_kullanim_gb": round(psutil.swap_memory().used / 1024**3, 2)
    }
    alanlar = [
        "pstate", "clocks.sm", "clocks.max.sm", "power.draw",
        "temperature.gpu", "utilization.gpu", "memory.used",
        "clocks_throttle_reasons.active"
    ]
    try:
        s = subprocess.run(
            ["nvidia-smi", "--query-gpu=" + ",".join(alanlar),
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=20
        ).stdout.strip()
        r["gpu"] = dict(zip(alanlar, [x.strip() for x in s.split(",")]))
    except (OSError, subprocess.SubprocessError) as e:
        r["gpu"] = str(e)
    return r


def olcerek(is_, gecikme=8):
    """is_() calisirken bir kez donanim ornegi alir."""
    ornek = {}
    t = threading.Timer(gecikme, lambda: ornek.update(donanim()))
    t.start()
    try:
        return is_(), ornek
    finally:
        t.cancel()
        if t.is_alive():
            t.join()


def hiz():
    import torch
    import uretim_motoru_v2 as u

    kayit = kume_oku("tarama")[0][0]
    rapor = {"bosta": donanim(), "olcumler": []}

    t = time.perf_counter()
    m = u.motor_yukle()
    rapor["yukleme_sn"] = round(time.perf_counter() - t, 2)
    rapor["use_cache"] = m.model.config.use_cache
    rapor["generation_config"] = m.model.generation_config.to_diff_dict()

    # Ilk cagri isinma payi icerir, ayrica kaydedilir. eager iki SDPA olcumu
    # arasindadir; boylece sira etkisi attention etkisinden ayrilir.
    plan = [("isinma", "sdpa", 1), ("sdpa", "sdpa", 1), ("eager", "eager", 1),
            ("sdpa_tekrar", "sdpa", 1), ("toplu_2", "sdpa", 2),
            ("toplu_4", "sdpa", 4)]

    for ad, attention, bs in plan:
        m.model.set_attn_implementation(attention)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        ayar = u.UretimAyari(
            ornekleme=bs > 1, toplu_boyut=bs, maks_yeni_token=64, tohum=42
        )
        r, d = olcerek(
            lambda: u.toplu_uret(m, [kayit["orijinal"]] * bs, ayar)
        )
        o = {
            "ad": ad, "attention": attention, "istenen_bs": bs,
            "gercek_bs": r[0]["grup_boyutu"],
            "token_sn": r[0]["grup_token_sn"],
            "sure_sn": r[0]["grup_suresi_sn"],
            "gpu_peak_gb": round(
                torch.cuda.max_memory_allocated() / 1024**3, 3),
            "donanim": d
        }
        rapor["olcumler"].append(o)
        print(json.dumps(o, ensure_ascii=False), flush=True)

    yaz(CIKTI / "hiz_teshisi.json", rapor)


# -------------------------------------------------------------- uretim

def uzun():
    """En uzun 4 train metni. Cikti model tarafindan egitimde goruldugu icin
    yalnizca hiz ve bellek olculur."""
    import torch
    import uretim_motoru_v2 as u

    kayitlar = sorted(
        oku("train"), key=lambda r: (-len(r["orijinal"]), r["id"]))[:4]
    metinler = [r["orijinal"] for r in kayitlar]
    m = u.motor_yukle()
    rapor = {
        "kaynak_token": [
            len(m.tok(x, add_special_tokens=False)["input_ids"])
            for x in metinler],
        "olcumler": []
    }
    u.toplu_uret(m, metinler[:1], u.UretimAyari(maks_yeni_token=16))

    for bs in (1, 4):
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        r = u.toplu_uret(m, metinler[:bs], u.UretimAyari(
            toplu_boyut=bs, maks_yeni_token=256))
        o = {"istenen_bs": bs, "gercek_bs": r[0]["grup_boyutu"],
             "token": [x["token_sayisi"] for x in r],
             "token_sn": r[0]["grup_token_sn"],
             "sure_sn": r[0]["grup_suresi_sn"],
             "gpu_peak_gb": round(
                 torch.cuda.max_memory_allocated() / 1024**3, 3)}
        rapor["olcumler"].append(o)
        print(json.dumps(o), flush=True)

    yaz(CIKTI / "uzun_metin_hizi.json", rapor)


def kayip_olc(model, tok, kayitlar):
    """Defterdeki SFTVeri ile ayni tokenlastirma ve maske; batch 1."""
    import torch
    import uretim_motoru_v2 as u

    kayiplar, dogruluk = [], []

    for r in kayitlar:
        istem = u.istem_kur(tok, r["orijinal"])
        tam = tok.apply_chat_template(
            u.v1.mesajlar(r["orijinal"], u.v1.hedef(r)), tokenize=False)
        if not tam.startswith(istem):
            raise ValueError("Sohbet sablonu beklenenden farkli.")

        i_ids = tok(istem, add_special_tokens=False)["input_ids"]
        c_ids = tok(tam[len(istem):], add_special_tokens=False)["input_ids"]
        ids = torch.tensor([(i_ids + c_ids)[:2048]], device=model.device)
        bas = len(i_ids)

        with torch.inference_mode():
            logit = model(input_ids=ids, use_cache=False).logits[0, bas - 1:-1]

        hedef = ids[0, bas:]
        kayiplar.append(torch.nn.functional.cross_entropy(
            logit.float(), hedef).item())
        dogruluk.append((logit.argmax(-1) == hedef).float().mean().item())
        del logit

    return {"val_loss": round(statistics.mean(kayiplar), 4),
            "token_dogrulugu": round(statistics.mean(dogruluk), 4),
            "kayit_kayiplari": [round(x, 4) for x in kayiplar]}


def kayip():
    import torch
    import uretim_motoru_v2 as u

    val = oku("val")
    log = json.loads((u.v1.ADAPTER.parent / "egitim_log_tam.json")
                     .read_text(encoding="utf-8"))
    rapor = {
        "egitim_logu_val_loss":
            [r["eval_loss"] for r in log if "eval_loss" in r][-1],
        "idler": [r["id"] for r in val], "olcumler": {}
    }
    print("egitim logu:", rapor["egitim_logu_val_loss"], flush=True)

    for quant, tip in (("nf4", "fp16"), ("nf4", "bf16"), ("int8", "fp16")):
        ad = f"{quant}_{tip}"
        m = None
        try:
            m = u.motor_yukle(quantization=quant, hesap_tipi=tip)
            torch.cuda.reset_peak_memory_stats()
            t = time.perf_counter()
            o = kayip_olc(m.model, m.tok, val)
            o["sure_sn"] = round(time.perf_counter() - t, 1)
            o["gpu_peak_gb"] = round(
                torch.cuda.max_memory_allocated() / 1024**3, 3)
            rapor["olcumler"][ad] = o

            if ad == "nf4_fp16":
                with m.model.disable_adapter():
                    rapor["olcumler"]["nf4_fp16_adaptorsuz"] = kayip_olc(
                        m.model, m.tok, val)
        except Exception as e:
            rapor["olcumler"][ad] = {"hata": f"{type(e).__name__}: {e}"[:500]}
        finally:
            m = None
            u.motor_bosalt()

    for ad, o in rapor["olcumler"].items():
        print(ad, {k: v for k, v in o.items() if k != "kayit_kayiplari"})

    yaz(CIKTI / "kayip_karsilastirma.json", rapor)


def ayar_adi(a, ceza):
    ceza = "varsayilan" if ceza is None else ceza
    return (f"{a.kume}_{a.quant}_{a.hesap}_ceza-{ceza}"
            f"_istem-{a.istem}_fs{a.fewshot}_bs{a.toplu}")


def uret(a):
    import torch
    import uretim_motoru_v2 as u

    kayitlar, ornekler = kume_oku(a.kume)
    ornekler = ornekler[:a.fewshot]
    sistem = u.v1.SISTEM + "\n" + EK_KURALLAR if a.istem == "ek" else None

    # Gruplar uzunluga gore sabittir: dolgu az kalir ve her ayarda ayni
    # kayitlar birlikte uretilir.
    sirali = sorted(kayitlar, key=lambda r: (len(r["orijinal"]), r["id"]))
    gruplar = [sirali[i:i + a.toplu] for i in range(0, len(sirali), a.toplu)]

    for ceza in a.ceza:
        yol = CIKTI / f"uretim_{ayar_adi(a, ceza)}.jsonl"
        yol.parent.mkdir(exist_ok=True)
        biten = set()

        if yol.exists():
            biten = {json.loads(s)["id"]
                     for s in yol.read_text(encoding="utf-8").splitlines() if s}

        print("\n" + yol.name, "biten:", len(biten), flush=True)
        ayar = u.UretimAyari(tekrar_cezasi=ceza, toplu_boyut=a.toplu)

        for no, grup in enumerate(gruplar, 1):
            if all(r["id"] in biten for r in grup):
                continue

            m = u.motor_yukle(quantization=a.quant, hesap_tipi=a.hesap)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            sonuc = u.toplu_uret(
                m, [r["orijinal"] for r in grup], ayar, ornekler, sistem)
            gpu = round(torch.cuda.max_memory_allocated() / 1024**3, 3)

            # Grup tek seferde yazilir; yarim grup dosyaya girmez.
            with open(yol, "a", encoding="utf-8") as f:
                f.write("".join(json.dumps(
                    {"id": r["id"], "grup": no, **s, "gpu_peak_gb": gpu},
                    ensure_ascii=False) + "\n" for r, s in zip(grup, sonuc)))

            for r, s in zip(grup, sonuc):
                print(f"grup {no} id {r['id']} kaynak {len(r['orijinal'])} kar"
                      f" | {s['token_sayisi']} token | grup"
                      f" {s['grup_suresi_sn']} sn, {s['grup_token_sn']} t/s,"
                      f" bs {s['grup_boyutu']}, {gpu} GB"
                      f"{' | KESILDI' if s['kesildi'] else ''}", flush=True)


# -------------------------------------------------------- degerlendirme

def kelimeler(metin):
    import re
    from sayi_normalizasyonu import tr_lower
    return set(re.findall(r"[^\W\d_]{4,}", tr_lower(metin)))


def sozluk_kur():
    """Train metinlerindeki kelimeler ve 5 harflik kelime baslari."""
    tum = set()
    for r in oku("train"):
        tum |= kelimeler(r["orijinal"] + " " + r["sade"] + " " + " ".join(
            b for v in r["kritik"].values() for b in v))
    return tum, {k[:5] for k in tum if len(k) > 5}


def yabanci_kelimeler(kaynak, metin, sozluk):
    """Ne kaynakta ne train sozlugunde basi bulunan kelimeler.

    Uydurma kelime icin kaba bir gostergedir; hata kaniti degildir ve
    karar mekanizmasinda kullanilmaz.
    """
    tum, baslar = sozluk
    k = kelimeler(kaynak)
    tum, baslar = tum | k, baslar | {x[:5] for x in k if len(x) > 5}
    return sorted(
        x for x in kelimeler(metin)
        if x not in tum and not (len(x) > 5 and x[:5] in baslar)
    )


def bozuk_kopyalar(kaynak, yabancilar):
    """Yabanci kelimeye yazimca cok benzeyen kaynak kelime (or. tek harf farki)."""
    import difflib
    k = sorted(kelimeler(kaynak))
    return {
        y: e[0] for y in yabancilar
        if (e := difflib.get_close_matches(y, k, n=1, cutoff=0.8))
    }


def tekrar_orani(metin):
    """Metindeki yinelenen dort kelimelik dizilerin orani."""
    k = metin.lower().split()
    d = [tuple(k[i:i + 4]) for i in range(len(k) - 3)]
    return round(1 - len(set(d)) / len(d), 4) if d else 0.0


def degerlendir(a):
    from aday_secici_v2 import aday_degerlendir
    from metrikler import cikti_ayristir, toplu_degerlendir

    val = {r["id"]: r for r in oku("val")}
    sozluk = sozluk_kur()
    ozet = {}

    if a.nli:
        # Model yukleme suresi dogrulama suresine katilmaz.
        import anlamsal_kontrol as ak
        ak.modeli_yukle()

    for yol in sorted(CIKTI.glob(f"uretim_{a.kume}_*.jsonl")):
        sat = [json.loads(s)
               for s in yol.read_text(encoding="utf-8").splitlines() if s]
        kay = [val[s["id"]] for s in sat]
        ayrik = [cikti_ayristir(s["ham"]) for s in sat]
        detay = []

        if a.nli:
            ak._nli_hesapla.cache_clear()

        for r, s, (sade, kritik) in zip(kay, sat, ayrik):
            t = time.perf_counter()
            d = aday_degerlendir(r["orijinal"], s["ham"], nli_kullan=a.nli)
            sure = time.perf_counter() - t
            k = d["kontroller"]
            bilgiler = " ".join(
                str(b) for v in (kritik or {}).values()
                if isinstance(v, list) for b in v)
            yabanci = [
                yabanci_kelimeler(r["orijinal"], x, sozluk)
                for x in (sade or "", bilgiler)]
            hukuk = k.get("hukuki", {})
            detay.append({
                "id": r["id"], "karar": d["karar"],
                "dogrulama_sn": round(sure, 3),
                "token_sayisi": s["token_sayisi"],
                "eos": s.get("eos"), "kesildi": s["kesildi"],
                "sade_tekrar_orani": tekrar_orani(sade or ""),
                "bilgi_tekrarlari": k.get("kategori", {}).get("tekrarlar"),
                "bozuk_kopya": bozuk_kopyalar(
                    r["orijinal"], yabanci[0] + yabanci[1]),
                "hukuki_fark": {
                    x: hukuk.get(x) for x in ("eksik", "yeni", "celiskiler")},
                "teknik_hata": k.get("teknik_hata"),
                "kategori_sayilari":
                    k.get("kategori", {}).get("karar_sayilari"),
                "red_nedenleri": d["red_nedenleri"],
                "uyarilar": d["uyarilar"], "kalite": d["kalite"],
                "sayisal_gecti": k.get("sayisal", {}).get("basarili", False),
                "hukuki_gecti": k.get("hukuki", {}).get("basarili", False),
                "kategori_karar": k.get("kategori", {}).get("karar"),
                "yabanci_sade": yabanci[0],
                "yabanci_kritik": yabanci[1],
                "orijinal": r["orijinal"], "sade": sade, "kritik": kritik,
                "referans_sade": r["sade"],
                "insan_anlam_dogru": None, "insan_not": ""
            })

        gruplar = {}
        for s in sat:
            gruplar.setdefault(s.get("grup", s["id"]), []).append(s)

        n = len(sat)
        metrik, _ = toplu_degerlendir(
            kay, [x[0] for x in ayrik], [x[1] for x in ayrik])
        ozet[yol.stem] = {
            "n": n,
            "SARI": round(metrik["SARI"], 2),
            "KBKO": round(metrik["KBKO"], 3),
            "json_gecerli": sum(None not in x for x in ayrik),
            "kesilen": sum(s["kesildi"] for s in sat),
            "baslik_F1": round(metrik["baslik_F1"], 3),
            "madde_chrF": round(metrik["madde_chrF"], 3),
            "sayisal_gecti": sum(d["sayisal_gecti"] for d in detay),
            "hukuki_gecti": sum(d["hukuki_gecti"] for d in detay),
            "kararlar": dict(Counter(d["karar"] for d in detay)),
            "yabanci_kelime_sade": sum(len(d["yabanci_sade"]) for d in detay),
            "yabanci_kelime_kritik":
                sum(len(d["yabanci_kritik"]) for d in detay),
            "bozuk_kopya": sum(len(d["bozuk_kopya"]) for d in detay),
            "sade_tekrar_orani_ort": round(statistics.mean(
                d["sade_tekrar_orani"] for d in detay), 4),
            "eos_ile_biten": sum(bool(d["eos"]) for d in detay),
            "token_toplam": sum(s["token_sayisi"] for s in sat),
            "uretim_sn_toplam": round(sum(s["sure_sn"] for s in sat), 1),
            "gruplar": [{
                "ids": [s["id"] for s in g], "bs": g[0].get("grup_boyutu"),
                "token_sn": g[0]["grup_token_sn"],
                "gpu_peak_gb": g[0]["gpu_peak_gb"]
            } for g in gruplar.values()],
            "gpu_peak_gb": max(s["gpu_peak_gb"] for s in sat),
            "dogrulama_sn": round(
                sum(d["dogrulama_sn"] for d in detay), 1),
            "nli": a.nli,
            "detay": detay
        }
        print(yol.stem, json.dumps(
            {k: v for k, v in ozet[yol.stem].items() if k != "detay"},
            ensure_ascii=False))

    yaz(CIKTI / f"degerlendirme_{a.kume}.json", ozet)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="komut", required=True)
    s.add_parser("kume")
    s.add_parser("hiz")
    s.add_parser("uzun")
    s.add_parser("kayip")
    g = s.add_parser("uret")
    g.add_argument("--quant", choices=["nf4", "int8"], default="nf4")
    g.add_argument("--hesap", choices=["fp16", "bf16"], default="fp16")
    g.add_argument("--ceza", type=float, nargs="+", default=[None])
    g.add_argument("--toplu", type=int, default=4)
    g.add_argument("--istem", choices=["egitim", "ek"], default="egitim")
    g.add_argument("--fewshot", type=int, choices=[0, 1, 2], default=0)
    d = s.add_parser("degerlendir")
    d.add_argument("--nli", action="store_true")
    for x in (g, d):
        x.add_argument("--kume", choices=["tarama", "pilot"], default="tarama")
    a = p.parse_args()

    if a.komut == "kume":
        kume_olustur()
    elif a.komut == "hiz":
        hiz()
    elif a.komut == "uzun":
        uzun()
    elif a.komut == "kayip":
        kayip()
    elif a.komut == "uret":
        uret(a)
    else:
        degerlendir(a)


if __name__ == "__main__":
    main()
