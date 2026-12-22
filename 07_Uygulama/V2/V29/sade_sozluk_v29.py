"""V2.9 sozluk donusumleri: V2.7 kurallarinin hatali olanlari duzeltildi.

- "azami" yalnizca sayidan veya "olarak"tan once "en fazla" olur
  ("azami dikkat", "azami limit" aynen kalir).
- "-mak suretiyle" -> "-arak"; "-masi suretiyle" -> "-masi yoluyla".
- "muteakip" / "muteakiben" cikarildi: onceki adin ekini de degistirmek
  gerektigi icin birebir degisim bozuk cumle uretiyordu.
- Ozel ad icindeki kelimeye dokunulmaz ("Muvafakat Ekleme Ucreti").
"""
import re

from hibrit_v26 import guvenli_sade as eski
from sayi_normalizasyonu import tr_lower

VERSION = "2.9.0"

CIKARILAN = {"azami", "suretiyle", "müteakip", "müteakiben"}
KURALLAR = tuple(k for k in eski.KURALLAR if k[0] not in CIKARILAN)

MAK = re.compile(r"\b(\w{1,}?)(m[ae]k)\s+suretiyle\b", re.I)
MASI = re.compile(r"\b(\w+m[ae]s[ıi])\s+suretiyle\b", re.I)
AZAMI = re.compile(
    r"\bazami(?:\s+olarak)?(?=\s+(?:%|\d|(?:bir|iki|üç|dört|beş|altı|yedi|"
    r"sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan|yüz)\b))",
    re.I)


def _arak(m):
    kok, kalin = m.group(1), m.group(2)[1].lower() == "a"
    if re.search(r"(?:^|\W|[a-zçğıöşü])et$", kok) and (
            len(kok) == 2 or kok.lower() in ("affet", "kaydet", "hisset")):
        kok = kok[:-1] + "d"
    if kok[-1].lower() in "aeıioöuü":
        kok += "y"
    return kok + ("arak" if kalin else "erek")


def _ozel_ad(metin, a, b):
    """Buyuk harfli kelimenin yaninda baska buyuk harfli kelime var mi?"""
    if not metin[a].isupper():
        return False
    sonra = re.match(r"\s+(\w)", metin[b:])
    once = re.search(r"(\w+)\s+$", metin[:a])
    return bool((sonra and sonra.group(1).isupper())
                or (once and once.group(1)[0].isupper()))


def sade_kural(metin):
    if not isinstance(metin, str):
        raise TypeError("Metin str olmali")

    sonuc, degisen = metin, []

    def uygula(desen, yeni):
        nonlocal sonuc
        korunan = eski.korunan_araliklar(sonuc)
        parca, son = [], 0

        for m in desen.finditer(sonuc):
            a, b = m.span()
            if any(a < y and b > x for x, y in korunan) or _ozel_ad(sonuc, a, b):
                continue
            y = eski.harf_bicimi(m.group(), yeni(m) if callable(yeni) else yeni)
            parca += [sonuc[son:a], y]
            son = b
            degisen.append({"kaynak": m.group(), "yeni": y, "kural": "sozluk_v29"})

        sonuc = "".join(parca) + sonuc[son:]

    uygula(MAK, _arak)
    uygula(MASI, lambda m: m.group(1) + " yoluyla")
    uygula(AZAMI, "en fazla")

    for a, b in KURALLAR:
        # Turkce I/i ayrimi: "İŞBU" ve "işbu" ikisi de yakalanir.
        d = "".join({"i": "[iİ]", "ı": "[ıI]"}.get(c, re.escape(c)) for c in a)
        uygula(re.compile(rf"(?<!\w){d}(?!\w)", re.I), b)

    neden = None

    if eski.sayilar(metin) != eski.sayilar(sonuc):
        neden = "sayisal_bilgi_degisti"
    elif any(eski.normalize(metin).count(eski.normalize(t))
             != eski.normalize(sonuc).count(eski.normalize(t))
             for t in eski.KORUNAN_TERIMLER):
        neden = "hukuki_terim_degisti"
    elif eski.KORUNAN_ALAN.findall(metin) != eski.KORUNAN_ALAN.findall(sonuc):
        neden = "korunan_alan_degisti"

    if neden:
        return {"metin": metin, "degisiklikler": [], "geri_donus": True, "neden": neden}

    return {"metin": sonuc, "degisiklikler": degisen, "geri_donus": False, "neden": None}
