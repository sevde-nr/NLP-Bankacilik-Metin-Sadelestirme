import re
import pandas as pd
from pathlib import Path


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

proje = Path(__file__).resolve().parents[2]
candidates = proje / "data" / "candidates"

girdi_yolu = candidates / "garanti_aday_metinler_temiz.csv"

supheli_yolu = candidates / "garanti_supheli_adaylar.csv"
temiz_yolu = candidates / "garanti_kalite_kontrol_gecenler.csv"


# ============================================================
# 2. VERİYİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

print("==========================================")
print("SON KALİTE KONTROLÜ")
print("==========================================")
print(f"Kontrol edilecek aday: {len(df)}")


# ============================================================
# 3. ŞÜPHELİ METİN KONTROLÜ
# ============================================================

def kontrol_et(metin):

    metin = str(metin).strip()
    kucuk = metin.casefold()

    nedenler = []

    # --------------------------------------------------------
    # A. FOOTER / KURUMSAL BİLGİLER
    # --------------------------------------------------------

    footer_ifadeleri = [
        "mersis numarası",
        "mersis no",
        "mersis:",
        "ticaret sicil",
        "genel müdürlük",
        "genel mudurluk",
        "faaliyet konusu:",
        "internet adresi:",
        "telefon:",
        "faks:",
        "müşteri imzası",
        "musteri imzasi",
        "banka imzası",
        "banka imzasi",
        "kaşe",
        "kase"
    ]

    bulunan_footer = [
        ifade
        for ifade in footer_ifadeleri
        if ifade in kucuk
    ]

    if bulunan_footer:
        nedenler.append(
            "Footer/kurumsal bilgi: "
            + ", ".join(bulunan_footer)
        )

    # --------------------------------------------------------
    # B. FORM ALANLARI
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
        "tarih:",
        "imza:"
    ]

    bulunan_form = [
        ifade
        for ifade in form_ifadeleri
        if ifade in kucuk
    ]

    if len(bulunan_form) >= 2:
        nedenler.append(
            "Form alanları: "
            + ", ".join(bulunan_form)
        )

    # --------------------------------------------------------
    # C. ŞABLON / DOLDURULACAK ALAN
    # --------------------------------------------------------

    if re.search(r"#{3,}", metin):
        nedenler.append("### şablon alanı")

    if re.search(r"_{5,}", metin):
        nedenler.append("Alt çizgili boş alan")

    if re.search(r"\.{6,}", metin):
        nedenler.append("Noktalı boş alan")

    # --------------------------------------------------------
    # D. TABLO YOĞUNLUĞU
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

    if tablo_sayisi >= 3:
        nedenler.append(
            f"Tablo yapısı ({tablo_sayisi} gösterge)"
        )

    # --------------------------------------------------------
    # E. AŞIRI SAYI / SEMBOL YOĞUNLUĞU
    # --------------------------------------------------------

    karakter_sayisi = len(metin)

    if karakter_sayisi > 0:

        rakam_sayisi = len(
            re.findall(r"\d", metin)
        )

        rakam_orani = (
            rakam_sayisi / karakter_sayisi
        )

        if rakam_orani > 0.20:
            nedenler.append(
                f"Yüksek rakam yoğunluğu %{rakam_orani * 100:.1f}"
            )

    # --------------------------------------------------------
    # F. YARIM KALMIŞ METİN
    # --------------------------------------------------------

    if not re.search(
        r'[.!?;:)"”’]$',
        metin
    ):
        nedenler.append(
            "Cümle sonu eksik olabilir"
        )

    # --------------------------------------------------------
    # G. ÇOK KISA BAŞLIK / TANIM BENZERİ YAPI
    # --------------------------------------------------------

    kelime_sayisi = len(
        metin.split()
    )

    if kelime_sayisi < 30:
        nedenler.append(
            "30 kelimeden kısa"
        )

    # --------------------------------------------------------
    # SONUÇ
    # --------------------------------------------------------

    if nedenler:
        return " | ".join(nedenler)

    return ""


# ============================================================
# 4. TÜM ADAYLARI KONTROL ET
# ============================================================

df["suphe_nedeni"] = (
    df["metin"]
    .apply(kontrol_et)
)

supheli_df = df[
    df["suphe_nedeni"] != ""
].copy()

gecen_df = df[
    df["suphe_nedeni"] == ""
].copy()


# ============================================================
# 5. DOSYALARI KAYDET
# ============================================================

supheli_df.to_csv(
    supheli_yolu,
    index=False,
    encoding="utf-8-sig"
)

gecen_df = gecen_df.drop(
    columns=["suphe_nedeni"]
)

gecen_df.to_csv(
    temiz_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 6. RAPOR
# ============================================================

print("\n==========================================")
print("KALİTE KONTROLÜ TAMAMLANDI")
print("==========================================")

print(f"Toplam aday: {len(df)}")
print(f"Şüpheli aday: {len(supheli_df)}")
print(f"Kontrolden geçen: {len(gecen_df)}")

if len(supheli_df) > 0:

    print("\nŞüphe nedenleri:")

    tum_nedenler = []

    for neden in supheli_df["suphe_nedeni"]:

        tum_nedenler.extend(
            neden.split(" | ")
        )

    neden_serisi = pd.Series(
        tum_nedenler
    ).value_counts()

    print(
        neden_serisi.to_string()
    )


print("\nŞüpheli aday dosyası:")
print(supheli_yolu)

print("\nKontrolden geçen adaylar:")
print(temiz_yolu)

print(
    "\nNOT: Hiçbir aday otomatik olarak silinmedi."
)