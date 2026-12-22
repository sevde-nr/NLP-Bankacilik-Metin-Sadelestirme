
import re
import unicodedata

from sayi_normalizasyonu import tr_lower
from taraf_eylem_kontrolu import taraf_eylem_kontrolu
from mantiksal_baglac_kontrolu import mantiksal_baglac_kontrolu


KURALLAR = {
    "ceza_muafiyeti": [
        r"ceza(?:i şart)?\s+ödemeden",
        r"ceza(?:i şart)?\s+ödemeksizin",
        r"ceza(?:i şart)?\s+ödemeyip",
        r"ceza(?:i şart)?\s+ödeme\s+zorunluluğu\s+yok"
    ],

    "ceza_odeme": [
        r"ceza(?:i şart)?\s+ödeyerek",
        r"ceza(?:i şart)?\s+ödemek\s+zorunda",
        r"ceza(?:i şart)?\s+ödemelidir"
    ],

    "gerekce_muafiyeti": [
        r"gerekçe\s+göstermeden",
        r"gerekçe\s+göstermeksizin",
        r"gerekçe\s+göstermeyip",
        r"gerekçe\s+gösterme\s+zorunluluğu\s+yok"
    ],

    "gerekce_zorunlulugu": [
        r"gerekçe\s+göstererek",
        r"gerekçe\s+göstermek\s+zorunda",
        r"gerekçe\s+göstermelidir"
    ],

    "ucret_muafiyeti": [
        r"ücret\s+alınmaz",
        r"ücret\s+alınmayacaktır",
        r"ücret\s+talep\s+edilmez",
        r"ücret\s+talep\s+edilmeyecektir",
        r"ücret\s+ödemeden",
        r"ücret\s+ödemeksizin",
        r"ücretsiz"
    ],

    "ucret_alinmasi": [
        r"ücret\s+alınır",
        r"ücret\s+alınacaktır",
        r"ücret\s+talep\s+edilir",
        r"ücret\s+ödeyerek"
    ],

    "hak_izin": [
        r"\b\w+(?:abilir|ebilir)(?:ler|siniz|iz|im|sin)?\b",
        r"\b(?!olabilecek\b)\w+(?:abilecek|ebilecek)(?:tir|lerdir|siniz|iz|im|sin|ler)?\b",
        r"\b\w+(?:abilece|ebilece)(?:\u011fini|\u011fi|\u011fimiz|\u011finiz)\b",
        r"hakk\u0131\s+sakl\u0131d\u0131r",
        r"hakk(?:\u0131|\u0131n\u0131n)\s+(?:mahfuz|sakl\u0131)\s*(?:oldu\u011funu|olmas\u0131|oldu\u011fu|bulundu\u011funu|dur)?\b",
        r"hakk\u0131\s+mahfuzdur",
        r"hakk\u0131\s+bulunmaktad\u0131r",
        r"yetkisi\s+vard\u0131r",
        r"hakkına\s+sahip",
        r"hakkı\s+vardır",
        r"izin\s+verilir",
        r"yetkisine\s+sahip"
    ],

    "zorunluluk": [
        r"\b\w+(?:malı|meli)(?:dır|dir)?\b",
        r"zorundadır",
        r"zorunludur",
        r"yükümlüdür",
        r"mecburdur",
        r"gerekmektedir"
    ],

    "yasak": [
        r"\b\w+(?:amaz|emez)(?:ler)?\b",
        r"yasaktır",
        r"izin\s+verilmez",
        r"mümkün\s+değildir"
    ],

    "alt_sinir": [
        r"\ben\s+az\b",
        r"\basgari\b",
        r"\bminimum\b"
    ],

    "ust_sinir": [
        r"\ben\s+fazla\b",
        r"\bazami\b",
        r"\bmaksimum\b",
        r"\d[\d.,]*\s*(?:tl|usd|eur|ya\u015f|g\u00fcn|ay|y\u0131l|adet|taksit)?\s+(?:ve|veya)\s+alt\u0131\b(?!\s+(?:ay|g\u00fcn|y\u0131l|taksit|adet|ki\u015fi|tl)\b)"
    ],

    "son_tarih": [
        r"\ben\s+geç\b",
        r"\bson\s+tarih\b"
    ],

    "istisna": [
        r"\bhariç\b",
        r"\bdışında\b",
        r"\bistisna\b"
    ],

    "sinirli_kapsam": [
        r"\byalnızca\b",
        r"\bsadece\b"
    ],

    "banka_sorumlu": [
        r"banka\s+sorumludur",
        r"bankanın\s+sorumluluğundadır",
        r"banka\s+yükümlüdür"
    ],

    "musteri_sorumlu": [
        r"(?:müşteri|tüketici)\s+sorumludur",
        r"(?:müşteri|tüketici)nin\s+sorumluluğundadır",
        r"(?:müşteri|tüketici)\s+yükümlüdür"
    ]
}


