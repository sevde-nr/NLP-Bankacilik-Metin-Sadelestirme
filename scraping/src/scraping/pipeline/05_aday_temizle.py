import argparse
import re
import pandas as pd

from config import (
    BANKALAR,
    CANDIDATES_DIR,
    banka_config,
    klasorleri_hazirla,
    MIN_KELIME,
    MAX_KELIME,
)


# ============================================================
# 1. ARGÜMAN
# ============================================================

parser = argparse.ArgumentParser(
    description="PDF'lerden çıkarılan aday metinleri temizler."
)

parser.add_argument(
    "--banka",
    required=True,
    choices=list(BANKALAR.keys())
)

args = parser.parse_args()

BANKA_KODU = args.banka.lower().strip()
config = banka_config(BANKA_KODU)

klasorleri_hazirla()


# ============================================================
# 2. DOSYA YOLLARI
# ============================================================

girdi_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_aday_metinler.csv"
)

cikti_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_aday_metinler_temiz.csv"
)

cikarilan_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_temizlemede_cikarilanlar.csv"
)


if not girdi_yolu.exists():

    raise FileNotFoundError(
        f"Aday metin dosyası bulunamadı:\n{girdi_yolu}"
    )


# ============================================================
# 3. VERİYİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

zorunlu = {
    "aday_id",
    "belge_id",
    "kategori",
    "belge_adi",
    "kelime_sayisi",
    "metin",
}

eksik = zorunlu - set(df.columns)

if eksik:

    raise ValueError(
        f"Eksik sütunlar: {eksik}"
    )


print("==========================================")
print("ADAY METİN TEMİZLEME")
print("==========================================")

print(f"Banka: {config['banka_adi']}")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 4. METİN NORMALİZASYONU
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    metin = str(metin)

    metin = (
        metin
        .replace("\u00ad", "")
        .replace("\u200b", "")
        .replace("\u200c", "")
        .replace("\u200d", "")
        .replace("\ufeff", "")
        .replace("\xa0", " ")
    )

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    return metin.strip()


df["metin"] = (
    df["metin"]
    .apply(normalize)
)


# ============================================================
# 5. KELİME SAYISI
# ============================================================

def kelime_sayisi(metin):

    return len(
        re.findall(
            r"\b[\wÇĞİÖŞÜçğıöşü]+\b",
            str(metin),
            flags=re.UNICODE
        )
    )


df["kelime_sayisi"] = (
    df["metin"]
    .apply(kelime_sayisi)
)


# ============================================================
# 6. ÇIKARMA NEDENİ
# ============================================================

def cikarma_nedeni(metin):

    m = normalize(metin)

    lower = m.casefold()

    ks = kelime_sayisi(m)


    # --------------------------------------------------------
    # BOŞ
    # --------------------------------------------------------

    if not m:
        return "BOŞ"


    # --------------------------------------------------------
    # KELİME SINIRI
    # --------------------------------------------------------

    if ks < MIN_KELIME:
        return "ÇOK KISA"

    if ks > MAX_KELIME:
        return "ÇOK UZUN"


    # --------------------------------------------------------
    # SADECE SAYI / SEMBOL
    # --------------------------------------------------------

    harf_sayisi = len(
        re.findall(
            r"[A-Za-zÇĞİÖŞÜçğıöşü]",
            m
        )
    )

    if harf_sayisi < 20:
        return "YETERSİZ METİN"


    # --------------------------------------------------------
    # FORM / İMZA ALANI
    # --------------------------------------------------------

    form_ifadeleri = [
        "müşterinin adı soyadı",
        "müşteri adı soyadı",
        "müşterinin imzası",
        "müşteri imzası",
        "adı soyadı imza",
        "ad soyad imza",
        "tarih imza",
        "kaşe imza",
        "şube kaşesi",
        "banka yetkilisi",
        "imza tarihi",
    ]

    form_eslesme = sum(
        ifade in lower
        for ifade in form_ifadeleri
    )

    # Tek bir ifade uzun bir hukuki paragrafta geçebilir.
    # Bu nedenle doğrudan silmiyoruz.
    if (
        form_eslesme >= 2
        and ks < 100
    ):
        return "FORM / İMZA ALANI"


    # --------------------------------------------------------
    # FOOTER / İLETİŞİM
    # --------------------------------------------------------

    footer_ifadeleri = [
        "www.isbank.com.tr",
        "www.",
        "mersis no",
        "mersis:",
        "ticaret sicil",
        "genel müdürlük",
        "çağrı merkezi",
        "müşteri hizmetleri",
        "telefon:",
        "tel:",
        "faks:",
    ]

    footer_eslesme = sum(
        ifade in lower
        for ifade in footer_ifadeleri
    )

    # Bir hukuki paragrafta adres geçmesi mümkün.
    # Birden fazla footer işareti varsa daha güvenli.
    if (
        footer_eslesme >= 2
        and ks < 100
    ):
        return "FOOTER / İLETİŞİM"


    # --------------------------------------------------------
    # TABLO / FORM GÖRÜNÜMÜ
    # --------------------------------------------------------

    iki_nokta = m.count(":")
    dik_cizgi = m.count("|")

    if (
        ks < 80
        and (
            iki_nokta >= 8
            or dik_cizgi >= 5
        )
    ):
        return "TABLO / FORM"


    # --------------------------------------------------------
    # NOKTALAMA / CÜMLE KONTROLÜ
    # --------------------------------------------------------

    # Uzun metinlerde hiçbir cümle sonu yoksa PDF'den
    # tablo/başlıkların birleşmiş olma ihtimali yüksek.
    if (
        ks >= 50
        and not re.search(
            r"[.!?;:]",
            m
        )
    ):
        return "CÜMLE YAPISI ŞÜPHELİ"


    # --------------------------------------------------------
    # ÇOK FAZLA SAYISAL / FORM ALANI
    # --------------------------------------------------------

    rakam_sayisi = len(
        re.findall(
            r"\d",
            m
        )
    )

    karakter_sayisi = max(
        len(m),
        1
    )

    rakam_orani = (
        rakam_sayisi /
        karakter_sayisi
    )

    if (
        rakam_orani > 0.30
        and ks < 100
    ):
        return "AŞIRI SAYISAL"


    return ""


