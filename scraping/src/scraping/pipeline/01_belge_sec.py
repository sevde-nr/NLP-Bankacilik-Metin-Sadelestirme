import argparse
import re
import pandas as pd

from config import (
    BANKALAR,
    CANDIDATES_DIR,
    banka_config,
    klasorleri_hazirla,
)


# ============================================================
# 1. AYARLAR
# ============================================================

parser = argparse.ArgumentParser(
    description="Banka PDF belgelerini ön incelemeden geçirir."
)

parser.add_argument(
    "--banka",
    required=True,
    choices=list(BANKALAR.keys()),
)

args = parser.parse_args()

BANKA_KODU = args.banka.lower().strip()
config = banka_config(BANKA_KODU)

klasorleri_hazirla()


# ============================================================
# 2. GİRDİ DOSYASI
# ============================================================

girdi_yolu = config.get(
    "tum_pdf_listesi",
    CANDIDATES_DIR / f"{BANKA_KODU}_tum_pdf_linkleri.csv",
)

cikti_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_belge_on_inceleme_v2.csv"
)

if not girdi_yolu.exists():
    raise FileNotFoundError(
        f"Girdi dosyası bulunamadı:\n{girdi_yolu}"
    )

df = pd.read_csv(girdi_yolu)

zorunlu_sutunlar = {
    "belge_adi",
    "kaynak_url",
}

eksik_sutunlar = zorunlu_sutunlar - set(df.columns)

if eksik_sutunlar:
    raise ValueError(
        f"Eksik sütunlar: {eksik_sutunlar}"
    )


# ============================================================
# 3. NORMALİZASYON
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    metin = str(metin)

    for karakter in [
        "\u200b",
        "\u200c",
        "\u200d",
        "\ufeff",
        "\xad",
    ]:
        metin = metin.replace(karakter, "")

    metin = re.sub(
        r"\s+",
        " ",
        metin,
    )

    return metin.strip()


def arama_metni(metin):
    """
    Türkçe İ/i dönüşümünde casefold kaynaklı
    'i ngilizce' gibi bozulmaları önler.
    """

    metin = normalize(metin)

    metin = (
        metin
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )

    return metin


df["belge_adi"] = (
    df["belge_adi"]
    .apply(normalize)
)


# ============================================================
# 4. İNGİLİZCE BELGE KONTROLÜ
# ============================================================

def ingilizce_belge_mi(baslik):

    b = arama_metni(baslik)

    # Boşluk/noktalama farklarını da ortadan kaldır.
    sikisik = re.sub(
        r"[^a-zçğıöşü]+",
        "",
        b,
    )

    if "ingilizce" in sikisik:
        return True

    if "english" in sikisik:
        return True

    return False


df["ingilizce_belge"] = (
    df["belge_adi"]
    .apply(ingilizce_belge_mi)
)


# ============================================================
# 5. TARİH
# ============================================================

AY_NUMARALARI = {
    "ocak": 1,
    "şubat": 2,
    "mart": 3,
    "nisan": 4,
    "mayıs": 5,
    "haziran": 6,
    "temmuz": 7,
    "ağustos": 8,
    "eylül": 9,
    "ekim": 10,
    "kasım": 11,
    "aralık": 12,
}


def tarih_cikar(baslik):

    b = arama_metni(baslik)

    # 08.08.2026
    # 08-08-2026
    # 08/08/2026
    eslesme = re.search(
        r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2})\b",
        b,
    )

    if eslesme:

        gun = int(eslesme.group(1))
        ay = int(eslesme.group(2))
        yil = int(eslesme.group(3))

        try:
            return pd.Timestamp(
                year=yil,
                month=ay,
                day=gun,
            )

        except ValueError:
            return pd.NaT

    # Örnek: Ağustos 2026
    for ay_adi, ay_numarasi in AY_NUMARALARI.items():

        eslesme = re.search(
            rf"\b{ay_adi}\s+(20\d{{2}})\b",
            b,
        )

        if eslesme:

            return pd.Timestamp(
                year=int(eslesme.group(1)),
                month=ay_numarasi,
                day=1,
            )

    # Sadece yıl varsa
    eslesme = re.search(
        r"\b(20\d{2})\b",
        b,
    )

    if eslesme:

        return pd.Timestamp(
            year=int(eslesme.group(1)),
            month=1,
            day=1,
        )

    return pd.NaT


