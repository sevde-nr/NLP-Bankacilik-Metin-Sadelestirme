import re
import unicodedata

from sayi_normalizasyonu import tr_lower


BAGLAC_DESENI = re.compile(
    r"\b(?:veya|yahut|ya\s+da|ve|ile)\b"
)

BELGE_KELIMELERI = {
    "kimlik", "pasaport", "belge", "belgesi",
    "gelir", "imza", "onay", "onayı",
    "dekont", "makbuz", "dilekçe",
    "sözleşme", "ruhsat", "form",
    "ikametgah", "ikametgâh", "beyanname"
}

ARAC_KELIMELERI = {
    "kart", "nakit", "telefon", "internet",
    "havale", "eft", "posta", "uygulama"
}

DURAK_KELIMELER = {
    "ve", "veya", "yahut", "ile", "ya", "da",
    "hem", "de", "bir", "için", "olarak",
    "gereklidir", "gerekir", "zorundadır",
    "zorunludur", "yapılabilir", "sunabilir",
    "yapmalıdır", "sunmalıdır"
}


def metin_normalize(metin):
    metin = unicodedata.normalize("NFC", metin)
    metin = tr_lower(metin)

    metin = re.sub(
        r"\bhem\s+([^.!?;]+?)\s+hem(?:\s+de)?\s+",
        r"\1 ve ",
        metin
    )

    return metin


def kelimeleri_cikar(metin):
    return re.findall(r"\b\w+\b", metin)


def ile_birliktelik_mi(sol, sag):

    if not sol or not sag:
        return False

    if sol[-1] in ARAC_KELIMELERI:
        return False

    sol_belge = sol[-1] in BELGE_KELIMELERI

    sag_belge = any(
        k in BELGE_KELIMELERI
        for k in sag[:2]
    )

    return sol_belge and sag_belge


def baglaclari_cikar(metin):

    metin = metin_normalize(metin)

    kayitlar = []

    cumleler = re.split(
        r"(?<!\d)[.!?;]|[.!?;](?!\d)|\n",
        metin
    )

    for cumle in cumleler:

        for eslesme in BAGLAC_DESENI.finditer(cumle):

            baglac = eslesme.group()

            sol = kelimeleri_cikar(
                cumle[:eslesme.start()]
            )[-3:]

            sag = kelimeleri_cikar(
                cumle[eslesme.end():]
            )[:3]

            if baglac == "ile":

                if not ile_birliktelik_mi(sol, sag):
                    continue

                tur = "VE"

            elif baglac == "ve":
                tur = "VE"

            else:
                tur = "VEYA"

            kayitlar.append({
                "baglac": baglac,
                "tur": tur,
                "sol_baglam": sol,
                "sag_baglam": sag
            })

    return kayitlar


def baglam_benzerligi(kelimeler1, kelimeler2):

    k1 = set(kelimeler1)
    k2 = set(kelimeler2)

    if not k1 or not k2:
        return 0.0

    return len(k1 & k2) / len(k1 | k2)


def baglac_benzerligi(kaynak, tahmin):

    dogrudan = (
        baglam_benzerligi(
            kaynak["sol_baglam"],
            tahmin["sol_baglam"]
        )
        +
        baglam_benzerligi(
            kaynak["sag_baglam"],
            tahmin["sag_baglam"]
        )
    ) / 2

    ters = (
        baglam_benzerligi(
            kaynak["sol_baglam"],
            tahmin["sag_baglam"]
        )
        +
        baglam_benzerligi(
            kaynak["sag_baglam"],
            tahmin["sol_baglam"]
        )
    ) / 2

    return max(dogrudan, ters)


def kritik_ogeleri_cikar(kayit):

    sozluk = BELGE_KELIMELERI | ARAC_KELIMELERI

    sol = [
        k for k in kayit["sol_baglam"]
        if k not in DURAK_KELIMELER
    ]

    sag = [
        k for k in kayit["sag_baglam"]
        if k not in DURAK_KELIMELER
    ]

    if not sol or not sag:
        return []

    if sol[-1] not in sozluk:
        return []

    if sag[0] not in sozluk:
        return []

    ogeler = [sol[-1], sag[0]]

    if len(sag) > 1 and sag[1] == "belgesi":
        ogeler.append(sag[1])

    return list(dict.fromkeys(ogeler))


def mantiksal_baglac_kontrolu(kaynak, tahmin):

    kaynak_kayitlar = baglaclari_cikar(kaynak)
    tahmin_kayitlar = baglaclari_cikar(tahmin)

    tahmin_kelimeler = set(
        kelimeleri_cikar(
            metin_normalize(tahmin)
        )
    )

    uyumsuzluklar = []

    for k in kaynak_kayitlar:

        adaylar = [
            (baglac_benzerligi(k, t), t)
            for t in tahmin_kayitlar
        ]

        en_yuksek = max(
            (skor for skor, _ in adaylar),
            default=0.0
        )

        if en_yuksek >= 0.5:

            en_iyi_adaylar = [
                t for skor, t in adaylar
                if skor == en_yuksek
            ]

            if all(
                t["tur"] != k["tur"]
                for t in en_iyi_adaylar
            ):
                uyumsuzluklar.append({
                    "kaynak": k,
                    "tahmin_adaylari": en_iyi_adaylar,
                    "benzerlik": en_yuksek,
                    "hata": "mantiksal_baglac_degisikligi"
                })

                continue

        kritik_ogeler = kritik_ogeleri_cikar(k)

        eksik_ogeler = [
            oge for oge in kritik_ogeler
            if oge not in tahmin_kelimeler
        ]

        if eksik_ogeler:

            uyumsuzluklar.append({
                "kaynak": k,
                "eksik_ogeler": eksik_ogeler,
                "hata": (
                    "alternatif_kaybi"
                    if k["tur"] == "VEYA"
                    else "zorunlu_oge_kaybi"
                )
            })

    return {
        "basarili": not bool(uyumsuzluklar),
        "kaynak_kayitlar": kaynak_kayitlar,
        "tahmin_kayitlar": tahmin_kayitlar,
        "uyumsuzluklar": uyumsuzluklar,
        "insan_kontrolu_gerekli": bool(uyumsuzluklar)
    }


if __name__ == "__main__":

    ornekler = [
        "Kimlik ve gelir belgesi gereklidir.",
        "Kimlik ile gelir belgesi gereklidir.",
        "Kimlik veya gelir belgesi gereklidir.",
        "Hem kimlik hem de pasaport gereklidir.",
        "Müşteri kart ile ödeme yapabilir."
    ]

    for metin in ornekler:
        print("\nMETIN:", metin)
        print("BAGLACLAR:", baglaclari_cikar(metin))