df["cikarma_nedeni"] = (
    df["metin"]
    .apply(cikarma_nedeni)
)


# ============================================================
# 7. KALAN / ÇIKAN AYIR
# ============================================================

cikarilan = df[
    df["cikarma_nedeni"] != ""
].copy()

temiz = df[
    df["cikarma_nedeni"] == ""
].copy()


print(
    f"Kalite filtresiyle çıkarılan: "
    f"{len(cikarilan)}"
)


# ============================================================
# 8. BİREBİR TEKRAR
# ============================================================

# Karşılaştırma için ayrı normalize edilmiş anahtar.
# Asıl metni değiştirmiyoruz.

def tekrar_anahtari(metin):

    m = normalize(metin).casefold()

    # Farklı tipte tırnakları eşitle
    m = (
        m.replace("“", '"')
         .replace("”", '"')
         .replace("’", "'")
         .replace("‘", "'")
    )

    # Boşlukları tekrar normalize et
    m = re.sub(
        r"\s+",
        " ",
        m
    )

    return m.strip()


temiz["tekrar_anahtari"] = (
    temiz["metin"]
    .apply(tekrar_anahtari)
)


tekrar_maskesi = temiz.duplicated(
    subset=["tekrar_anahtari"],
    keep="first"
)


birebir_tekrarlar = temiz[
    tekrar_maskesi
].copy()

birebir_tekrarlar[
    "cikarma_nedeni"
] = "BİREBİR TEKRAR"


temiz = temiz[
    ~tekrar_maskesi
].copy()


# ============================================================
# 9. ÇIKARILANLARI BİRLEŞTİR
# ============================================================

cikarilan = pd.concat(
    [
        cikarilan,
        birebir_tekrarlar,
    ],
    ignore_index=True
)


# ============================================================
# 10. YARDIMCI SÜTUNU SİL
# ============================================================

if "tekrar_anahtari" in temiz.columns:
    temiz = temiz.drop(
        columns=["tekrar_anahtari"]
    )

if "cikarma_nedeni" in temiz.columns:
    temiz = temiz.drop(
        columns=["cikarma_nedeni"]
    )


# ============================================================
# 11. YENİ TEMİZ ADAY ID
# ============================================================

temiz = temiz.reset_index(
    drop=True
)

temiz.insert(
    0,
    "temiz_aday_id",
    range(1, len(temiz) + 1)
)


# ============================================================
# 12. KAYDET
# ============================================================

temiz.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)

cikarilan.to_csv(
    cikarilan_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 13. RAPOR
# ============================================================

print()
print("==========================================")
print("TEMİZLEME TAMAMLANDI")
print("==========================================")

print(
    f"Başlangıç: {len(df)}"
)

print(
    f"Kalite nedeniyle çıkarılan: "
    f"{len(cikarilan) - len(birebir_tekrarlar)}"
)

print(
    f"Birebir tekrar çıkarılan: "
    f"{len(birebir_tekrarlar)}"
)

print(
    f"Toplam çıkarılan: "
    f"{len(cikarilan)}"
)

print(
    f"Temiz kalan: "
    f"{len(temiz)}"
)


if not cikarilan.empty:

    print("\nÇIKARMA NEDENLERİ")
    print("------------------------------------------")

    print(
        cikarilan["cikarma_nedeni"]
        .value_counts()
        .to_string()
    )


if not temiz.empty:

    print("\nKATEGORİ DAĞILIMI")
    print("------------------------------------------")

    print(
        temiz["kategori"]
        .value_counts()
        .to_string()
    )

    print("\nKELİME İSTATİSTİĞİ")
    print("------------------------------------------")

    print(
        f"Ortalama: "
        f"{temiz['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Minimum: "
        f"{temiz['kelime_sayisi'].min()}"
    )

    print(
        f"Maksimum: "
        f"{temiz['kelime_sayisi'].max()}"
    )


print("\nTemiz adaylar:")
print(cikti_yolu)

print("\nÇıkarılan adaylar:")
print(cikarilan_yolu)