df["baslik_tarihi"] = (
    df["belge_adi"]
    .apply(tarih_cikar)
)


def yil_durumu(tarih):

    if pd.isna(tarih):
        return "TARİH BELİRSİZ"

    if tarih.year < 2020:
        return "2020 ÖNCESİ"

    return "2020+"


df["yil_durumu"] = (
    df["baslik_tarihi"]
    .apply(yil_durumu)
)


# ============================================================
# 6. KAPSAM KONTROLÜ
# ============================================================

def kapsam_durumu(baslik):

    b = arama_metni(baslik)

    # --------------------------------------------------------
    # TİCARİ / KURUMSAL / KOBİ
    # --------------------------------------------------------

    ticari = [
        "genel kredi sözleşmesi",
        "ticari bankacılık",
        "ticari müşteri",
        "ticari kart",
        "kurumsal bankacılık",
        "kurumsal müşteri",
        "kurumsal kart",
        "kobi",
        "üye işyeri",
        "pos sözleş",
        "pos hizmet",
        "tüzel",
        "ticaret finansmanı",
        "dış ticaret",
        "ihracat",
        "ithalat",
        "çek karnesi",
    ]

    if any(
        kelime in b
        for kelime in ticari
    ):
        return "KAPSAM DIŞI - TİCARİ/KURUMSAL"

    # --------------------------------------------------------
    # YATIRIM / TÜREV / SERMAYE PİYASASI
    # --------------------------------------------------------

    yatirim = [
        "yatırım hizmet",
        "yatırım hesab",
        "ak yatırım",
        "türev",
        "tezgahüstü",
        "tezgah üstü",
        "viop",
        "pay piyasası",
        "yabancı pay",
        "sermaye piyasası",
        "borçlanma araçları risk",
        "elektronik işlem platformu",
        "futures and options",
    ]

    if any(
        kelime in b
        for kelime in yatirim
    ):
        return "KAPSAM DIŞI - YATIRIM/TÜREV"

    # --------------------------------------------------------
    # PROJE İÇİN DÜŞÜK ÖNCELİK
    # --------------------------------------------------------

    dusuk_oncelik = [
        "sigorta",
        "kiralık kasa",
        "dijital kasa",
        "hgs",
        "kvkk",
        "kişisel verilerin korunması",
        "aydınlatma metni",
        "açık rıza",
        "çerez",
        "promosyon",
        "kampanya",
        "çekiliş",
        "bağımsız güvence",
        "uyum raporu",
    ]

    if any(
        kelime in b
        for kelime in dusuk_oncelik
    ):
        return "DÜŞÜK ÖNCELİK"

    return "ANA KAPSAM"


df["kapsam_durumu"] = (
    df["belge_adi"]
    .apply(kapsam_durumu)
)


# ============================================================
# 7. KATEGORİ
# ============================================================

