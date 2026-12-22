import re
import unicodedata

from sayi_normalizasyonu import tr_lower


TARAFLAR = (
    r"banka|müşteri|tüketici|kefil|"
    r"borçlu|alacaklı|başvuru sahibi|"
    r"hesap sahibi|kart sahibi"
)

TARAF_DESENI = re.compile(
    rf"^\s*(?P<taraf>{TARAFLAR})\b"
)

KOSUL_DESENI = re.compile(
    rf"\b(?:halinde|durumunda|durumlarda|"
    rf"hallerde|koşullarda)\s*,?\s*"
    rf"(?P<taraf>{TARAFLAR})\b"
)

EDILGEN_DESENI = re.compile(
    rf"\b(?P<taraf>{TARAFLAR})\s+tarafından\b"
)

ALICI_DESENI = re.compile(
    r"\b(bankaya|müşteriye|tüketiciye|"
    r"kefile|borçluya|alacaklıya|"
    r"başvuru sahibine|hesap sahibine|"
    r"kart sahibine)\b"
)

ALICI_ESLEME = {
    "bankaya": "banka",
    "müşteriye": "müşteri",
    "tüketiciye": "müşteri",
    "kefile": "kefil",
    "borçluya": "borçlu",
    "alacaklıya": "alacaklı",
    "başvuru sahibine": "başvuru sahibi",
    "hesap sahibine": "hesap sahibi",
    "kart sahibine": "kart sahibi"
}

ZORUNLULUK_DESENI = re.compile(
    r"\b(?:zorundadır|zorunludur|yükümlüdür|"
    r"mecburdur|gerekmektedir)\b|"
    r"\b\w+(?:malı|meli)(?:dır|dir)?\b"
)

HAK_DESENI = re.compile(
    r"\b\w+(?:abilir|ebilir)(?:ler|siniz)?\b|"
    r"\bhakkına\s+sahiptir\b|"
    r"\bhakkı\s+vardır\b"
)

YASAK_DESENI = re.compile(
    r"\b\w+(?:amaz|emez)(?:ler)?\b|"
    r"\byasaktır\b"
)


def taraf_normalize(taraf):
    if taraf == "tüketici":
        return "müşteri"
    return taraf


def eylem_turu(eylem):
    if ZORUNLULUK_DESENI.search(eylem):
        return "zorunluluk"

    if YASAK_DESENI.search(eylem):
        return "yasak"

    if HAK_DESENI.search(eylem):
        return "hak_izin"

    return None


def taraflari_cikar(metin):
    metin = unicodedata.normalize("NFC", metin)
    metin = tr_lower(metin)

    cumleler = re.split(
        r"(?<!\d)[.!?;]|[.!?;](?!\d)|\n",
        metin
    )

    kayitlar = []

    for cumle in cumleler:

        parcalar = re.split(
            rf"\s+(?:ve|ancak|fakat)\s+"
            rf"(?=(?:{TARAFLAR})\b)",
            cumle
        )

        for parca in parcalar:
            parca = parca.strip()

            eslesme = EDILGEN_DESENI.search(parca)

            if eslesme:
                taraf = eslesme.group("taraf")

                eylem = (
                    parca[:eslesme.start()]
                    + " "
                    + parca[eslesme.end():]
                ).strip()

                yapi = "edilgen"

            else:
                eslesme = TARAF_DESENI.match(parca)

                if not eslesme:
                    eslesme = KOSUL_DESENI.search(parca)

                if not eslesme:
                    continue

                taraf = eslesme.group("taraf")
                eylem = parca[eslesme.end():].strip()
                yapi = "etken"

            taraf = taraf_normalize(taraf)

            tur = eylem_turu(eylem)

            if not tur:
                continue

            alicilar = sorted({
                ALICI_ESLEME[a]
                for a in ALICI_DESENI.findall(eylem)
            })

            kayitlar.append({
                "taraf": taraf,
                "tur": tur,
                "eylem": eylem,
                "alicilar": alicilar,
                "yapi": yapi
            })

    return kayitlar


