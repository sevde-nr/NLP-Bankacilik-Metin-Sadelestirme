"""Eylem olumsuzlugu degisimi kontrolu.

"caymamis sayilirsiniz" -> "caymis sayilirsiniz" gibi degisiklikler tek ek
ile hukmu tersine cevirir; sayisal, hukuki ve NLI kontrolleri bunu kacirabilir.

Yontem belirli kelimelere bagli degildir:
1. Her metindeki eylemler kok, olumluluk, yapi ve cevre kelimeleriyle cikarilir.
   Yardimci eylemin olumsuzlugu ana eyleme islenir:
   "caymis sayilmaz" = "caymamis sayilir", "tahsil edilmez" = tahsil (olumsuz).
2. Tahmindeki her eylem, kaynakta ayni kokten gelen ve cevresi en cok
   ortusen eylemle eslenir.
3. Eslesen eylemin yonu tersse ve ayni yonde benzer bir eslesme yoksa uyari
   verilir. Iki taraf ayni yapidaysa (kosul-kosul, yuklem-yuklem) "yuksek",
   degilse "dusuk" onemlidir; cunku "odemeden cekemezsiniz" ile "odeyince
   cekebilirsiniz" gibi yapi degisimleri anlami koruyabilir.

Kontrol yalnizca uyari ekler; baska bir kontrolun sonucunu degistirmez.
"""

import re

from functools import lru_cache

from kategori_kontrolu import (
    ONEMSIZ,
    YARDIMCI_KOKLER,
    kelime_listesi,
    kok_bul,
    kok_esit
)
from sayi_normalizasyonu import normalize_metin, tr_lower


# Gecici esikler: yalnizca train referanslarinda secildi.
ORTUSME_ESIGI = 0.50
YUKSEK_ESIGI = 0.60
FARK_PAYI = 0.15
PENCERE = 8

CUMLE = re.compile(r"(?<!\d)[.!?;:]|[.!?;:](?!\d)|[\n•●]")

# Kok + olumsuzluk eki (-ma/-me) + cekim eki. Adlastiran -ma/-me
# ("odemesi") olumsuz degildir; "odenmemesi" olumsuzdur.
OLUMSUZ_EYLEM = re.compile(
    r"(?P<kok>\w{2,}?)(?:"
    r"m[ae](?:z\w*|m[ae](?:s[ıi]\w*|l[ıi]\w*|k\w*|n[ıi]z\w*|y[ae]|)|"
    r"y[ae]c[ae][kğ]\w*|y[ae]n\w*|y[ıi]p|y[ıi]nc[ae]|"
    r"m[ıi]ş\w*|d[ıi](?:[kğ]\w*|r|ys[ae]\w*|)|"
    r"ks[ıi]z[ıi]n|y[ıi]n[ıi]z|s[ıi]n)"
    r"|m[ıiuü]yor\w*)"
)

OLUMSUZ_ZARF = re.compile(r"(?P<kok>\w{2,}?)m[ae]d[ae]n")

OLUMLU_EYLEM = re.compile(
    r"\w{2,}(?:"
    r"[aeıiuü]r(?:s[ae]\w*|s[ıiuü]n[ıiuü]z|l[ae]r|[ıiuü]z|ken)?|"
    r"[ae]c[ae][kğ]\w*|[ae]b[ıi]l\w*|m[ae]l[ıi]\w*|m[ıiuü]ş\w*|"
    r"[dt][ıiuü]|[dt][ıiuü][kğ]\w*|[ıiuü]yor\w*|s[ae](?:n[ıi]z|l[ae]r)|"
    r"m[ae]s[ıi]\w*|m[ae]n[ıi]z\w*|[ıiuü]p|[ae]r[ae]k|[ae]n|"
    r"[ıiuü]nc[ae]|m[ae]kt[ae]\w*|m[ae]k)"
)

YOK = re.compile(r"değil\w*|yok(?:tur|sa)?")

# Ana eylemin olumlulugunu belirleyen izleyen kelimeler.
TASIYICI = re.compile(
    r"(?:say[ıi]l|ol(?!arak)|bulun|ed[ei]|edil|et|yap[ıi]l|kabul|gerek|"
    r"zorun|mümkün|şart|söz|konusu|mecbur|yükümlü|hakk|durum|kal|"
    r"gerçekleş|tabi|tâbi)\w*|"
    + YOK.pattern
)

KOSUL = re.compile(
    r"hal\w*|hâl\w*|durum\w*|takdir\w*|koşul\w*|şart\w*|kayd\w*|sürece"
)

