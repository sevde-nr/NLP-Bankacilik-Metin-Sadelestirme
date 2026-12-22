
import re
import unicodedata

from datetime import date
from decimal import Decimal, InvalidOperation
from collections import Counter


BIRLER = {
    "sıfır": 0, "bir": 1, "iki": 2,
    "üç": 3, "dört": 4, "beş": 5,
    "altı": 6, "yedi": 7, "sekiz": 8,
    "dokuz": 9
}

ONLAR = {
    "on": 10, "yirmi": 20, "otuz": 30,
    "kırk": 40, "elli": 50, "altmış": 60,
    "yetmiş": 70, "seksen": 80, "doksan": 90
}

CARPANLAR = {
    "bin": 1000,
    "milyon": 1000000,
    "milyar": 1000000000
}

SAYI_KELIMELERI = (
    set(BIRLER) | set(ONLAR) |
    set(CARPANLAR) | {"yüz"}
)

EKLER = (
    r"(?:dır|dir|dur|dür|tır|tir|tur|tür|"
    r"ydı|ydi|ydu|ydü|"
    r"dı|di|du|dü|tı|ti|tu|tü)"
)

BIRIMLER = (
    "iş günü", "takvim günü",
    "gün", "hafta", "ay", "yıl",
    "saat", "dakika", "saniye",
    "tl", "usd", "eur",
    "dolar", "euro", "kuruş"
)

TARIH_DESENI = (
    r"(?<![\d.,])"
    r"(?P<gun>\d{1,2})"
    r"(?P<ayirici>[./-])"
    r"(?P<ay>\d{1,2})"
    r"(?P=ayirici)"
    r"(?P<yil>\d{4})"
    r"(?!\d)"
)


def tr_lower(metin):

    return (
        metin.replace("I", "ı")
        .replace("İ", "i")
        .lower()
    )


def yaziyi_sayiya_cevir(metin):

    toplam = 0
    grup = 0

    for kelime in tr_lower(metin).split():

        if kelime in BIRLER:
            grup += BIRLER[kelime]

        elif kelime in ONLAR:
            grup += ONLAR[kelime]

        elif kelime == "yüz":
            grup = max(grup, 1) * 100

        elif kelime in CARPANLAR:
            toplam += (
                max(grup, 1)
                * CARPANLAR[kelime]
            )
            grup = 0

        else:
            raise ValueError(
                "Bilinmeyen sayı: " + kelime
            )

    return toplam + grup


def rakam_normalize(deger):

    deger = deger.strip()

    if re.fullmatch(
        r"\d{1,3}(?:\.\d{3})+(?:,\d+)?",
        deger
    ):
        deger = deger.replace(".", "")

    deger = deger.replace(",", ".")

    return format(
        Decimal(deger).normalize(),
        "f"
    )


def normalize_metin(metin):

    metin = unicodedata.normalize(
        "NFC", metin
    )

    metin = tr_lower(metin)

    metin = metin.replace("’", "'")

    # Para birimi ve eklerinin normalizasyonu.

    metin = re.sub(
        rf"\btürk lirası(?:{EKLER})?\b",
        "tl",
        metin
    )

    metin = re.sub(
        rf"\blira(?:{EKLER})?\b|₺",
        "tl",
        metin
    )

    # Yuzde ve binde ifadelerinde sayi ekleri.

    kelimeler = "|".join(
        sorted(
            SAYI_KELIMELERI,
            key=len,
            reverse=True
        )
    )

    oran_ek_deseni = (
        rf"\b(yüzde|binde)\s+"
        rf"((?:{kelimeler})"
        rf"(?:\s+(?:{kelimeler}))*)"
        rf"{EKLER}\b"
    )

    metin = re.sub(
        oran_ek_deseni,
        lambda m: (
            m.group(1) + " " + m.group(2)
        ),
        metin
    )

    # Yazili sayilarin rakama donusturulmesi.

    sayi_deseni = (
        rf"\b(?:{kelimeler})"
        rf"(?:\s+(?:{kelimeler}))*\b"
    )

    def donustur(eslesme):

        ifade = eslesme.group()

        # Distinguish the number six from a lower-bound expression.
        if ifade == "alt\u0131":

            oncesi = metin[:eslesme.start()]
            sonrasi = metin[eslesme.end():]

            if re.search(
                r"\b(?:ve|veya|yahut)\s+$",
                oncesi
            ) and not re.match(
                r"\s+(?:" + "|".join(
                    re.escape(b)
                    for b in set(BIRIMLER) | {
                        "taksit", "adet", "kez", "defa",
                        "i\u015flem", "ki\u015fi", "belge",
                        "ba\u015fvuru", "hesap"
                    }
                ) + r")\b",
                sonrasi
            ):
                return ifade

            if re.search(
                r"\b(?:imza|kay\u0131t|kontrol|g\u00fcvence|teminat|koruma)\s+$",
                oncesi
            ):
                return ifade

        if ifade == "bir":

            sonrasi = metin[eslesme.end():]

            birim_deseni = "|".join(
                re.escape(b)
                for b in sorted(
                    BIRIMLER,
                    key=len,
                    reverse=True
                )
            )

            if not re.match(
                rf"\s+(?:{birim_deseni})"
                rf"(?:{EKLER})?\b",
                sonrasi
            ):

                oncesi = metin[
                    :eslesme.start()
                ]

                if not re.search(
                    r"(?:yüzde|binde)\s+$",
                    oncesi
                ):
                    return ifade

        return str(
            yaziyi_sayiya_cevir(ifade)
        )

    metin = re.sub(
        sayi_deseni,
        donustur,
        metin
    )

    metin = re.sub(
        r"\byüzde\s+", "%", metin
    )

    metin = re.sub(
        r"\bbinde\s+", "‰", metin
    )

    metin = re.sub(
        r"([%‰])\s+", r"\1", metin
    )

    # Sayidan sonra gelen birimlerin ekleri.

    birim_deseni = "|".join(
        re.escape(b)
        for b in sorted(
            BIRIMLER,
            key=len,
            reverse=True
        )
    )

    metin = re.sub(
        rf"(\d)\s+({birim_deseni})"
        rf"'?{EKLER}\b",
        r"\1 \2",
        metin
    )

    # Sayilara kesme isaretiyle eklenen
    # bildirme ve gecmis zaman ekleri.

    metin = re.sub(
        rf"(?<=\d)'{EKLER}\b",
        "",
        metin
    )

    return metin