def kategori_belirle(baslik):

    b = arama_metni(baslik)

    # --------------------------------------------------------
    # KONUT FİNANSMANI
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "konut kredisi",
            "konut kredi",
            "konut finans",
            "ev kredisi",
            "ipotekli konut",
            "rehabilitasyon kredisi",
        ]
    ):
        return "Konut Finansmanı"

    # --------------------------------------------------------
    # TAŞIT KREDİSİ
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "taşıt kredisi",
            "taşıt kredi",
            "taşıt finans",
            "araç kredisi",
        ]
    ):
        return "Taşıt Kredisi"

    # --------------------------------------------------------
    # TÜKETİCİ / İHTİYAÇ KREDİSİ
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "tüketici kredisi",
            "tüketici kredi",
            "ihtiyaç kredisi",
            "ihtiyaç kredi",
            "bireysel kredi",
            "direkt kredi",
            "akbank direkt",
            "e-ticaret",
            "bayi kanalı",
            "anında kredi",
            "mesafeli kredi",
            "alışveriş kredisi",
            "alışveriş kredi",
            "taksitli kredi",
            "akon",
        ]
    ):
        return "Tüketici Kredisi"

    # --------------------------------------------------------
    # KREDİLİ MEVDUAT
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "kredili mevduat",
            "ek hesap",
            "kredili hesap",
            "artı para",
            "artıpara",
            "kmk sözleş",
        ]
    ):
        return "Kredili Mevduat"

    # --------------------------------------------------------
    # KREDİ / BANKA KARTI
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "kredi kart",
            "banka kart",
            "akbank kart",
            "axess",
            "wings",
            "free kart",
            "free card",
            "kart sözleş",
            "kartları hizmet sözleş",
        ]
    ):
        return "Kredi Kartı"

    # --------------------------------------------------------
    # PARA TRANSFERİ
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "havale",
            "eft",
            "swift",
            "para transfer",
            "kolay adres",
            "fast işlem",
            "fast ödeme",
        ]
    ):
        return "Para Transferleri"

    # --------------------------------------------------------
    # ÖDEME / FATURA
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "fatura ödeme",
            "otomatik ödeme",
            "ödeme talimat",
            "düzenli ödeme",
        ]
    ):
        return "Ödeme ve Fatura"

    # --------------------------------------------------------
    # HESAP / MEVDUAT
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "mevduat",
            "vadeli hesap",
            "vadesiz hesap",
            "hesap sözleş",
            "hesabı sözleş",
            "hesap açılış",
            "hesap bilgilendirme",
            "hesap ön bilgilendirme",
            "hesap önbilgilendirme",
            "birikim hesab",
            "altın hesab",
            "döviz hesab",
            "yuvam hesap",
            "winwin hesap",
            "serbest hesap",
            "serbest plus hesap",
            "nar mevduat",
            "nar hesap",
            "çeyiz hesab",
            "konut hesabı",
            "esnek birikim",
        ]
    ):
        return "Hesap ve Mevduat"

    # --------------------------------------------------------
    # GENEL BİREYSEL BANKACILIK
    # --------------------------------------------------------

    if any(
        kelime in b
        for kelime in [
            "bireysel bankacılık hizmet",
            "bankacılık hizmet sözleş",
            "bankacılık hizmetleri",
            "bireysel bankacılık",
            "özel bankacılık hizmet",
            "dijital bankacılık",
            "internet bankacılığı",
            "mobil bankacılık",
            "akbank mobil",
            "uzaktan müşteri",
            "ürün başvuru ve talep",
        ]
    ):
        return "Bankacılık Hizmetleri"

    return "Diğer"


df["kategori"] = (
    df["belge_adi"]
    .apply(kategori_belirle)
)


# ============================================================
# 8. BELGE TÜRÜ
# ============================================================

def belge_turu_belirle(baslik):

    b = arama_metni(baslik)

    # Ön bilgilendirme önce kontrol edilmeli.
    if (
        "sözleşme öncesi" in b
        or "sözleşme öncesi bilgi" in b
    ):
        return "Sözleşme Öncesi Bilgi Formu"

    if (
        "ön bilgilendirme" in b
        or "önbilgilendirme" in b
        or "bilgilendirme formu" in b
    ):
        return "Bilgilendirme Formu"

    if "bilgi formu" in b:
        return "Bilgi Formu"

    if "başvuru formu" in b:
        return "Başvuru Formu"

    if "talimat" in b:
        return "Talimat"

    if "taahhütname" in b:
        return "Taahhütname"

    if "sözleşme" in b:
        return "Sözleşme"

    if "form" in b:
        return "Form"

    return "Diğer"


df["belge_turu"] = (
    df["belge_adi"]
    .apply(belge_turu_belirle)
)


# ============================================================
# 9. BAŞLIK AİLESİ
# ============================================================

