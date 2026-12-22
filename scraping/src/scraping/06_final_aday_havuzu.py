import re
import pandas as pd
from pathlib import Path


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

proje = Path(__file__).resolve().parents[2]
candidates = proje / "data" / "candidates"

gecen_yolu = (
    candidates /
    "garanti_kalite_kontrol_gecenler.csv"
)

supheli_yolu = (
    candidates /
    "garanti_supheli_adaylar.csv"
)

cikti_yolu = (
    candidates /
    "garanti_final_aday_havuzu.csv"
)

rapor_yolu = (
    candidates /
    "garanti_final_aday_raporu.csv"
)


# ============================================================
# 2. DOSYALARI OKU
# ============================================================

gecen_df = pd.read_csv(gecen_yolu)
supheli_df = pd.read_csv(supheli_yolu)

print("==========================================")
print("FİNAL ADAY HAVUZU OLUŞTURMA")
print("==========================================")

print(f"Doğrudan kontrolden geçen: {len(gecen_df)}")
print(f"Şüpheli aday: {len(supheli_df)}")


# ============================================================
# 3. BELGE ADINI NORMALLEŞTİR
# ============================================================

def normalize_ad(metin):

    metin = str(metin).casefold()

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    return metin.strip()


supheli_df["_belge_norm"] = (
    supheli_df["belge_adi"]
    .apply(normalize_ad)
)


# ============================================================
# 4. ŞÜPHELİ ADAYLAR İÇİN KARARLAR
# ============================================================

# Burada manuel inceleme sonucunda verdiğimiz
# kararları tanımlıyoruz.
#
# "TUT"  -> footer temizlenerek final havuza eklenir.
# "SIL"  -> final havuza eklenmez.


def karar_ver(satir):

    belge = satir["_belge_norm"]
    aday_no = int(satir["aday_no"])

    # --------------------------------------------------------
    # TUTULACAKLAR
    # --------------------------------------------------------

    # Tüketici Kredisi Bilgilendirme
    if (
        "tüketici kredisi bilgilendirme" in belge
        and aday_no in [2, 4]
    ):
        return "TUT"

    # Tüketici Kredisi Sözleşmesi
    if (
        "tüketici kredisi sözleşmesi" in belge
        and aday_no in [5, 8]
    ):
        return "TUT"

    # Kur Korumalı Mevduat Sözleşmesi
    if (
        "kur korumalı" in belge
        and "bilgilendirme" not in belge
        and aday_no == 3
    ):
        return "TUT"

    # Paladyum Bilgilendirme
    if (
        "paladyum" in belge
        and "bilgi" in belge
        and aday_no == 1
    ):
        return "TUT"

    # Paladyum Sözleşmesi
    if (
        "paladyum" in belge
        and "sözleşmesi" in belge
        and "bilgi" not in belge
        and aday_no == 7
    ):
        return "TUT"

    # Bankacılık Hizmetleri
    if (
        "bankacılık hizmetleri" in belge
        and aday_no == 2
    ):
        return "TUT"

    # Geri kalan şüpheliler çıkarılacak.
    return "SIL"


supheli_df["karar"] = supheli_df.apply(
    karar_ver,
    axis=1
)


# ============================================================
# 5. FOOTER TEMİZLEME
# ============================================================

def footer_temizle(metin):

    metin = str(metin)

    # --------------------------------------------------------
    # Kurumsal / iletişim parçaları
    # --------------------------------------------------------

    desenler = [

        # MERSİS bilgisi
        r"Mersis\s+(?:Numarası|No)[^.;\n]*[.;]?",

        # Ticaret sicil bilgisi
        r"Ticaret\s+Sicil[^.;\n]*[.;]?",

        # İnternet adresi
        r"İnternet\s+Adresi\s*:[^.;\n]*[.;]?",

        # Telefon
        r"Telefon\s*:[^.;\n]*[.;]?",

        # Faks
        r"Faks\s*:[^.;\n]*[.;]?",

        # Tek başına imza ifadeleri
        r"Müşteri\s+İmzası",
        r"Banka\s+İmzası",

        # Kaşe
        r"Kaşe"
    ]

    for desen in desenler:

        metin = re.sub(
            desen,
            " ",
            metin,
            flags=re.IGNORECASE
        )

    # --------------------------------------------------------
    # "Genel Müdürlük" konusunda dikkatliyiz.
    #
    # Bu ifade gerçek cümlenin içinde geçebilir.
    # Bu nedenle her gördüğümüzde silmiyoruz.
    # Sadece açık bir footer satırı gibi görünüyorsa
    # temizliyoruz.
    # --------------------------------------------------------

    metin = re.sub(
        r"(?:^|\s)"
        r"Genel\s+Müdürlük\s*"
        r"[:\-]?\s*"
        r"(?=(?:Mersis|Ticaret|Telefon|Faks|$))",
        " ",
        metin,
        flags=re.IGNORECASE
    )

    # --------------------------------------------------------
    # Fazla boşlukları düzelt
    # --------------------------------------------------------

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    # Noktalama öncesindeki gereksiz boşluk
    metin = re.sub(
        r"\s+([.,;:])",
        r"\1",
        metin
    )

    return metin.strip()


