"""Deneysel: cumle duzeyinde hizalama ve NLI.

Paragraf duzeyindeki NLI, uzun metinde tek bir hatali cumleyi gizleyebilir.
Burada her tahmin cumlesi, kaynagin 1-2 cumlelik pencereleriyle; her kaynak
cumlesi de tahminin pencereleriyle karsilastirilir.

  destek  : tahmin cumlesi icin en iyi kaynak penceresinin entailment skoru
  kapsama : kaynak cumlesi icin en iyi tahmin penceresinin entailment skoru
  celiski : en iyi hizalanan (destek en yuksek) penceredeki contradiction

Kayit skoru en zayif cumlenin skorudur (min).
"""
import re

from anlamsal_kontrol import nli_tahmin
from hibrit_v26.kritik_cikar import cumle_araliklari
from kategori_kontrolu import icerik_kokleri, kelime_listesi, ortusme
from sayi_normalizasyonu import tr_lower

EN_KISA = 3
EN_COK_ADAY = 3


def cumleler(metin):
    c = [metin[a:b].strip() for a, b in cumle_araliklari(metin)]
    c = [re.sub(r"^\s*(?:\d+(?:\.\d+)*[.\-)]*|[●•*\-])\s*", "", x) for x in c]
    return [x for x in c if len(re.findall(r"\w+", x)) >= EN_KISA] or [metin]


def pencereler(c):
    return c + [f"{a} {b}" for a, b in zip(c, c[1:])]


def _kokler(m):
    return icerik_kokleri(kelime_listesi(tr_lower(m)))


def _en_iyi(hedef, adaylar, tahmin=nli_tahmin):
    """hedef cumlesini en iyi destekleyen pencere (sozcuksel on eleme ile)."""
    h = _kokler(hedef)
    sirali = sorted(adaylar, key=lambda a: (-ortusme(h, _kokler(a)), len(a)))
    en = None
    for a in sirali[:EN_COK_ADAY]:
        s = tahmin(a, hedef)["skorlar"]
        if s and (en is None or s["entailment"] > en["entailment"]):
            en = {**s, "pencere": a}
    return en


def cumle_nli(kaynak, tahmin_metni, tahmin=nli_tahmin):
    K, T = cumleler(kaynak), cumleler(tahmin_metni)
    ileri = [(t, _en_iyi(t, pencereler(K), tahmin)) for t in T]
    geri = [(k, _en_iyi(k, pencereler(T), tahmin)) for k in K]

    if any(s is None for _, s in ileri + geri):
        return {"durum": "olculemedi", "destek": None, "kapsama": None, "celiski": None}

    zayif = min(ileri, key=lambda x: x[1]["entailment"])
    eksik = min(geri, key=lambda x: x[1]["entailment"])

    return {
        "durum": "tamamlandi",
        "destek": zayif[1]["entailment"],
        "kapsama": eksik[1]["entailment"],
        "celiski": max(s["contradiction"] for _, s in ileri),
        "zayif_cumle": zayif[0], "eksik_cumle": eksik[0],
        "cumle_sayisi": [len(K), len(T)]
    }