def kritik_sayilari_cikar(metin):

    metin = normalize_metin(metin)

    birim_deseni = "|".join(
        re.escape(b)
        for b in sorted(
            BIRIMLER,
            key=len,
            reverse=True
        )
    )

    # Tarihler normal sayilardan once aranir.

    desen = (
        rf"(?P<tarih>{TARIH_DESENI})"
        r"|"
        r"(?:(?P<oran>[%‰])\s*)?"
        r"(?P<sayi>\d+(?:[.,]\d+)*)"
        rf"(?:\s*(?P<birim>"
        rf"{birim_deseni}"
        r")\b)?"
    )

    sonuclar = []

    for eslesme in re.finditer(
        desen, metin
    ):

        if eslesme.group("tarih"):

            try:

                tarih = date(
                    int(eslesme.group("yil")),
                    int(eslesme.group("ay")),
                    int(eslesme.group("gun"))
                )

                sonuclar.append(
                    (tarih.isoformat(), "tarih")
                )

            except ValueError:

                sonuclar.append((
                    eslesme.group("tarih"),
                    "gecersiz_tarih"
                ))

            continue

        ham_sayi = eslesme.group("sayi")

        try:

            sayi = rakam_normalize(
                ham_sayi
            )

        except (InvalidOperation, ValueError):

            sonuclar.append((
                ham_sayi,
                "gecersiz_sayi"
            ))

            continue

        oran = eslesme.group("oran") or ""
        birim = eslesme.group("birim") or ""

        if oran:
            birim = oran

        # Esdeger para birimlerinin birlestirilmesi.

        birim = {
            "dolar": "usd",
            "euro": "eur"
        }.get(birim, birim)

        sonuclar.append(
            (sayi, birim)
        )

    return sonuclar


# ---------------------------------------------------------------
# V2.4: Baglamli sayisal kontrol.
#
# normalize_metin ve kritik_sayilari_cikar bilincli olarak
# degistirilmedi; NLI ve kategori modulleri bunlari kullanir.
# Asagidaki islevleri yalnizca sayisal_kontrol kullanir.
# ---------------------------------------------------------------

# Sayidan hemen sonra gelen birimler, Turkce ekleriyle birlikte.
# "ayri", "ayni", "yildiz" gibi kelimeler birim sayilmaz.

BIRIM_BICIMLERI = (
    ("iş günü", r"iş\s+gün\w*"),
    ("takvim günü", r"takvim\s+gün\w*"),
    ("gün", r"gün(?!c|eş|ah)\w*"),
    ("hafta", r"hafta\w*"),
    ("ay", r"ay(?!r|n|k|dın|ar|ak)\w*"),
    ("yıl", r"yıl(?!dız|dırım|maz|an)\w*"),
    ("saat", r"saat\w*"),
    ("dakika", r"dakika\w*"),
    ("saniye", r"saniye\w*"),
    ("tl", r"tl"),
    ("usd", r"usd|(?:abd\s+)?dolar\w*"),
    ("eur", r"eur|euro\w*|avro\w*"),
    ("kuruş", r"kuruş\w*")
)

BIRIM_BICIMI = "|".join(
    f"(?:{desen})" for _, desen in BIRIM_BICIMLERI
)

BUYUK_HARF = "A-ZÇĞİÖŞÜÂÎÛ"

MADDE_YAZILI = re.compile(
    r"^\s*(?:MADDE|Madde)\s+"
    r"(?P<no>\d{1,3}(?:\.\d{1,3}){0,4})"
    r"(?:\s*[.:)\-–—]\s*|\s+)"
    rf"(?=[•“\"(]?\s*[{BUYUK_HARF}])"
)

MADDE_NUMARALI = re.compile(
    r"^\s*(?P<no>\d{1,2}(?:\.\d{1,2}){0,4})"
    r"\s*[.)\-–—]\s*"
    rf"(?=[•“\"(]?\s*[{BUYUK_HARF}])"
)

# Bu kelimeler geliyorsa bastaki sayi bir miktar, tarih
# veya atif olabilir; madde numarasi kabul edilmez.