# ============================================================
# 6. TUTULACAK ŞÜPHELİLERİ AYIR
# ============================================================

kurtarilan_df = supheli_df[
    supheli_df["karar"] == "TUT"
].copy()

cikarilan_df = supheli_df[
    supheli_df["karar"] == "SIL"
].copy()


print("\nManuel karar sonucu:")
print(f"Temizlenerek tutulacak: {len(kurtarilan_df)}")
print(f"Çıkarılacak: {len(cikarilan_df)}")


# ============================================================
# 7. FOOTER TEMİZLİĞİNİ UYGULA
# ============================================================

kurtarilan_df["metin"] = (
    kurtarilan_df["metin"]
    .apply(footer_temizle)
)

kurtarilan_df["kelime_sayisi"] = (
    kurtarilan_df["metin"]
    .str.split()
    .str.len()
)


# ============================================================
# 8. GEÇİCİ SÜTUNLARI KALDIR
# ============================================================

kurtarilan_df = kurtarilan_df.drop(
    columns=[
        "_belge_norm",
        "karar",
        "suphe_nedeni"
    ],
    errors="ignore"
)

gecen_df = gecen_df.drop(
    columns=[
        "suphe_nedeni"
    ],
    errors="ignore"
)


# ============================================================
# 9. İKİ GRUBU BİRLEŞTİR
# ============================================================

final_df = pd.concat(
    [
        gecen_df,
        kurtarilan_df
    ],
    ignore_index=True
)


# ============================================================
# 10. SON GÜVENLİK KONTROLLERİ
# ============================================================

# Boş metin oluşmuş mu?
final_df = final_df[
    final_df["metin"]
    .astype(str)
    .str.strip()
    .ne("")
].copy()


# Kelime sayısını tekrar hesapla.
final_df["kelime_sayisi"] = (
    final_df["metin"]
    .astype(str)
    .str.split()
    .str.len()
)


# Aynı metin yanlışlıkla iki kez bulunuyor mu?
final_df["_kontrol"] = (
    final_df["metin"]
    .astype(str)
    .str.casefold()
    .str.replace(
        r"\s+",
        " ",
        regex=True
    )
    .str.strip()
)

son_tekrar = int(
    final_df.duplicated(
        subset=["_kontrol"],
        keep=False
    ).sum()
)

final_df = final_df.drop(
    columns=["_kontrol"]
)


# ============================================================
# 11. FINAL CSV
# ============================================================

final_df.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 12. RAPOR
# ============================================================

rapor = pd.DataFrame([
    {
        "islem": "Kalite kontrolünden doğrudan geçen",
        "adet": len(gecen_df)
    },
    {
        "islem": "Şüphelilerden temizlenerek kurtarılan",
        "adet": len(kurtarilan_df)
    },
    {
        "islem": "Şüphelilerden çıkarılan",
        "adet": len(cikarilan_df)
    },
    {
        "islem": "Final aday havuzu",
        "adet": len(final_df)
    },
    {
        "islem": "Final havuzunda birebir tekrar grubuna giren satır",
        "adet": son_tekrar
    }
])

rapor.to_csv(
    rapor_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 13. KATEGORİ DAĞILIMI
# ============================================================

print("\n==========================================")
print("FINAL KATEGORİ DAĞILIMI")
print("==========================================")

print(
    final_df["kategori"]
    .value_counts()
    .to_string()
)


# ============================================================
# 14. SONUÇ
# ============================================================

print("\n==========================================")
print("FINAL ADAY HAVUZU OLUŞTURULDU")
print("==========================================")

print(
    f"Doğrudan geçen: {len(gecen_df)}"
)

print(
    f"Kurtarılan: {len(kurtarilan_df)}"
)

print(
    f"Çıkarılan: {len(cikarilan_df)}"
)

print(
    f"Final aday sayısı: {len(final_df)}"
)

print(
    f"Final havuzunda birebir tekrar grubuna "
    f"giren satır: {son_tekrar}"
)

if len(final_df) > 0:

    print(
        f"Ortalama kelime: "
        f"{final_df['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"En kısa: "
        f"{final_df['kelime_sayisi'].min()}"
    )

    print(
        f"En uzun: "
        f"{final_df['kelime_sayisi'].max()}"
    )

print("\nFinal aday dosyası:")
print(cikti_yolu)

print("\nRapor:")
print(rapor_yolu)