def eylem_kelimeleri(eylem):

    kelimeler = set(
        re.findall(r"\b\w+\b", tr_lower(eylem))
    )

    stop_words = {
        "banka", "müşteri", "tüketici",
        "kefil", "borçlu", "alacaklı",
        "bankaya", "bankadan", "bankanın",
        "müşteriye", "müşteriden", "müşterinin",
        "tüketiciye", "tüketiciden",
        "kefile", "kefilden", "kefilin",
        "borçluya", "alacaklıya",
        "zorundadır", "zorunludur",
        "yükümlüdür", "mecburdur",
        "gerekmektedir", "bir", "ve", "veya",
        "için", "ile", "olarak", "tarafından"
    }

    kelimeler = kelimeler - stop_words

    sonuc = set()

    for kelime in kelimeler:

        if re.fullmatch(
            r"(?:banka|müşteri|tüketici|"
            r"kefil|borçlu|alacaklı)"
            r"(?:yı|yi|yu|yü|ya|ye|e|a|"
            r"dan|den|nın|nin|nun|nün|in)?",
            kelime
        ):
            continue

        kelime = re.sub(
            r"(?:malıdır|melidir|malı|meli|mak|mek)$",
            "",
            kelime
        )

        if kelime:
            sonuc.add(kelime)

    return sonuc


def eylem_benzerligi(eylem1, eylem2):

    k1 = eylem_kelimeleri(eylem1)
    k2 = eylem_kelimeleri(eylem2)

    if not k1 or not k2:
        return 0.0

    return len(k1 & k2) / len(k1 | k2)



def kip_eylem_kelimeleri(eylem):

    sonuc = set()

    for kelime in eylem_kelimeleri(eylem):

        kelime = re.sub(
            r"(?:abilecek|ebilecek)(?:tir|lerdir|ler)?$"
            r"|(?:abilir|ebilir)(?:ler|siniz|iz|im|sin)?$"
            r"|(?:amaz|emez)(?:ler)?$",
            "",
            kelime
        )

        # Turkish consonant alternation: feshed / feshet.
        kelime = re.sub(r"d$", "t", kelime)

        if kelime:
            sonuc.add(kelime)

    return sonuc


def kip_degisikliklerini_bul(kaynak_kayitlar, tahmin_kayitlar):

    hatalar = []

    for k in kaynak_kayitlar:

        k_kelimeler = kip_eylem_kelimeleri(k["eylem"])

        if not k_kelimeler:
            continue

        adaylar = []

        for t in tahmin_kayitlar:

            if k["taraf"] != t["taraf"]:
                continue

            t_kelimeler = kip_eylem_kelimeleri(t["eylem"])

            if not t_kelimeler:
                continue

            skor = len(k_kelimeler & t_kelimeler) / len(
                k_kelimeler | t_kelimeler
            )

            if skor == 1.0:
                adaylar.append(t)

        if adaylar and all(
            t["tur"] != k["tur"] for t in adaylar
        ):
            hatalar.append({
                "kaynak": k,
                "tahmin_adaylari": adaylar,
                "benzerlik": 1.0,
                "hata": "hukuki_kip_degisikligi"
            })

    return hatalar


def taraf_eylem_kontrolu(kaynak, tahmin):

    kaynak_kayitlar = taraflari_cikar(kaynak)
    tahmin_kayitlar = taraflari_cikar(tahmin)

    uyumsuzluklar = kip_degisikliklerini_bul(
        kaynak_kayitlar, tahmin_kayitlar
    )

    for k in kaynak_kayitlar:

        adaylar = []

        for t in tahmin_kayitlar:

            if k["tur"] != t["tur"]:
                continue

            skor = eylem_benzerligi(
                k["eylem"], t["eylem"]
            )

            adaylar.append((skor, t))

        if not adaylar:
            continue

        en_yuksek = max(
            skor for skor, _ in adaylar
        )

        if en_yuksek < 0.5:
            continue

        en_iyi_adaylar = [
            t for skor, t in adaylar
            if skor == en_yuksek
        ]

        ayni_taraf = [
            t for t in en_iyi_adaylar
            if t["taraf"] == k["taraf"]
        ]

        if not ayni_taraf:

            uyumsuzluklar.append({
                "kaynak": k,
                "tahmin_adaylari": en_iyi_adaylar,
                "benzerlik": en_yuksek,
                "hata": "taraf_degisikligi"
            })

            continue

        if k["alicilar"] and all(
            t["alicilar"]
            and t["alicilar"] != k["alicilar"]
            for t in ayni_taraf
        ):
            uyumsuzluklar.append({
                "kaynak": k,
                "tahmin_adaylari": ayni_taraf,
                "benzerlik": en_yuksek,
                "hata": "alici_degisikligi"
            })

    return {
        "basarili": not bool(uyumsuzluklar),
        "kaynak_kayitlar": kaynak_kayitlar,
        "tahmin_kayitlar": tahmin_kayitlar,
        "uyumsuzluklar": uyumsuzluklar,
        "insan_kontrolu_gerekli": bool(uyumsuzluklar)
    }