MADDE_OLAMAZ = re.compile(
    rf"[•“\"(]?\s*(?:(?:{BIRIM_BICIMI}|türk\s+lira\w*|lira\w*)\b|"
    r"(?:ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|"
    r"eylül|ekim|kasım|aralık)\s+(?:\d{4}|tarih\w*)\b|"
    r"(?:sayılı|madde\w*|fıkra\w*|ben[td]\w*|"
    r"tarih\w*|taksit\w*|puan\w*|kişi\w*|"
    r"derece\w*|sınıf\w*|dönem\w*|kademe\w*|"
    r"bin|milyon|milyar)\b)"
)

SAYI_KELIMESI_SIRALI = sorted(
    SAYI_KELIMELERI, key=len, reverse=True
)

YAZILI_SAYI = (
    rf"(?:{'|'.join(SAYI_KELIMESI_SIRALI)})"
    rf"(?:\s+(?:{'|'.join(SAYI_KELIMESI_SIRALI)}))*"
)

RAKAMLI_PARANTEZ = re.compile(
    r"(?:(?P<oran>[%‰]|\byüzde\b|\bbinde\b)\s*)?"
    r"(?<![\d.,/])(?P<sayi>\d+(?:[.,]\d+)*)\.?"
    rf"(?:\s*(?P<birim>{BIRIM_BICIMI})\b(?:'\w+)?)?"
    r"(?P<parantez>\s*\((?P<ic>[^()]{1,80})\))"
)

YAZILI_PARANTEZ = re.compile(
    rf"(?:\b(?P<oran>yüzde|binde)\s+)?\b(?P<sayi>{YAZILI_SAYI})"
    r"(?P<parantez>\s*\(\s*(?P<ic_oran>[%‰])?\s*"
    r"(?P<ic>\d+(?:[.,]\d+)*)\s*\))"
)

ORAN_ISARETI = {
    "yüzde": "%", "binde": "‰", "%": "%", "‰": "‰", None: None
}


def madde_no_ayir(metin):
    """Metin basindaki madde numarasini ayirir.

    Donus: (madde_no veya None, numarasiz govde).
    Emin olunamayan sayi govdede birakilir ve kritik sayilir.
    """

    metin = unicodedata.normalize("NFC", metin)

    for desen in (MADDE_YAZILI, MADDE_NUMARALI):

        eslesme = desen.match(metin)

        if not eslesme:
            continue

        govde = metin[eslesme.end():]

        if MADDE_OLAMAZ.match(tr_lower(govde)):
            return None, metin

        return eslesme.group("no"), govde

    return None, metin


def birim_bul(ifade):

    ifade = ifade.strip()

    for birim, desen in BIRIM_BICIMLERI:
        if re.fullmatch(desen, ifade):
            return birim

    return None


def kelimeyi_bol(kelime):
    """Bitisik yazimi ("onbes") ve sira ekini ("yedinci") cozer."""

    adaylar = [kelime]

    sira = re.search(r"([ıiuü]?)nc[ıiuü]$", kelime)

    if sira:
        adaylar += [kelime[:sira.start()],
                    kelime[:sira.start()] + sira.group(1)]

        if kelime == "dördüncü":
            adaylar.append("dört")

    def bol(kalan):

        if not kalan:
            return []

        for parca in SAYI_KELIMESI_SIRALI:
            if kalan.startswith(parca):
                devam = bol(kalan[len(parca):])
                if devam is not None:
                    return [parca] + devam

        return None

    for aday in adaylar:
        sonuc = bol(aday) if aday else None
        if sonuc:
            return sonuc

    return None


def yazili_deger(ifade):
    """Tamami sayi kelimesi olan ifadenin degeri, yoksa None."""

    kelimeler = []

    for kelime in ifade.split():

        parcalar = kelimeyi_bol(kelime)

        if not parcalar:
            return None

        kelimeler += parcalar

    if not kelimeler:
        return None

    return Decimal(yaziyi_sayiya_cevir(" ".join(kelimeler)))


def rakam_degeri(ifade):

    try:
        return Decimal(rakam_normalize(ifade))

    except (InvalidOperation, ValueError):
        return None


def yazim_birlestir(metin):
    """Anlami degistirmeyen yazim farklarini giderir."""

    metin = tr_lower(unicodedata.normalize("NFC", metin))

    metin = metin.replace("’", "'").replace("₺", " tl ")

    metin = re.sub(r"\bişgün(?=\w*)", "iş gün", metin)

    return re.sub(
        r"\b(?:türk\s+liras\w*|lira\w*)(?:'\w+)?",
        "tl",
        metin
    )


