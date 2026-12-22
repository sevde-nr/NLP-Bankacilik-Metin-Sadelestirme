"""V2.9 hibrit karar.

V2.8'e gore farklar
- Teknik dogrulama ile insan incelemesi ayri alanlardir:
    teknik_durum     : GECTI / UYARILI / KALDI
    insan_incelemesi : gerekli mi, hangi nedenlerle
- Model adaylari elenmez: en iyi model adayi secilir. Sozluk (SOZLUK) yalnizca
  hicbir model adayi kalmazsa yedektir ve model adayini veto edemez.
- Kritik bilgi hatasi metni reddettirmez; hatali madde atilir, bos baslik
  kaynaktan doldurulur (kritik_v29).
- Taraf / kisi eki / iyelik / kip denetimi eklendi (taraf_kip_v29).

OTOMATIK_ONAY kapalidir. Pilotta denetimler anlam hatalarinin cogunu
yakalayamadi; GECTI "hata bulunamadi" demektir, "anlam korundu" demek degildir.
"""
from difflib import SequenceMatcher

from bozuk_uretim_v29 import ayristir, bozukluklar
from hibrit_v26.ayri_dogrulama import metin_kontrol
from kritik_v29 import birlestir
from sade_sozluk_v29 import sade_kural
from taraf_kip_v29 import BELIRSIZ, taraf_kip_kontrolu

VERSION = "2.9.0"
OTOMATIK_ONAY = False

GECTI, UYARILI, KALDI = "GECTI", "UYARILI", "KALDI"
INCELEME, RED = "INCELEME", "RED"
SIRA = {GECTI: 2, UYARILI: 1, KALDI: 0}


def metin_degerlendir(kaynak, sade, nli_kullan=True):
    m = metin_kontrol(kaynak, sade, nli_kullan)
    t = taraf_kip_kontrolu(kaynak, sade)

    red = list(m["red_nedenleri"])
    uyari = [u for u in m["uyarilar"] if u != "anlamsal/kontrol_yapilmadi"]

    for u in t["uyarilar"]:
        (red if u["onem"] == "yuksek" else uyari).append("taraf_kip/" + u["tur"])

    # Denetlenemeyen taraf "basarili" sayilmaz; insana bildirilir.
    denetlenmeyen = []
    if t["durum"] == BELIRSIZ and not t["uyarilar"]:
        denetlenmeyen.append("taraf_kip")
    if not nli_kullan:
        denetlenmeyen.append("anlamsal")
    if "teknik_hata" in m["kontroller"]:
        denetlenmeyen.append("teknik_hata")

    durum = (KALDI if red else
             UYARILI if uyari or "teknik_hata" in denetlenmeyen else GECTI)

    return {
        "teknik_durum": durum,
        "red_nedenleri": sorted(set(red)), "uyarilar": sorted(set(uyari)),
        "denetlenmeyen": denetlenmeyen,
        "taraf_kip": t, "kontroller": m["kontroller"]
    }


def aday_degerlendir(kaynak, aday, nli_kullan=True):
    """aday: {"yontem", "ham", "kesildi"?}"""
    ham = aday["ham"]
    bozuk = bozukluklar(kaynak, ham, bool(aday.get("kesildi")))
    cift = ayristir(ham) if isinstance(ham, str) else None
    temel = {"yontem": aday["yontem"], "bozukluk": bozuk, "ham": ham}

    if bozuk or cift is None:
        return {**temel, "teknik_durum": KALDI, "metin": None,
                "red_nedenleri": ["uretim/" + b for b in bozuk],
                "uyarilar": [], "denetlenmeyen": []}

    sade, kritik = cift
    r = metin_degerlendir(kaynak, sade, nli_kullan)

    return {**temel, **r, "metin": sade, "model_kritik": kritik,
            "benzerlik": round(SequenceMatcher(
                None, kaynak.split(), sade.split(), autojunk=False).ratio(), 4)}


def siralama(r):
    """Teknik durum, uyari sayisi, gercekten degismis olma. Esitlikte
    max() ilk adayi, yani uretim sirasini korur."""
    return (SIRA[r["teknik_durum"]], -len(r["uyarilar"]),
            -len(r["denetlenmeyen"]), r.get("benzerlik", 1.0) < 0.95)


def hibrit_karar(kaynak, adaylar, nli_kullan=True):
    if not isinstance(kaynak, str) or not kaynak.strip():
        raise ValueError("Kaynak bos veya gecersiz.")

    if isinstance(adaylar, str):
        adaylar = [{"yontem": "MODEL", "ham": adaylar}]

    raporlar, gorulen = [], {}

    for a in adaylar:
        anahtar = (a["ham"], bool(a.get("kesildi")))
        if anahtar not in gorulen:
            gorulen[anahtar] = aday_degerlendir(kaynak, a, nli_kullan)
        raporlar.append({**gorulen[anahtar], "yontem": a["yontem"]})

    uygun = [r for r in raporlar if r["teknik_durum"] != KALDI]
    sozluk = sade_kural(kaynak)
    secilen, taslak = None, None

    if uygun:
        secilen = max(uygun, key=siralama)
        sade, model_kritik = secilen["metin"], secilen["model_kritik"]
        yontem, durum = secilen["yontem"], secilen["teknik_durum"]
        sadelestirildi = secilen["benzerlik"] < 1
    else:
        sade, model_kritik = sozluk["metin"], None
        yontem, durum = "SOZLUK", KALDI
        sadelestirildi = False

    kritik = birlestir(kaynak, model_kritik)
    nedenler = ["dogrulayici_tum_anlam_hatalarini_yakalamaz",
                "kritik_bilgi_kapsami_kanitlanamaz"]

    if secilen:
        nedenler += secilen["uyarilar"]
        nedenler += ["denetlenemedi/" + d for d in secilen["denetlenmeyen"]]
        if not sadelestirildi:
            nedenler.append("metin_sadelesmedi")
        taslak = {"sadelestirilmis_metin": sade,
                  "kritik_bilgiler": kritik["kritik_bilgiler"]}
    else:
        nedenler.append("guvenilir_model_adayi_yok")

    if kritik["atilan"]:
        nedenler.append("hatali_kritik_madde_atildi")

    return {
        "motor_surumu": VERSION,
        "karar": INCELEME if secilen else RED,
        "teknik_durum": durum,
        "insan_incelemesi": {"gerekli": True, "nedenler": nedenler},
        "otomatik_onay": OTOMATIK_ONAY,
        "yontem": yontem,
        "cikti": None,
        "inceleme_taslagi": taslak,
        # Aday yoksa kaynak ve kaynaktan alinan bilgiler sadelestirme gibi
        # sunulmaz, ayri alanda verilir.
        "yedek": None if secilen else {
            "metin": sade, "kritik_bilgiler": kritik["kritik_bilgiler"]},
        "kritik_izi": {"kaynaklar": kritik["kaynaklar"], "atilan": kritik["atilan"]},
        "sozluk_degisiklikleri": sozluk["degisiklikler"],
        "kaynak_metin": kaynak,
        "aday_raporlari": raporlar
    }
