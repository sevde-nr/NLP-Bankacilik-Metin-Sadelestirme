"""V2.9 kritik bilgi: kural cikarimi + model ciktisini onarma ve birlestirme.

1. Kural cikarimi (V2.7 uzerine): baslik desenleri train referanslarinda
   olculen kesinlige gore eklendi (>= 0,75) veya cikarildi (< 0,50).
2. Onarma: kaynakla celisen model maddeleri atilir, nedeni kaydedilir.
3. Birlestirme: modelin bos biraktigi basliga kaynaktan aynen alinan cumle
   eklenir. Dolu basliga dokunulmaz.

Kural maddeleri kaynaktan aynen alinir; bu nedenle uydurma icermez, ama
baslik secimi yanlis olabilir. Her maddenin kokeni 'kaynaklar' alanindadir.
"""
import re

from functools import lru_cache

from hibrit_v26 import kritik_cikar as eski
from kategori_kontrolu import (
    HATALI, KATEGORILER, bilgi_degerlendir, icerik_kokleri,
    kaynagi_hazirla, kelime_listesi, ortusme
)
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from sayi_normalizasyonu import tr_lower
from taraf_kip_v29 import UYUMSUZ, taraf_kip_kontrolu

VERSION = "2.9.0"

# Train referanslarinda secildi: referans maddelerin %5'inden azi altta kalir.
DAYANAK_ESIGI = 0.50

E = eski.KURALLAR

KURALLAR = {
    "sure": E["sure"][:1] + (
        r"\b(?:en gec|kadar|itibaren|suresince|sureyle|boyunca)\b",
        r"\b(?:gun|ay|yil|is gunu)(?:de|luk|lik)?\s+"
        r"(?:once|icinde|icerisinde|sonra)\w*",
    ),
    "tutar_oran": E["tutar_oran"][:3] + (
        r"\blira\w*\b", r"\borani?\w*\b", r"\b(?:bsmv|kkdf)\b",
    ),
    "kosul": E["kosul"] + (
        r"\b\w+(?:rsaniz|rseniz|irse|arsa|erse|ursa|mazsa|mezse|diysa|diyse)\b",
        r"\b\w+(?:[dt][iu]g|[dt][iu]k)(?:inda|inde|unda|unde|iniz?da|iniz?de|"
        r"unuz?da|unuz?de)\b",
        r"\b(?:sarti\w*|kosul\w*|kaydiyla|nedeniyle|dolayi)\b",
    ),
    "yukumluluk": (
        r"\b(?:yukumlu|zorunda|mukellef|mecbur)\w*",
        r"\b\w+m[ae]li(?:dir|siniz)\b",
        r"\bgerek(?:ir|mektedir|ecektir|li\w*)\b",
        r"\bode(?:r|yecek\w*|meniz|meyi)\b",
    ),
    "hak_yetki": E["hak_yetki"],
    "kisitlama_yasak": (
        r"\b(?:yasaktir|mumkun degil\w*)\b",
        r"\b\w+(?:meyecek|mayacak|emez|amaz)(?:tir|siniz|iz|ler)?\b",
        r"\bharic\w*\b",
    ),
    "sonuc": E["sonuc"] + (
        r"\b(?:sayilir|sona er\w*|iade\w*|iptal\w*|kapat\w*|feshed\w*|"
        r"temerrut\w*|muaccel\w*)\b",
    ),
}


def kural_cikar(metin):
    """{baslik: [kaynaktan aynen alinan cumle]}"""
    sonuc = {}

    for bas, son in eski.cumle_araliklari(metin):
        cumle = metin[bas:son].strip()
        norm = eski.normalize(cumle)

        if len(re.findall(r"[^\W\d_]{2,}", cumle)) < 3:
            continue

        for k, desenler in KURALLAR.items():
            if any(re.search(d, norm) for d in desenler):
                sonuc.setdefault(k, []).append(cumle)

    return sonuc


_hazir = lru_cache(maxsize=64)(kaynagi_hazirla)


def _kokler(m):
    return icerik_kokleri(kelime_listesi(tr_lower(m)))


def madde_sorunlari(kaynak, baslik, madde):
    sorun = []
    d = bilgi_degerlendir(_hazir(kaynak), baslik, madde)

    if d["karar"] == HATALI:
        sorun.append("baslik_veya_sayi_celiskisi")

    if any(u["onem"] == "yuksek"
           for u in olumsuzluk_kontrolu(kaynak, madde)["uyarilar"]):
        sorun.append("olumsuzluk_degisti")

    if taraf_kip_kontrolu(kaynak, madde)["durum"] == UYUMSUZ:
        sorun.append("taraf_veya_kip_degisti")

    if ortusme(_kokler(madde), _kokler(kaynak)) < DAYANAK_ESIGI:
        sorun.append("kaynakta_dayanak_yok")

    return sorun


def birlestir(kaynak, model_kritik):
    kritik, kaynaklar, atilan = {}, [], []

    for k in KATEGORILER:
        for madde in (model_kritik or {}).get(k) or []:
            if not isinstance(madde, str) or not madde.strip():
                continue
            if madde in kritik.get(k, []):
                continue

            sorun = madde_sorunlari(kaynak, k, madde)

            if sorun:
                atilan.append({"baslik": k, "madde": madde, "neden": sorun})
                continue

            kritik.setdefault(k, []).append(madde)
            kaynaklar.append({"baslik": k, "madde": madde, "koken": "model"})

    for k, maddeler in kural_cikar(kaynak).items():
        if kritik.get(k):
            continue
        kritik[k] = maddeler
        kaynaklar += [{"baslik": k, "madde": m, "koken": "kural"}
                      for m in maddeler]

    return {
        "kritik_bilgiler": {k: kritik[k] for k in KATEGORILER if k in kritik},
        "kaynaklar": kaynaklar, "atilan": atilan
    }