def parantezleri_coz(metin):
    """Ayni bilginin parantezli tekrarini tek bilgiye indirir.

    30 (otuz) gun   -> 30 gun
    30 (yirmi) gun  -> celiski olarak bildirilir, metin degismez
    1 yil (on iki ay), 5 (iki taksit) -> bagimsiz bilgi, degismez
    30 (30) gun     -> yalnizca rakam; tekrar oldugu varsayilmaz
    """

    birlesen = []
    celiskiler = []

    def rakamli(m):

        ham = m.group()
        dis = rakam_degeri(m.group("sayi"))

        if dis is None:
            return ham

        ic = m.group("ic").strip()

        oran = re.match(r"(yüzde|binde)\s+", ic)
        ic_oran = oran.group(1) if oran else None

        if oran:
            ic = ic[oran.end():]

        ic_birim = None

        birim = re.search(rf"\s+({BIRIM_BICIMI})$", ic)

        if birim:
            ic_birim = birim_bul(birim.group(1))
            ic = ic[:birim.start()]

        deger = yazili_deger(ic)

        if deger is None:
            return ham

        dis_oran = ORAN_ISARETI[m.group("oran")]
        ic_oran = ORAN_ISARETI[ic_oran]
        dis_birim = birim_bul(m.group("birim") or "")

        oran_uyumlu = ic_oran is None or ic_oran == dis_oran

        birim_uyumlu = (
            ic_birim is None
            or dis_birim is None
            or ic_birim == dis_birim
        )

        if deger == dis and oran_uyumlu and birim_uyumlu:

            birlesen.append(ham.strip())

            ek = (
                " " + ic_birim
                if ic_birim and not dis_birim else ""
            )

            return ham[:m.start("parantez") - m.start()] + ek

        # Deger de birim de farkliysa ayri bir bilgidir.

        bagimsiz = deger != dis and (
            (ic_birim is not None and ic_birim != dis_birim)
            or (ic_oran is not None and ic_oran != dis_oran)
        )

        if not bagimsiz:
            celiskiler.append(ham.strip())

        return ham

    def yazili(m):

        ham = m.group()
        dis = yazili_deger(m.group("sayi"))
        ic = rakam_degeri(m.group("ic"))

        if dis is None or ic is None:
            return ham

        ic_oran = m.group("ic_oran")

        if ic_oran and ic_oran != ORAN_ISARETI[m.group("oran")]:
            return ham

        if dis != ic:
            celiskiler.append(ham.strip())
            return ham

        birlesen.append(ham.strip())

        return ham[:m.start("parantez") - m.start()]

    metin = RAKAMLI_PARANTEZ.sub(rakamli, metin)
    metin = YAZILI_PARANTEZ.sub(yazili, metin)

    return metin, birlesen, celiskiler


# ---------------------------------------------------------------
# Ay adi iceren tarihler.
# ---------------------------------------------------------------

AYLAR = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4,
    "mayıs": 5, "haziran": 6, "temmuz": 7, "ağustos": 8,
    "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12
}

AY_GOVDELERI = {**AYLAR, "ocağ": 1, "aralığ": 12}

# Gunluk dilde baska anlami da olan ay adlari.

BELIRSIZ_AYLAR = {1, 10, 12}

# Yilsiz tarihte 29 Subat gecerlidir; yil varsayilmaz.