AYLAR = (
    "ocak|şubat|mart|nisan|mayıs|haziran|"
    "temmuz|ağustos|eylül|ekim|kasım|aralık"
)


def baslik_ailesi_olustur(baslik):

    b = arama_metni(baslik)

    # Dil ibareleri
    b = re.sub(
        r"\(?\s*(?:ingilizce|english)\s*\)?",
        " ",
        b,
    )

    # Tam tarih
    b = re.sub(
        r"\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b",
        " ",
        b,
    )

    # Ay + yıl
    b = re.sub(
        rf"\b(?:{AYLAR})\s+20\d{{2}}\b",
        " ",
        b,
    )

    # Yıl
    b = re.sub(
        r"\b20\d{2}\b",
        " ",
        b,
    )

    # Akbank sürüm kodları: 6GC, 9FA vb.
    if BANKA_KODU == "akbank":

        b = re.sub(
            r"\b\d+[a-z]{1,4}\b",
            " ",
            b,
        )

        b = re.sub(
            r"\bv\d+\b",
            " ",
            b,
        )

    b = re.sub(
        r"[^\wçğıöşü]+",
        " ",
        b,
    )

    b = re.sub(
        r"\s+",
        " ",
        b,
    )

    return b.strip()


df["baslik_ailesi"] = (
    df["belge_adi"]
    .apply(baslik_ailesi_olustur)
)


df["ailedeki_belge_sayisi"] = (
    df.groupby(
        "baslik_ailesi"
    )["baslik_ailesi"]
    .transform("size")
)


df["aile_en_guncel_tarih"] = (
    df.groupby(
        "baslik_ailesi"
    )["baslik_tarihi"]
    .transform("max")
)


# ============================================================
# 10. SÜRÜM DURUMU
# ============================================================

def surum_durumu_belirle(satir):

    tarih = satir["baslik_tarihi"]
    en_guncel = satir["aile_en_guncel_tarih"]

    if pd.isna(tarih):
        return "TARİH BELİRSİZ"

    if tarih.year < 2020:
        return "2020 ÖNCESİ"

    if (
        pd.notna(en_guncel)
        and tarih == en_guncel
    ):
        return "EN GÜNCEL"

    return "2020+ ESKİ SÜRÜM"


df["surum_durumu"] = df.apply(
    surum_durumu_belirle,
    axis=1,
)


# ============================================================
# 11. URL TEKRARI
# ============================================================

df["url_tekrar"] = df.duplicated(
    subset=["kaynak_url"],
    keep=False,
)


# ============================================================
# 12. SEÇİM DURUMU
# ============================================================

def secim_durumu(satir):

    # İngilizce / çift dilli belgeler alınmaz.
    if satir["ingilizce_belge"]:
        return "HAYIR"

    # 2020 öncesi alınmaz.
    if satir["yil_durumu"] == "2020 ÖNCESİ":
        return "HAYIR"

    # Ticari, yatırım veya düşük öncelikli belgeler alınmaz.
    if satir["kapsam_durumu"] != "ANA KAPSAM":
        return "HAYIR"

    kategori = satir["kategori"]
    tur = satir["belge_turu"]

    # Projeye doğrudan uygun belgeler.
    uygun_turler = {
        "Sözleşme",
        "Sözleşme Öncesi Bilgi Formu",
        "Bilgilendirme Formu",
        "Bilgi Formu",
    }

    if (
        kategori != "Diğer"
        and tur in uygun_turler
    ):
        return "EVET"

    # Form/talimat veya başlıktan net karar verilemeyenler.
    return "KONTROL"


df["indirme_adayi"] = df.apply(
    secim_durumu,
    axis=1,
)


# ============================================================
# 13. SEÇİM NOTU
# ============================================================

