import re
import pandas as pd
from pathlib import Path


# ============================================================
# 1. PROJE KLASÖRLERİ
# ============================================================

proje = Path(__file__).resolve().parents[2]

candidates = proje / "data" / "candidates"

girdi_yolu = candidates / "garanti_aday_metinler_v3.csv"
cikti_yolu = candidates / "garanti_aday_metinler_temiz.csv"
rapor_yolu = candidates / "garanti_aday_temizleme_raporu.csv"


# ============================================================
# 2. VERİYİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

print("==========================================")
print("ADAY METİN TEMİZLEME")
print("==========================================")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 3. METİN NORMALLEŞTİRME
# ============================================================

def metin_normalize(metin):

    metin = str(metin)

    # Fazla boşlukları kaldır.
    metin = re.sub(r"\s+", " ", metin)

    return metin.strip()


df["metin"] = df["metin"].apply(metin_normalize)


# ============================================================
# 4. BİREBİR TEKRARLARI TEMİZLE
# ============================================================

# Karşılaştırma için ayrı bir normalize edilmiş sütun
# oluşturuyoruz. Asıl metni değiştirmiyoruz.

def tekrar_anahtari(metin):

    metin = str(metin).casefold()

    # Fazla boşlukları tek boşluğa indir.
    metin = re.sub(r"\s+", " ", metin)

    return metin.strip()


df["_tekrar_anahtari"] = df["metin"].apply(tekrar_anahtari)

tekrar_maskesi = df.duplicated(
    subset=["_tekrar_anahtari"],
    keep="first"
)

tekrar_sayisi = int(tekrar_maskesi.sum())

tekrarlar = df[tekrar_maskesi].copy()

df = df[~tekrar_maskesi].copy()

print(f"Birebir tekrar nedeniyle çıkarılan: {tekrar_sayisi}")
print(f"Tekilleştirme sonrası: {len(df)}")


# ============================================================
# 5. ÇÖP / FORM / FOOTER TESPİTİ
# ============================================================

def cop_nedeni(metin):

    kucuk = str(metin).casefold()

    # --------------------------------------------------------
    # A. ŞABLON / DOLDURULACAK ALANLAR
    # --------------------------------------------------------

    sablon_desenleri = [
        r"#{3,}",
        r"\.{5,}",
        r"_{5,}"
    ]

    for desen in sablon_desenleri:

        if re.search(desen, metin):
            return "Şablon/doldurulacak alan"

    # --------------------------------------------------------
    # B. İMZA / KURUMSAL FOOTER AĞIRLIĞI
    # --------------------------------------------------------

    footer_ifadeleri = [
        "müşteri imzası",
        "musteri imzasi",
        "banka imzası",
        "banka imzasi",
        "genel müdürlük",
        "genel mudurluk",
        "mersis numarası",
        "mersis no",
        "ticaret sicil",
        "kaşe",
        "kase"
    ]

    footer_sayisi = sum(
        ifade in kucuk
        for ifade in footer_ifadeleri
    )

    # Birden fazla footer/imza işareti varsa
    # adayın kirlenmiş olma ihtimali çok yüksek.
    if footer_sayisi >= 2:
        return "İmza/footer bilgisi"

    # --------------------------------------------------------
    # C. BOŞ FORM ALANLARI
    # --------------------------------------------------------

    form_ifadeleri = [
        "müşteri adı soyadı",
        "musteri adi soyadi",
        "müşteri numarası",
        "musteri numarasi",
        "kredi hesap numarası",
        "kredi hesap numarasi",
        "t.c. kimlik no",
        "tc kimlik no",
        "imza tarihi"
    ]

    form_sayisi = sum(
        ifade in kucuk
        for ifade in form_ifadeleri
    )

    if form_sayisi >= 2:
        return "Form alanları"

    # --------------------------------------------------------
    # D. TABLO BAŞLIKLARI
    # --------------------------------------------------------

    tablo_ifadeleri = [
        "taksit no",
        "taksit tutarı",
        "anapara tutarı",
        "faiz tutarı",
        "fon tutarı",
        "vergi tutarı",
        "kalan anapara",
        "ödeme tarihi"
    ]

    tablo_sayisi = sum(
        ifade in kucuk
        for ifade in tablo_ifadeleri
    )

    if tablo_sayisi >= 4:
        return "Tablo başlığı"

    # --------------------------------------------------------
    # E. ÇOK KISA / ANLAMSIZ YAPI
    # --------------------------------------------------------

    kelime_sayisi = len(str(metin).split())

    if kelime_sayisi < 30:
        return "30 kelimeden kısa"

    # --------------------------------------------------------
    # F. YARIM KALMIŞ CÜMLE
    # --------------------------------------------------------

    if not re.search(
        r'[.!?;:)"”’]$',
        str(metin).strip()
    ):
        return "Yarım kalmış metin"

    return None


