import re
import unicodedata

VERSION = "2.7.0"

def normalize(metin):
    metin = metin.replace("\u0131", "i")
    metin = metin.replace("\u0130", "I")
    return "".join(
        c for c in unicodedata.normalize("NFKD", metin)
        if not unicodedata.combining(c)
    ).lower()

SAYI = (
    r"(?:\d+(?:[.,]\d+)*|"
    r"(?:on|yirmi|otuz|kirk|elli|altmis|yetmis|seksen|doksan)"
    r"(?:\s+(?:bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz))?|"
    r"bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|yuz|bin)"
)

KURALLAR = {
    "sure": (
        rf"\b{SAYI}\s*(?:\([^)]*\)\s*)?(?:is\s+)?"
        r"(?:gun|hafta|ay|yil|saat|dakika)\w*\b",
        r"\b(?:tarihinden itibaren|takvim yili)\b",
        r"\b(?:tarihine kadar|tarihe kadar|"
        r"odeme tarihinden|kapatilincaya kadar)\b",
        r"\b(?:en gec|en erken)\b",
    ),
    "tutar_oran": (
        r"%\s*\d+(?:[.,]\d+)*",
        r"\byuzde\s+" + SAYI,
        r"\d+(?:[.,]\d+)*\s*(?:tl|usd|eur|try)\b",
        r"\b(?:faiz orani|gecikme faizi|akdi faiz|"
        r"maliyeti kadar|garantorluk orani)\w*\b",
    ),
    "kosul": (
        r"\b(?:halinde|hallerde|takdirde|kosuluyla|"
        r"sartiyla|durumunda|duruminda|kaydi ile|kay­diyla)\b",
        r"\b(?:olursa|olmazsa|gerceklesirse)\b",
        r"\b\w+(?:ilirse|inirse|ilmazsa|inmazsa)\b",
        r"\b(?:talebiniz|onayiniz|mutabakat)\b",
    ),
    "yukumluluk": (
        r"\b(?:yukumludur|yukumludurler|"
        r"yukumluyuz|yukumluler|zorundadir|"
        r"mecburdur|mukellef\w*)\b",
        r"\b(?:kabul|taahhut|beyan)\s+"
        r"(?:ve\s+beyan\s+)?eder\w*\b",
        r"\b\w+(?:mekle|makla)\s+yukumlu\w*\b",
    ),
    "hak_yetki": (
        r"\b(?:hak|hakk\w*|haklar\w*|yetki\w*)\b",
        r"\b\w+(?:abilir|ebilir|abilecek|ebilecek)"
        r"(?:tir|siniz|sinizdir|iz|im|ler|sin)?\b",
    ),
    "kisitlama_yasak": (
        r"\b(?:yalnizca|sadece|haric\w*|"
        r"disinda\w*|istisna\w*|sinirli)\b",
        r"\b(?:yasaktir|kullanilamaz|edilemez)\b",
        r"\b\w+(?:meyecek|mayacak|emez|amaz)"
        r"(?:tir|siniz|iz|ler)?\b",
        r"\b(?:asmamak|gecmemek)\s+uzere\b",
    ),
    "sonuc": (
        r"\b\w+(?:ecektir|acaktir)\b",
        r"\b(?:uygulanir|iade edilir|sona erer|"
        r"baslanir|isletilir|talep edilir)\b",
    ),
}

ISLEM_DESENLERI = (
    r"\bhavale\s+islemi\b",
    r"\bkredi\s+basvurusu\b",
    r"\bkredi\s+kullanimi\b",
    r"\bhesap\s+acilisi\b",
    r"\bpara\s+cekimi\b",
    r"\bpara\s+cekme\s+islemi\b",
    r"\bkart\s+yenileme\b",
    r"\blimit\s+artirimi\b",
    r"\bborc\s+yapilandirma\b",
    r"\bucret\s+iadesi\b",
    r"\bhesap\s+kapatma\b",
    r"\bpara\s+transferi\b",
)

KORUNAN_DESENLER = (
    r"\b(?:[A-Za-z]\.){2,}",
    r"\b(?:vb|vs|bkz|md|no|dr|prof|sn)\.",
    r"\b\d+(?:\.\d+)+\.?",
    r"(?:https?://|www\.\s*)[^\s,;()]+",
    r"\b\d+\.(?=\s*\d)",
)

def cumle_araliklari(metin):
    norm = normalize(metin)
    korunan = set()

    for desen in KORUNAN_DESENLER:
        for m in re.finditer(desen, norm):
            son = m.end()

            if desen.startswith("(?:https"):
                while son > m.start() and norm[son-1] in ".!?":
                    son -= 1

            korunan.update(range(m.start(), son))

    bas = 0
    derinlik = 0

    for i, c in enumerate(metin):
        if c in "([":
            derinlik += 1
        elif c in ")]":
            derinlik = max(0, derinlik - 1)

        if c not in ".!?":
            continue

        if i in korunan or derinlik:
            continue

        if i + 1 < len(metin) and not metin[i+1].isspace():
            continue

        if metin[bas:i+1].strip():
            yield bas, i+1

        bas = i+1

    if metin[bas:].strip():
        yield bas, len(metin)

def kritik_cikar(metin):
    if not isinstance(metin, str):
        raise TypeError("Metin str olmali")

    kritik = {}
    kanitlar = []
    gorulen = set()
    eslesmeyen = []

    def ekle(kategori, bas, son, desenler):
        parca = metin[bas:son]

        bas += len(parca) - len(parca.lstrip())
        son -= len(parca) - len(parca.rstrip())

        kaynak = metin[bas:son]

        if not kaynak:
            return

        anahtar = (kategori, kaynak)

        if anahtar in gorulen:
            return

        gorulen.add(anahtar)

        kritik.setdefault(kategori, []).append(kaynak)

        kanitlar.append({
            "kategori": kategori,
            "metin": kaynak,
            "baslangic": bas,
            "bitis": son,
            "eslesen_kurallar": desenler,
            "kaynak_tabanli": True
        })

    for bas, son in cumle_araliklari(metin):
        kaynak = metin[bas:son]
        norm = normalize(kaynak)
        bulundu = False

        for kategori, desenler in KURALLAR.items():
            eslesen = [
                d for d in desenler
                if re.search(d, norm)
            ]

            if eslesen:
                ekle(kategori, bas, son, eslesen)
                bulundu = True

        # Islem kategorisinde tam cumle yerine
        # yalnizca kaynakta gecen islem adini al.
        # Baglam kaniti ayrica korunur.
        for desen in ISLEM_DESENLERI:
            for m in re.finditer(desen, norm):
                if len(norm) == len(kaynak):
                    ekle(
                        "islem",
                        bas + m.start(),
                        bas + m.end(),
                        [desen]
                    )
                    bulundu = True

        if not bulundu:
            eslesmeyen.append({
                "baslangic": bas,
                "bitis": son,
                "metin": kaynak.strip()
            })

    return {
        "kritik_bilgiler": kritik,
        "kanitlar": kanitlar,
        "kategori_sayisi": len(kritik),
        "madde_sayisi": sum(
            len(v) for v in kritik.values()
        ),
        "eslesmeyen_cumleler": eslesmeyen,
        "inceleme_gerekli": True
    }