def secim_notu(satir):

    if satir["ingilizce_belge"]:
        return "İngilizce veya Türkçe-İngilizce belge"

    if satir["yil_durumu"] == "2020 ÖNCESİ":
        return "2020 öncesi belge"

    if (
        satir["kapsam_durumu"]
        == "KAPSAM DIŞI - TİCARİ/KURUMSAL"
    ):
        return "Ticari/kurumsal/KOBİ kapsamı"

    if (
        satir["kapsam_durumu"]
        == "KAPSAM DIŞI - YATIRIM/TÜREV"
    ):
        return "Yatırım/türev/sermaye piyasası kapsamı"

    if satir["kapsam_durumu"] == "DÜŞÜK ÖNCELİK":
        return "Proje için düşük öncelikli"

    if satir["yil_durumu"] == "TARİH BELİRSİZ":

        if satir["indirme_adayi"] == "EVET":
            return (
                "Tarih belirsiz; içerik uygun olduğu "
                "için tarih nedeniyle elenmedi"
            )

        return (
            "Tarih belirsiz; başlık/içerik "
            "manuel kontrol edilmeli"
        )

    if satir["surum_durumu"] == "2020+ ESKİ SÜRÜM":
        return (
            "2020+ eski sürüm; otomatik elenmedi, "
            "final seçimde tekrar azaltılabilir"
        )

    if satir["indirme_adayi"] == "EVET":
        return "Ana kapsama uygun"

    return "Başlık/kategori manuel değerlendirilmeli"


df["secim_notu"] = df.apply(
    secim_notu,
    axis=1,
)


# ============================================================
# 14. ÇIKTI
# ============================================================

df.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 15. RAPOR
# ============================================================

print("\n==========================================")
print("BELGE ÖN İNCELEME V2")
print("==========================================")

print(f"Banka: {config['banka_adi']}")
print(f"Toplam belge: {len(df)}")


print("\nYIL DURUMU")
print("------------------------------------------")
print(
    df["yil_durumu"]
    .value_counts()
    .to_string()
)


print("\nİNGİLİZCE")
print("------------------------------------------")
print(
    df["ingilizce_belge"]
    .value_counts()
    .to_string()
)


print("\nKAPSAM")
print("------------------------------------------")
print(
    df["kapsam_durumu"]
    .value_counts()
    .to_string()
)


print("\nKATEGORİLER")
print("------------------------------------------")
print(
    df["kategori"]
    .value_counts()
    .to_string()
)


print("\nBELGE TÜRLERİ")
print("------------------------------------------")
print(
    df["belge_turu"]
    .value_counts()
    .to_string()
)


print("\nSÜRÜM DURUMU")
print("------------------------------------------")
print(
    df["surum_durumu"]
    .value_counts()
    .to_string()
)


print("\nİNDİRME ADAYI")
print("------------------------------------------")
print(
    df["indirme_adayi"]
    .value_counts()
    .to_string()
)


print("\nEVET KATEGORİ DAĞILIMI")
print("------------------------------------------")

evet = df[
    df["indirme_adayi"] == "EVET"
]

if not evet.empty:

    print(
        evet["kategori"]
        .value_counts()
        .to_string()
    )

else:
    print("EVET adayı yok.")


print("\nKONTROL KATEGORİ DAĞILIMI")
print("------------------------------------------")

kontrol = df[
    df["indirme_adayi"] == "KONTROL"
]

if not kontrol.empty:

    print(
        kontrol["kategori"]
        .value_counts()
        .to_string()
    )

else:
    print("KONTROL adayı yok.")


print("\nDİĞER BİLGİLER")
print("------------------------------------------")

print(
    "Farklı başlık ailesi:",
    df["baslik_ailesi"].nunique(),
)

print(
    "Tekrarlı URL satırı:",
    int(df["url_tekrar"].sum()),
)


print("\n==========================================")
print("TAMAMLANDI")
print("==========================================")

print("\nÇıktı:")
print(cikti_yolu)

print(
    "\nNOT: Henüz hiçbir PDF indirilmedi "
    "ve hiçbir kayıt silinmedi."
)

print(
    "NOT: Tarihi belirsiz belgeler yalnızca "
    "tarih bilinmediği için elenmedi."
)

print(
    "NOT: 2020+ eski sürümler bu aşamada "
    "otomatik olarak elenmedi."
)