KOSUL_EKI = re.compile(
    r"\w+(?:[rz]s[ae]|d[ıiuü]ys[ae]|[ıiuü]nc[ae]|d[ıi]kç[ae])\w*"
)

# Yazimca olumsuz eke benzeyen, eylem olmayan sozcukler.
EYLEM_DEGIL = re.compile(
    r"tamam\w*|zaman\w*|temmuz\w*|muamele\w*|nam[ae]\w*|mahkeme\w*|"
    r"imza\w{0,4}|kanun\w*|neden\w*|olarak|yarar\w*|karar\w*|zarar\w*|"
    r"miktar\w*|diğer\w*|değer\w*|haber\w*|lira\w*|para\w*|kadar|"
    r"toplam\w*|tekrar\w*|itibar\w*|müşteri\w*|yer\w{0,3}|tutar\w*|"
    r"\w*[^r]l[ae]r|\w+at[ıi]"
)

# -ma/-me ile kaliplasmis adlar: "kredi odemesi", "sozlesmeden".
# Kosul veya yardimci eylem izliyorsa ("odemesi halinde") eylem sayilir.
KALIP_AD = re.compile(
    r"(?:ödeme|sözleşme|işletme|düzenleme|sınırlama|açıklama|hesaplama|"
    r"uygulama|harcama)(?:s[ıi]\w*|n[ıi]z\w*|den|dan)"
)

# "odemeden once" ve "kapatmadan sonra" adlasmis, olumlu eylemdir.
ZARF_ADI = re.compile(r"hemen|önce\w*|evvel|sonra\w*|itibaren|dolayı")

# "yapilip yapilmadigi" iki olasiligi birlikte sorar; yon bildirmez.
IKILI = re.compile(r"\w+[ıiuü]p")
IKILI_OLUMSUZ = re.compile(r"\w+m[ae](?:d[ıi][kğ]|y[ae]c[ae][kğ])\w*")


def _coz(kelime):
    """(kok adaylari, olumsuz mu) veya eylem degilse None."""

    if EYLEM_DEGIL.fullmatch(kelime):
        return None

    e = OLUMSUZ_EYLEM.fullmatch(kelime) or OLUMSUZ_ZARF.fullmatch(kelime)

    if e:
        kok = e.group("kok")
        # "yapa-maz": yeterlik unlusu koke dahil degildir.
        kisa = re.sub(r"y?[ae]$", "", kok)
        return (kok, kisa if len(kisa) >= 3 else kok), True

    if OLUMLU_EYLEM.fullmatch(kelime):
        return (kelime,), False

    return None


def _ayni_kok(a, b):
    """Kok adaylari ayni eylemi mi gosteriyor?"""

    for x in a:
        for y in b:
            kisa, uzun = sorted((x, y), key=len)

            if len(kisa) >= 4 and uzun.startswith(kisa):
                return True

            if kok_esit(kok_bul(x), kok_bul(y)):
                return True

    return False


def _yapi(kelimeler, bas, son):
    if any(KOSUL_EKI.fullmatch(k) for k in kelimeler[bas:son + 1]) or any(
        KOSUL.fullmatch(k) for k in kelimeler[bas + 1:son + 2]
    ):
        return "kosul"

    if son >= len(kelimeler) - 1:
        # "ucretin tahsil edilmesi" bir hukum degil, islem adidir.
        return (
            "ad" if re.fullmatch(r"\w+m[ae]s[ıi]", kelimeler[son])
            else "yuklem"
        )

    if re.fullmatch(
        r"\w+(?:[ae]r[ae]k|m[ae]ks[ıi]z[ıi]n|m[ae]d[ae]n|[ıiuü]p)",
        kelimeler[son]
    ):
        return "zarf"

    return "yan"


def _zarf_adi(kelimeler, i):
    return bool(
        OLUMSUZ_ZARF.fullmatch(kelimeler[i])
        and i + 1 < len(kelimeler)
        and ZARF_ADI.fullmatch(kelimeler[i + 1])
    )


