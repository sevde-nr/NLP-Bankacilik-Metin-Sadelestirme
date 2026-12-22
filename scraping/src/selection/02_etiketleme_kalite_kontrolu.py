from pathlib import Path
import re
import pandas as pd


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJECT_ROOT / "data" / "candidates"

GIRDI = CANDIDATES_DIR / "etiketleme_on_secim_400.csv"

CIKTI = (
    CANDIDATES_DIR /
    "etiketleme_on_secim_400_kalite_kontrol.csv"
)


# ============================================================
# 2. VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(
        f"Ön seçim dosyası bulunamadı:\n{GIRDI}"
    )

df = pd.read_csv(GIRDI)

zorunlu = {
    "on_secim_id",
    "genel_aday_id",
    "banka",
    "kategori",
    "metin",
    "kelime_sayisi",
}

eksik = zorunlu - set(df.columns)

if eksik:
    raise ValueError(
        f"Eksik sütunlar: {eksik}"
    )

print("==========================================")
print("ETİKETLEME ADAYI KALİTE KONTROLÜ")
print("==========================================")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 3. NORMALİZASYON
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    metin = str(metin)

    metin = (
        metin
        .replace("\u00ad", "")
        .replace("\u200b", "")
        .replace("\ufeff", "")
        .replace("\xa0", " ")
    )

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    return metin.strip()


# ============================================================
# 4. KALİTE KONTROLÜ
# ============================================================

def kalite_kontrol(metin):

    m = normalize(metin)
    lower = m.casefold()

    nedenler = []

    kelimeler = re.findall(
        r"\b[\wÇĞİÖŞÜçğıöşü]+\b",
        m,
        flags=re.UNICODE
    )

    kelime_sayisi = len(kelimeler)

    # --------------------------------------------------------
    # A) Çok kısa
    # --------------------------------------------------------

    if kelime_sayisi < 50:
        nedenler.append(
            "KISA METİN"
        )

    # --------------------------------------------------------
    # B) Aşırı uzun
    # --------------------------------------------------------

    if kelime_sayisi > 200:
        nedenler.append(
            "ÇOK UZUN METİN"
        )

    # --------------------------------------------------------
    # C) Cümle yapısı
    # --------------------------------------------------------

    cumle_sonu = len(
        re.findall(
            r"[.!?;]",
            m
        )
    )

    if (
        kelime_sayisi >= 60
        and cumle_sonu == 0
    ):
        nedenler.append(
            "CÜMLE YAPISI ŞÜPHELİ"
        )

    # --------------------------------------------------------
    # D) PDF karakter bozulması
    # --------------------------------------------------------

    if any(
        karakter in m
        for karakter in [
            "�",
            "□",
            "■",
        ]
    ):
        nedenler.append(
            "PDF KARAKTER BOZULMASI"
        )

    # --------------------------------------------------------
    # E) Form / doldurma alanı
    # --------------------------------------------------------

    nokta_dizisi = len(
        re.findall(
            r"\.{5,}",
            m
        )
    )

    alt_cizgi = len(
        re.findall(
            r"_{3,}",
            m
        )
    )

    if (
        nokta_dizisi >= 2
        or alt_cizgi >= 2
    ):
        nedenler.append(
            "FORM / DOLDURMA ALANI"
        )

    # --------------------------------------------------------
    # F) İmza alanı
    # --------------------------------------------------------

    imza_ifadeleri = [
        "müşteri imzası",
        "müşterinin imzası",
        "adı soyadı ve imzası",
        "ad soyad imza",
        "banka yetkilisi",
        "kaşe imza",
    ]

    imza_sayisi = sum(
        ifade in lower
        for ifade in imza_ifadeleri
    )

    if imza_sayisi >= 2:
        nedenler.append(
            "İMZA / FORM ŞÜPHESİ"
        )

    # --------------------------------------------------------
    # G) Yoğun tablo / form görünümü
    # --------------------------------------------------------

    if (
        kelime_sayisi < 100
        and (
            m.count(":") >= 8
            or m.count("|") >= 5
        )
    ):
        nedenler.append(
            "TABLO / FORM ŞÜPHESİ"
        )

    # --------------------------------------------------------
    # H) Aşırı sayısal yapı
    # --------------------------------------------------------

    rakam_sayisi = len(
        re.findall(
            r"\d",
            m
        )
    )

    rakam_orani = (
        rakam_sayisi /
        max(len(m), 1)
    )

    if (
        rakam_orani > 0.20
        and kelime_sayisi < 120
    ):
        nedenler.append(
            "YOĞUN SAYISAL YAPI"
        )

    # --------------------------------------------------------
    # I) Başlık/listenin yanlış paragraflaşması
    # --------------------------------------------------------

    kisa_satir_belirtecleri = [
        "içindekiler",
        "sayfa no",
        "madde no",
    ]

    if any(
        ifade in lower
        for ifade in kisa_satir_belirtecleri
    ):
        nedenler.append(
            "BAŞLIK / LİSTE ŞÜPHESİ"
        )

    return nedenler


# ============================================================
# 5. TÜM ADAYLARI KONTROL ET
# ============================================================

durumlar = []
nedenler = []
normalize_metinler = []

for metin in df["metin"]:

    temiz_metin = normalize(metin)

    normalize_metinler.append(
        temiz_metin
    )

    bulunan = kalite_kontrol(
        temiz_metin
    )

    if bulunan:

        durumlar.append(
            "KONTROL"
        )

        nedenler.append(
            " | ".join(bulunan)
        )

    else:

        durumlar.append(
            "GECER"
        )

        nedenler.append(
            ""
        )


df["metin"] = normalize_metinler
df["etiketleme_kalite_durumu"] = durumlar
df["etiketleme_kontrol_nedeni"] = nedenler

# İnsan kontrolü için boş sütunlar.
df["manuel_karar"] = ""
df["manuel_not"] = ""


# ============================================================
# 6. KAYDET
# ============================================================

df.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 7. RAPOR
# ============================================================

gecen = df[
    df["etiketleme_kalite_durumu"] == "GECER"
]

kontrol = df[
    df["etiketleme_kalite_durumu"] == "KONTROL"
]

print()
print("==========================================")
print("KALİTE KONTROLÜ TAMAMLANDI")
print("==========================================")

print(f"Toplam aday: {len(df)}")
print(f"Doğrudan geçen: {len(gecen)}")
print(f"Kontrol gerektiren: {len(kontrol)}")

if not kontrol.empty:

    print("\nKONTROL NEDENLERİ")
    print("------------------------------------------")

    tum_nedenler = []

    for deger in kontrol[
        "etiketleme_kontrol_nedeni"
    ].dropna():

        tum_nedenler.extend(
            str(deger).split(" | ")
        )

    print(
        pd.Series(tum_nedenler)
        .value_counts()
        .to_string()
    )

    print("\nKONTROL ADAYLARI - BANKA")
    print("------------------------------------------")

    print(
        kontrol["banka"]
        .value_counts()
        .to_string()
    )

    print("\nKONTROL ADAYLARI - KATEGORİ")
    print("------------------------------------------")

    print(
        kontrol["kategori"]
        .value_counts()
        .to_string()
    )

print("\nÇıktı:")
print(CIKTI)

print()
print(
    "NOT: Bu aşamada hiçbir aday otomatik olarak silinmedi."
)