CELISKI_CIFTLERI = [
    ("ceza_muafiyeti", "ceza_odeme"),
    ("gerekce_muafiyeti", "gerekce_zorunlulugu"),
    ("ucret_muafiyeti", "ucret_alinmasi"),
    ("hak_izin", "yasak"),
    ("hak_izin", "zorunluluk"),
    ("alt_sinir", "ust_sinir"),
    ("banka_sorumlu", "musteri_sorumlu")
]


def normalize_hukuki_metin(metin):
    metin = unicodedata.normalize("NFC", metin)
    metin = tr_lower(metin)
    metin = re.sub(r"\s+", " ", metin)

    return metin.strip()


def hukuki_ogeleri_cikar(metin):
    metin = normalize_hukuki_metin(metin)
    bulunan = {}

    for kategori, desenler in KURALLAR.items():
        eslesmeler = []

        for desen in desenler:
            eslesmeler.extend(
                re.findall(desen, metin)
            )

        if eslesmeler:
            bulunan[kategori] = sorted(
                set(eslesmeler)
            )

    return bulunan



def kisi_uyumsuzluklarini_bul(metin):

    metin = normalize_hukuki_metin(metin)
    hatalar = []

    cumleler = re.split(r"(?<!\d)[.!?;]|[.!?;](?!\d)", metin)

    for cumle in cumleler:

        if re.match(
            r"^\s*(?:banka|m\u00fc\u015fteri|t\u00fcketici|kefil|bor\u00e7lu|alacakl\u0131)(?=\s)",
            cumle
        ) and re.search(
            r"\b\w+(?:abiliriz|ebiliriz|abilirim|ebilirim)\s*$",
            cumle
        ):
            hatalar.append({
                "hata": "hukuki_kisi_uyumsuzlugu",
                "cumle": cumle.strip()
            })

    return hatalar


def hukuki_kontrol(kaynak, tahmin):
    kaynak_ogeler = hukuki_ogeleri_cikar(kaynak)
    tahmin_ogeler = hukuki_ogeleri_cikar(tahmin)

    kaynak_set = set(kaynak_ogeler)
    tahmin_set = set(tahmin_ogeler)

    eksik = sorted(kaynak_set - tahmin_set)
    yeni = sorted(tahmin_set - kaynak_set)

    celiskiler = []

    for a, b in CELISKI_CIFTLERI:
        if (
            a in kaynak_set
            and b not in kaynak_set
            and b in tahmin_set
        ):
            celiskiler.append({
                "kaynak": a,
                "tahmin": b
            })

        if (
            b in kaynak_set
            and a not in kaynak_set
            and a in tahmin_set
        ):
            celiskiler.append({
                "kaynak": b,
                "tahmin": a
            })

    toplam = len(kaynak_set)

    koruma_orani = (
        1.0 if toplam == 0
        else 1 - len(eksik) / toplam
    )

    taraf_sonucu = taraf_eylem_kontrolu(
        kaynak, tahmin
    )

    baglac_sonucu = mantiksal_baglac_kontrolu(
        kaynak, tahmin
    )

    kisi_uyumsuzluklari = {
        "kaynak": kisi_uyumsuzluklarini_bul(kaynak),
        "tahmin": kisi_uyumsuzluklarini_bul(tahmin)
    }

    inceleme = bool(
        kisi_uyumsuzluklari["kaynak"]
        or kisi_uyumsuzluklari["tahmin"]
        or
        eksik or yeni or celiskiler
        or not taraf_sonucu["basarili"]
        or not baglac_sonucu["basarili"]
    )

    return {
        "basarili": not inceleme,
        "koruma_orani": koruma_orani,
        "kaynak_ogeler": kaynak_ogeler,
        "tahmin_ogeler": tahmin_ogeler,
        "eksik": eksik,
        "yeni": yeni,
        "celiskiler": celiskiler,
        "kisi_uyumsuzluklari": kisi_uyumsuzluklari,
        "taraf_eylem": taraf_sonucu,
        "mantiksal_baglac": baglac_sonucu,
        "insan_kontrolu_gerekli": inceleme
    }