# ============================================================
# 6. ÇÖP ADAYLARI TESPİT ET
# ============================================================

df["_silme_nedeni"] = df["metin"].apply(cop_nedeni)

cop_maskesi = df["_silme_nedeni"].notna()

coplar = df[cop_maskesi].copy()

temiz_df = df[~cop_maskesi].copy()

print(f"Kalite filtresiyle çıkarılan: {len(coplar)}")
print(f"Temiz aday sayısı: {len(temiz_df)}")


# ============================================================
# 7. KELİME SAYISINI YENİDEN HESAPLA
# ============================================================

temiz_df["kelime_sayisi"] = (
    temiz_df["metin"]
    .astype(str)
    .str.split()
    .str.len()
)


# ============================================================
# 8. GEÇİCİ SÜTUNLARI KALDIR
# ============================================================

temiz_df = temiz_df.drop(
    columns=[
        "_tekrar_anahtari",
        "_silme_nedeni"
    ],
    errors="ignore"
)


# ============================================================
# 9. TEMİZ CSV'Yİ KAYDET
# ============================================================

temiz_df.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 10. TEMİZLEME RAPORU
# ============================================================

neden_sayilari = (
    coplar["_silme_nedeni"]
    .value_counts()
    .to_dict()
)

rapor_satirlari = [
    {
        "islem": "Başlangıç aday sayısı",
        "adet": len(pd.read_csv(girdi_yolu))
    },
    {
        "islem": "Birebir tekrar nedeniyle çıkarılan",
        "adet": tekrar_sayisi
    },
    {
        "islem": "Kalite filtresiyle çıkarılan",
        "adet": len(coplar)
    },
    {
        "islem": "Son temiz aday sayısı",
        "adet": len(temiz_df)
    }
]

for neden, adet in neden_sayilari.items():

    rapor_satirlari.append({
        "islem": f"Silme nedeni: {neden}",
        "adet": adet
    })


rapor_df = pd.DataFrame(rapor_satirlari)

rapor_df.to_csv(
    rapor_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 11. KATEGORİ DAĞILIMI
# ============================================================

print("\n==========================================")
print("KATEGORİ DAĞILIMI")
print("==========================================")

kategori_dagilimi = (
    temiz_df["kategori"]
    .value_counts()
)

print(kategori_dagilimi.to_string())


# ============================================================
# 12. SONUÇ
# ============================================================

print("\n==========================================")
print("TEMİZLEME TAMAMLANDI")
print("==========================================")

print(f"Başlangıç: 381")
print(f"Tekrar çıkarılan: {tekrar_sayisi}")
print(f"Kalite filtresiyle çıkarılan: {len(coplar)}")
print(f"Son temiz aday: {len(temiz_df)}")

if len(temiz_df) > 0:

    print(
        f"Ortalama kelime: "
        f"{temiz_df['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"En kısa: "
        f"{temiz_df['kelime_sayisi'].min()}"
    )

    print(
        f"En uzun: "
        f"{temiz_df['kelime_sayisi'].max()}"
    )

print("\nTemiz aday dosyası:")
print(cikti_yolu)

print("\nTemizleme raporu:")
print(rapor_yolu)