AY_GUNLERI = (0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

# Ozgun metinde buyuk harfle yazilmis ay adini gosterir.
# Metin kucuk harfe cevrildiginde bu bilgi kaybolmasin diye
# gecici olarak eklenir.

AY_ISARETI = "\ue000"

AY_DESENI = (
    rf"(?P<isaret>{AY_ISARETI})?"
    rf"(?P<ay>{'|'.join(sorted(AY_GOVDELERI, key=len, reverse=True))})"
    r"(?P<ek>'\w+|y?[aeıiuü]|n?[ıiuü]n|[dt][ae]n?|"
    r"[ıiuü]n[dt][ae]n?|[ıiuü]n[ae]|[dt][ıiuü]r)?\b"
)

# 1500 TL gibi bir miktar yil sayilmaz.

YIL_DESENI = (
    r"(?P<yil>(?:1[89]|2[01])\d{2})(?!\d|[.,]\d)"
    r"(?!\s*(?:tl|usd|eur|dolar|euro|avro|kuruş|"
    r"adet|mm|cm|metre|puan|kişi)\w*)"
)

AYLI_TARIH = re.compile(
    r"(?<![\d.,/%‰])"
    r"(?:(?P<ilk_gun>\d{1,2})(?:'\w+)?"
    r"\s*(?P<baglac>[-–—]|\b(?:ile|ila|ilâ|ve|veya)\b)\s*)?"
    r"(?P<gun>\d{1,2})(?:\.?\s+|\s*[-/.]\s*)"
    + AY_DESENI
    + rf"(?:(?:\s+|\s*[-/.]\s*){YIL_DESENI})?"
)

AY_VE_YIL = re.compile(
    r"(?<!\w)" + AY_DESENI + r"\s+" + YIL_DESENI
)

YALNIZ_AY = re.compile(
    r"(?<!\w)" + AY_DESENI
    + r"\s+(?:(?P<ayi>ay(?:ı|ını|ının|ına|ında|ından|ıdır|lar\w*)?)"
    r"|(?:son|baş|orta)(?:u|ı|una|ına|unda|ında|undan|ından|"
    r"sı|sına|sında|sından))\b"
)

# "ocak, subat ve mart aylarinda" listesinin onceki ogeleri

ONCEKI_AY = re.compile(
    r"(?<!\w)" + AY_DESENI + r"\s*(?:,|\b(?:ve|veya|ile|ila)\b)\s*$"
)

# "haziran ayinin on besinci gunu". normalize_metin "on besinci"
# ifadesini "10 besinci" yaptigi icin iki parca birlikte okunur.

AYIN_GUNU = re.compile(
    r"(?<!\w)" + AY_DESENI + r"\s+ayının\s+"
    r"(?:(?P<onluk>\d{1,2}\s+)?(?P<sira>[^\W\d]+nc[ıiuü])\s+gün\w*"
    r"|(?P<gun>\d{1,2})(?:'\w+|\.?\s+gün\w*))"
)

TARIH_IPUCU_SONRA = re.compile(
    r"(?:'\w+)?\s*(?:tarih\w*|günü\w*|itibar\w*|saat\w*|"
    r"pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar)\b"
)

# "2 Ekim makinesi", "5 Aralik birakilir" tarih degildir.

TARIH_DISI_SONRA = re.compile(
    r"\s*(?:makine\w*|bırak\w*|bulun\w*|alet\w*|"
    r"adet\w*|tane\w*)\b"
)

TARIH_IPUCU_ONCE = re.compile(r"\btarih\w*\s*:?\s*$")


def aylari_isaretle(metin):
    """Ozel ad gibi yazilmis ay adlarini isaretler.

    Cumle basindaki veya tamami buyuk harfli kelime
    ayirt edici olmadigi icin isaretlenmez.
    """

    adlar = "|".join(
        ad[0].upper() + ad[1:] for ad in AY_GOVDELERI
    )

    sayi = "|".join(SAYI_KELIMESI_SIRALI)

    return re.sub(
        rf"(?:(?<=[\d)])[ .\-/]*|\b(?i:{sayi})\s+|"
        rf"(?<=[a-zçğıöşü,])\s+)(?=(?:{adlar})(?:\b|[a-zçğıöşü]))",
        lambda m: m.group() + AY_ISARETI,
        metin
    )


def ay_tarihi(gun, ay, yil=None):
    """Gecerliligi denetlenmis (deger, birim) uretir."""

    if yil:

        try:
            return date(yil, ay, gun).isoformat(), "tarih"

        except ValueError:
            return f"{yil}-{ay:02}-{gun:02}", "gecersiz_tarih"

    # Yil yoksa yil eklenmez: --12-21

    gecerli = 1 <= gun <= AY_GUNLERI[ay]

    return (
        f"--{ay:02}-{gun:02}",
        "yilsiz_tarih" if gecerli else "gecersiz_tarih"
    )


def ayli_tarihleri_bul(metin, kabul=frozenset()):
    """Ay adi iceren tarihleri bulur.

    kabul: karsi metinde tarih oldugu kesinlesmis (gun, ay) ciftleri.
    Donus: (ogeler, tarih oldugu kesinlesmeyen (gun, ay) ciftleri)
    """

    bulunan = []
    belirsiz = []
    dolu = []

    def ekle(oge, bas, son):
        bulunan.append({
            "oge": oge, "atif": False, "bas": bas, "son": son
        })

    for m in AYLI_TARIH.finditer(metin):

        gun = int(m.group("gun"))
        ay = AY_GOVDELERI[m.group("ay")]
        yil = int(m.group("yil")) if m.group("yil") else None

        kesin = (
            yil is not None
            or ay not in BELIRSIZ_AYLAR
            or (
                m.group("isaret")
                and not TARIH_DISI_SONRA.match(metin, m.end())
            )
            or (m.group("ek") or "").startswith("'")
            or TARIH_IPUCU_SONRA.match(metin, m.end())
            or TARIH_IPUCU_ONCE.search(metin[:m.start()])
            or (gun, ay) in kabul
        )

        if not kesin:
            belirsiz.append((gun, ay))
            continue

        # "15-20 Aralik 2026": ay ve yil iki gun icin ortaktir.

        bas = m.start("gun")

        if m.group("ilk_gun"):

            ilk = int(m.group("ilk_gun"))

            # "madde 3 ve 21 Aralik" ifadesindeki 3 gun degildir.

            bagimsiz = (
                ATIF_ONCESI.search(metin[:m.start()])
                or (
                    m.group("baglac") in ("ve", "veya")
                    and not 1 <= ilk <= AY_GUNLERI[ay]
                )
            )

            if not bagimsiz:
                bas = m.start()
                ekle(
                    ay_tarihi(ilk, ay, yil),
                    m.start("ilk_gun"), m.end("ilk_gun")
                )

        ekle(ay_tarihi(gun, ay, yil), m.start("gun"), m.end())
        dolu.append((bas, m.end()))

    def bos(m):
        return all(
            m.end() <= bas or m.start() >= son for bas, son in dolu
        )

    for m in AYIN_GUNU.finditer(metin):

        if m.group("gun"):
            gun = int(m.group("gun"))

        else:
            deger = yazili_deger(m.group("sira"))

            if deger is None:
                continue

            gun = int(deger) + int(m.group("onluk") or 0)

        if bos(m):
            ekle(
                ay_tarihi(gun, AY_GOVDELERI[m.group("ay")]),
                m.start(), m.end()
            )
            dolu.append((m.start(), m.end()))

    for m in AY_VE_YIL.finditer(metin):

        if bos(m):
            ay = AY_GOVDELERI[m.group("ay")]
            ekle(
                (f"{m.group('yil')}-{ay:02}", "ay_ve_yil"),
                m.start(), m.end()
            )
            dolu.append((m.start(), m.end()))

    for m in YALNIZ_AY.finditer(metin):

        ay = AY_GOVDELERI[m.group("ay")]

        kesin = (
            m.group("ayi")
            or ay not in BELIRSIZ_AYLAR
            or m.group("isaret")
        )

        if kesin and bos(m):
            ekle((f"--{ay:02}", "ay_adi"), m.start(), m.end())

            onceki = (
                ONCEKI_AY.search(metin[:m.start()])
                if (m.group("ayi") or "").startswith("aylar")
                else None
            )

            while onceki:
                ekle(
                    (f"--{AY_GOVDELERI[onceki.group('ay')]:02}",
                     "ay_adi"),
                    onceki.start(), onceki.end("ay")
                )
                onceki = ONCEKI_AY.search(metin[:onceki.start()])

    return bulunan, belirsiz


SAYI_VEYA_TARIH = re.compile(
    rf"(?P<tarih>{TARIH_DESENI})"
    r"|"
    r"(?:(?P<oran>[%‰])\s*)?"
    r"(?P<sayi>\d+(?:[.,]\d+)*)"
    rf"(?:\s*(?P<birim>{BIRIM_BICIMI})\b)?"
)

ATIF_SONRASI = re.compile(
    r"(?:/\w+)?\s*(?:\([^()]{1,20}\)\s*)?sayılı\b|"
    r"(?:/\w+)?\s*\.?\s*madde(?:s\w*|y\w*|n\w*)?\b|"
    r"\s*\.?\s*(?:fıkra|bend|bent)\w*"
)

ATIF_ONCESI = re.compile(
    r"(?:\bmadde\s+|\bsayı\s*:?\s*(?:\d+/)?)$"
)


def sayisal_ogeler(metin, kabul=frozenset()):
    """Normalize metindeki sayilari birim ve atif bilgisiyle verir."""

    metin = normalize_metin(metin)

    ogeler, _ = ayli_tarihleri_bul(metin, kabul)

    # Tarihe ait rakamlar ikinci kez sayi olarak alinmaz.

    maskeli = metin

    for oge in ogeler:
        maskeli = (
            maskeli[:oge["bas"]]
            + " " * (oge["son"] - oge["bas"])
            + maskeli[oge["son"]:]
        )

    for m in SAYI_VEYA_TARIH.finditer(maskeli):

        atif = False

        if m.group("tarih"):

            try:
                deger = date(
                    int(m.group("yil")),
                    int(m.group("ay")),
                    int(m.group("gun"))
                ).isoformat()
                birim = "tarih"

            except ValueError:
                deger = m.group("tarih")
                birim = "gecersiz_tarih"

        else:

            try:
                deger = rakam_normalize(m.group("sayi"))
                birim = (
                    m.group("oran")
                    or birim_bul(m.group("birim") or "")
                    or ""
                )

            except (InvalidOperation, ValueError):
                deger = m.group("sayi")
                birim = "gecersiz_sayi"

            atif = birim in ("", "gecersiz_sayi") and bool(
                ATIF_SONRASI.match(metin, m.end())
                or ATIF_ONCESI.search(metin[:m.start()])
            )

        ogeler.append({
            "oge": (deger, birim),
            "atif": atif,
            "bas": m.start(),
            "son": m.end()
        })

    ogeler.sort(key=lambda o: o["bas"])

    # Sayinin hangi bilgiye ait oldugunu gosteren, ayni cumledeki
    # yakin kelimeler.

    for i, oge in enumerate(ogeler):

        onceki = ogeler[i - 1]["son"] if i else 0

        sonraki = (
            ogeler[i + 1]["bas"]
            if i + 1 < len(ogeler) else len(metin)
        )

        sol = re.split(
            r"[.!?;\n]", metin[onceki:oge["bas"]]
        )[-1]

        sag = re.split(
            r"[.!?;\n]", metin[oge["son"]:sonraki]
        )[0]

        oge["baglam"] = {
            kelime[:5]
            for kelime in (
                re.findall(r"[^\W\d]+", sol)[-8:]
                + re.findall(r"[^\W\d]+", sag)[:4]
            )
            if len(kelime) > 2
        }

    return ogeler


def yer_degisen_sayilar(kaynak_ogeler, tahmin_ogeler):
    """Ayni birimli sayilarin birbirinin yerine gecmesini bulur.

    Sira degismemisse uyari verilmez. Sira degismisse, sayinin
    tahmindeki baglami kaynakta baska bir sayinin baglamina en az
    kendi baglami kadar benziyorsa yer degisikligi bildirilir.
    """

    def grupla(ogeler):

        gruplar = {}

        for o in ogeler:
            if o["oge"][1]:
                gruplar.setdefault(o["oge"][1], []).append(o)

        return gruplar

    def benzerlik(a, b):

        birlesim = a["baglam"] | b["baglam"]

        if not birlesim:
            return 0.0

        return len(a["baglam"] & b["baglam"]) / len(birlesim)

    k_grup = grupla(kaynak_ogeler)
    t_grup = grupla(tahmin_ogeler)

    bulunan = []

    for birim, tahminler in t_grup.items():

        kaynaklar = k_grup.get(birim, [])

        if (
            len({o["oge"] for o in kaynaklar}) < 2
            or [o["oge"] for o in kaynaklar]
            == [o["oge"] for o in tahminler]
        ):
            continue

        for t in tahminler:

            kendi = [
                benzerlik(k, t) for k in kaynaklar
                if k["oge"] == t["oge"]
            ]

            diger = [
                (benzerlik(k, t), k["oge"]) for k in kaynaklar
                if k["oge"] != t["oge"]
            ]

            if not kendi or not diger:
                continue

            en_yakin = max(diger)

            if en_yakin[0] > 0 and en_yakin[0] >= max(kendi):
                bulunan.append((t["oge"], en_yakin[1]))

    return bulunan


def ardisik_tekrari_at(metin):
    """Art arda birebir yinelenen cumleyi bire indirir.

    Yalnizca en az dort kelimelik, araya baska hukum girmeyen
    ayni cumle gereksiz tekrar sayilir.
    """

    parcalar = re.split(
        r"((?<!\d)[.!?]|[.!?](?!\d)|\n)", metin
    )

    sonuc = []
    onceki = None

    for i in range(0, len(parcalar), 2):

        kelimeler = re.findall(r"[\w%‰]+", parcalar[i])

        if len(kelimeler) >= 4 and kelimeler == onceki:
            continue

        if kelimeler:
            onceki = kelimeler

        sonuc += parcalar[i:i + 2]

    return "".join(sonuc)


def oge_sayaci(ogeler):
    return Counter(o["oge"] for o in ogeler)


def metni_hazirla(metin):

    madde_no, govde = madde_no_ayir(metin)

    govde, birlesen, celiskiler = parantezleri_coz(
        yazim_birlestir(aylari_isaretle(govde))
    )

    return {
        "madde_no": madde_no,
        "govde": govde,
        "ogeler": sayisal_ogeler(govde),
        "birlesen": birlesen,
        "celiskiler": celiskiler
    }


def madde_no_karsilastir(k, t):
    """Madde numarasi farkinin bicimsel mi hukuki mi oldugunu bildirir."""

    k_no, t_no = k["madde_no"], t["madde_no"]

    # Numara tahminin basinda farkli bicimde korunmus olabilir.

    if k_no and not t_no:

        bas = re.match(
            rf"\s*(?:madde\s+)?{re.escape(k_no)}(?![\d.,]*\d)"
            rf"(?!\s*(?:{BIRIM_BICIMI})\b)(?!\s*[.]?\s*madde)",
            t["govde"]
        )

        if bas:
            t_no = k_no
            t["madde_no"] = k_no
            t["govde"] = t["govde"][bas.end():]
            t["ogeler"] = sayisal_ogeler(t["govde"], t["kabul"])

    if k_no == t_no:
        durum = "korundu" if k_no else "yok"
        etki = "yok"

    elif k_no and t_no:
        durum, etki = "degisti", "hukuki_referans_hatasi"

    elif t_no:
        durum, etki = "eklendi", "hukuki_referans_hatasi"

    else:
        durum, etki = "kaldirildi", "bicimsel"

        # Metin kendi numarasina atif yapiyorsa numaranin
        # kaldirilmasi atfi dayanaksiz birakir.

        atiflar = {
            o["oge"][0]
            for o in k["ogeler"] + t["ogeler"] if o["atif"]
        }

        no = rakam_degeri(k_no)

        if k_no in atiflar or (
            no is not None
            and format(no.normalize(), "f") in atiflar
        ):
            etki = "hukuki_referans_riski"

    return {
        "kaynak": k_no,
        "tahmin": t_no,
        "durum": durum,
        "etki": etki
    }


def gun_ay_ciftleri(ogeler):
    """Kesin tarihlerin (gun, ay) ciftleri."""

    return frozenset(
        (int(o["oge"][0][-2:]), int(o["oge"][0][-5:-3]))
        for o in ogeler
        if o["oge"][1] in ("tarih", "yilsiz_tarih")
    )


def belirsiz_ay_farklari(k, t):
    """Tarih oldugu kesin olmayan "21 aralik" / "21 ocak" farki.

    Ifade tarih kabul edilmez, ancak ay adinin degismesi
    sessizce de gecilmez.
    """

    _, k_belirsiz = ayli_tarihleri_bul(
        normalize_metin(k["govde"]), k["kabul"]
    )

    _, t_belirsiz = ayli_tarihleri_bul(
        normalize_metin(t["govde"]), t["kabul"]
    )

    return [
        (gun, ay) for gun, ay in k_belirsiz
        if (gun, ay) not in t_belirsiz
        and any(g == gun for g, _ in t_belirsiz)
    ]


def sayisal_kontrol(kaynak, tahmin):

    k = metni_hazirla(kaynak)
    t = metni_hazirla(tahmin)

    # Bir metinde kesin olan tarih, digerinde yalnizca yazimi
    # nedeniyle belirsiz kalmasin.

    k["kabul"] = gun_ay_ciftleri(t["ogeler"])
    t["kabul"] = gun_ay_ciftleri(k["ogeler"])

    for taraf in (k, t):
        if taraf["kabul"]:
            taraf["ogeler"] = sayisal_ogeler(
                taraf["govde"], taraf["kabul"]
            )

    madde_no = madde_no_karsilastir(k, t)

    kaynak_sayilar = oge_sayaci(k["ogeler"])
    tahmin_sayilar = oge_sayaci(t["ogeler"])

    eksik_sayac = kaynak_sayilar - tahmin_sayilar
    yeni_sayac = tahmin_sayilar - kaynak_sayilar

    eksik = list(eksik_sayac.elements())
    yeni = list(yeni_sayac.elements())

    toplam = sum(kaynak_sayilar.values())

    koruma_orani = (
        1.0 if toplam == 0
        else 1 - len(eksik) / toplam
    )

    gecersiz_birimler = {
        "gecersiz_tarih",
        "gecersiz_sayi"
    }

    gecersiz_kaynak = [
        oge
        for oge in kaynak_sayilar.elements()
        if oge[1] in gecersiz_birimler
    ]

    gecersiz_tahmin = [
        oge
        for oge in tahmin_sayilar.elements()
        if oge[1] in gecersiz_birimler
    ]

    uyarilar = []
    bilgiler = []

    def uyar(tur, gerekce, oge=None, onem="yuksek"):
        uyarilar.append({
            "tur": tur,
            "onem": onem,
            "oge": oge,
            "gerekce": gerekce
        })

    # Gereksizligi dogrulanan tekrarlar: ardisik ayni cumle
    # atildiginda fark tamamen kayboluyorsa.

    k_tekil = oge_sayaci(sayisal_ogeler(
        ardisik_tekrari_at(k["govde"]), k["kabul"]
    ))

    t_tekil = oge_sayaci(sayisal_ogeler(
        ardisik_tekrari_at(t["govde"]), t["kabul"]
    ))

    atiflar = {
        o["oge"] for o in k["ogeler"] + t["ogeler"] if o["atif"]
    }

    def farklari_bildir(sayac, diger, karsi, eksik_mi):

        for oge, adet in sayac.items():

            yazi = " ".join(x for x in oge if x)

            baska_birim = sorted({
                o[1] or "birimsiz" for o in karsi
                if o[0] == oge[0] and o[1] != oge[1]
            })

            if diger[oge]:

                gereksiz = k_tekil[oge] == t_tekil[oge]

                uyar(
                    "sayi_tekrari_farki",
                    f"{yazi}: {adet} adet fark. "
                    + ("Ardisik ayni cumlenin tekrari."
                       if gereksiz else
                       "Ayni sayi farkli bir hukme ait olabilir."),
                    oge,
                    "dusuk" if gereksiz else "yuksek"
                )

            elif baska_birim:

                uyar(
                    "birim_farki",
                    f"{yazi}: karsi metinde birim "
                    + ", ".join(baska_birim),
                    oge
                )

            elif oge in atiflar:

                uyar(
                    "hukuki_atif_kaybi" if eksik_mi
                    else "yeni_hukuki_atif",
                    f"{yazi}: kanun, madde veya teblig numarasi",
                    oge
                )

            else:

                uyar(
                    "sayi_kaybi" if eksik_mi else "yeni_sayi",
                    yazi,
                    oge
                )

    farklari_bildir(
        eksik_sayac, tahmin_sayilar, yeni_sayac, True
    )

    farklari_bildir(
        yeni_sayac, kaynak_sayilar, eksik_sayac, False
    )

    for oge, diger in yer_degisen_sayilar(
        k["ogeler"], t["ogeler"]
    ):
        uyar(
            "sayi_yer_degisikligi",
            f"{' '.join(oge)}: kaynakta bu baglamda "
            f"{' '.join(diger)} bulunuyor olabilir",
            oge
        )

    for gun, ay in belirsiz_ay_farklari(k, t):
        uyar(
            "belirsiz_ay_adi_farki",
            f"{gun} sayisindan sonraki ay adi degismis olabilir "
            f"(kaynakta {list(AYLAR)[ay - 1]})"
        )

    for oge in gecersiz_kaynak:
        uyar("gecersiz_kaynak", oge[0], oge)

    for oge in gecersiz_tahmin:
        uyar("gecersiz_tahmin", oge[0], oge)

    for ifade in k["celiskiler"]:
        uyar("celiskili_kaynak", ifade)

    for ifade in t["celiskiler"]:
        uyar("celiskili_tahmin", ifade)

    if madde_no["etki"].startswith("hukuki"):

        uyar(
            "madde_no_" + madde_no["durum"],
            f"{madde_no['kaynak']} -> {madde_no['tahmin']} "
            f"({madde_no['etki']})"
        )

    elif madde_no["durum"] == "kaldirildi":

        bilgiler.append({
            "tur": "madde_no_kaldirildi",
            "gerekce": f"{madde_no['kaynak']}: bicimsel degisiklik"
        })

    # Dusuk onemli uyari da otomatik onay anlamina gelmez.

    inceleme = bool(uyarilar)

    onem = "yok"

    if uyarilar:
        onem = (
            "yuksek"
            if any(u["onem"] == "yuksek" for u in uyarilar)
            else "dusuk"
        )

    return {
        "basarili": not inceleme,
        "koruma_orani": koruma_orani,
        "kaynak_sayilar": list(
            kaynak_sayilar.elements()
        ),
        "tahmin_sayilar": list(
            tahmin_sayilar.elements()
        ),
        "eksik": eksik,
        "yeni": yeni,
        "gecersiz_kaynak": gecersiz_kaynak,
        "gecersiz_tahmin": gecersiz_tahmin,
        "insan_kontrolu_gerekli": inceleme,
        "onem": onem,
        "uyarilar": uyarilar,
        "bilgiler": bilgiler,
        "madde_no": madde_no,
        "birlesen_parantezler": {
            "kaynak": k["birlesen"],
            "tahmin": t["birlesen"]
        }
    }