@lru_cache(maxsize=1024)
def eylemleri_cikar(metin):
    metin = normalize_metin(tr_lower(metin).replace("’", "'"))
    sonuc = []

    for cumle in CUMLE.split(metin):
        kelimeler = kelime_listesi(cumle)
        i = 0

        while i < len(kelimeler):
            kelime = kelimeler[i]
            cozum = _coz(kelime)
            # "bildirim yapilmis sayilir": onunde ana eylem kalmayan
            # "yapil-/gercekles-" ana eylem olarak ele alinir.
            tasiyici = TASIYICI.fullmatch(kelime) and not (
                cozum and re.match(r"yap[ıi]l|gerçekleş", kelime)
            )
            son = i

            if tasiyici or (cozum is None and not (
                i + 1 < len(kelimeler)
                and kelime not in ONEMSIZ
                and len(kelime) > 2
                and re.fullmatch(
                    r"(?:ed[ei]|edil|et|yap[ıi]l|say[ıi]l)\w*",
                    kelimeler[i + 1]
                )
            )):
                i += 1
                continue

            # "X-ip X-medigi" ve "X olup olmadigi" atlanir.
            ikili = next((
                j for j in range(i, min(i + 3, len(kelimeler) - 1))
                if IKILI.fullmatch(kelimeler[j])
                and IKILI_OLUMSUZ.fullmatch(kelimeler[j + 1])
                and kelimeler[j][:2] == kelimeler[j + 1][:2]
                and all(TASIYICI.fullmatch(k)
                        for k in kelimeler[i + 1:j + 1])
            ), None)

            if ikili is not None:
                i = ikili + 2
                continue

            if KALIP_AD.fullmatch(kelime) and not (
                i + 1 < len(kelimeler)
                and (KOSUL.fullmatch(kelimeler[i + 1])
                     or TASIYICI.fullmatch(kelimeler[i + 1]))
            ):
                i += 1
                continue

            # "tahsil edilmez": kok "tahsil", olumluluk "edilmez"den gelir.
            kokler, olumsuz = cozum if cozum else ((kelime,), False)

            if _zarf_adi(kelimeler, i):
                olumsuz = False

            for j in range(i + 1, min(i + 4, len(kelimeler))):
                if not TASIYICI.fullmatch(kelimeler[j]):
                    break

                ek = _coz(kelimeler[j])

                if YOK.fullmatch(kelimeler[j]) or (
                    ek and ek[1] and not _zarf_adi(kelimeler, j)
                ):
                    olumsuz = not olumsuz

                son = j

            cevre = frozenset(
                kok_bul(k) for k in kelimeler[max(0, i - PENCERE):i]
                if k not in ONEMSIZ and len(k) > 2
            ) - YARDIMCI_KOKLER

            sonuc.append({
                "ifade": " ".join(kelimeler[i:son + 1]),
                "kokler": kokler,
                "olumsuz": olumsuz,
                "yapi": _yapi(kelimeler, i, son),
                "cevre": cevre,
                "cumle": cumle.strip()
            })

            i = son + 1

    return tuple(sonuc)


def _ortusme(a, b):
    if not a or not b:
        return 0.0

    az, cok = sorted((a, b), key=len)

    # Tek kelimelik cevre rastlantiyla eslesebilir.
    return sum(
        any(kok_esit(x, y) for y in cok) for x in az
    ) / max(2, len(az))


def olumsuzluk_kontrolu(kaynak, tahmin):
    """Tahminde yonu ters cevrilmis gorunen eylemler."""

    kaynak_eylemleri = eylemleri_cikar(kaynak)
    uyarilar = []

    for t in eylemleri_cikar(tahmin):
        adaylar = [
            (_ortusme(t["cevre"], k["cevre"]), k)
            for k in kaynak_eylemleri
            if _ayni_kok(t["kokler"], k["kokler"])
        ]

        ters = [a for a in adaylar if a[1]["olumsuz"] != t["olumsuz"]]
        ayni = [a for a in adaylar if a[1]["olumsuz"] == t["olumsuz"]]

        if not ters:
            continue

        puan, k = max(ters, key=lambda a: a[0])

        if puan < ORTUSME_ESIGI or (
            ayni and max(a[0] for a in ayni) >= puan - FARK_PAYI
        ):
            continue

        uyarilar.append({
            "onem": (
                "yuksek"
                if t["yapi"] == k["yapi"] and puan >= YUKSEK_ESIGI
                else "dusuk"
            ),
            "kaynak": k["ifade"],
            "tahmin": t["ifade"],
            "kaynak_olumsuz": k["olumsuz"],
            "yapilar": [k["yapi"], t["yapi"]],
            "ortusme": round(puan, 3),
            "kaynak_cumle": k["cumle"],
            "tahmin_cumle": t["cumle"]
        })

    return {"basarili": not uyarilar, "uyarilar": uyarilar}
