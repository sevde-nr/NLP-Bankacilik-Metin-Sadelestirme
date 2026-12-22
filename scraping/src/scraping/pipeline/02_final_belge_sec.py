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
    description="Ön inceleme havuzundan final PDF listesini oluşturur."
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

girdi_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_belge_on_inceleme_v2.csv"
)

cikti_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_secili_pdf_linkleri.csv"
)

if not girdi_yolu.exists():
    raise FileNotFoundError(
        f"Girdi bulunamadı:\n{girdi_yolu}"
    )

df = pd.read_csv(girdi_yolu)


# ============================================================
# 2. YARDIMCI FONKSİYONLAR
# ============================================================

def temiz_metin(metin):

    if pd.isna(metin):
        return ""

    metin = str(metin)

    metin = (
        metin
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )

    metin = re.sub(
        r"\s+",
        " ",
        metin,
    )

    return metin.strip()


def bozuk_tarih_var_mi(baslik):
    """
    Örnek:
    01.202
    05.08.202
    gibi eksik yıl içeren başlıkları yakalar.
    """

    b = temiz_metin(baslik)

    return bool(
        re.search(
            r"(?<!\d)20\d{1}(?!\d)",
            b,
        )
    )


def kapsam_disi_mi(baslik):

    b = temiz_metin(baslik)

    kapsam_disi = [
        "ticari",
        "kurumsal",
        "kobi",
        "üye işyeri",
        "pos sözleş",
        "pos hizmet",
        "tüzel",
        "genel kredi sözleşmesi",
        "yatırım hizmet",
        "yatırım hesab",
        "ak yatırım",
        "türev",
        "viop",
        "sermaye piyasası",
        "pay piyasası",
        "futures and options",
        "sigorta",
        "kiralık kasa",
        "hgs",
        "kvkk",
        "kişisel verilerin korunması",
        "aydınlatma metni",
        "açık rıza",
        "kampanya",
        "promosyon",
    ]

    return any(
        ifade in b
        for ifade in kapsam_disi
    )


# ============================================================
# 3. KATEGORİYİ FİNALDE KONTROL ET
# ============================================================

def kategori_duzelt(satir):

    b = temiz_metin(
        satir["belge_adi"]
    )

    # Önce daha özel kategoriler.
    # Böylece "Akbank Direkt" geçen KMH belgesi
    # tüketici kredisine düşmez.

    if any(x in b for x in [
        "kredili mevduat",
        "artı para",
        "artıpara",
        "kmk sözleş",
    ]):
        return "Kredili Mevduat"

    if any(x in b for x in [
        "konut finans",
        "konut kredisi",
        "rehabilitasyon kredisi",
    ]):
        return "Konut Finansmanı"

    if any(x in b for x in [
        "ihtiyaç kredisi",
        "tüketici kredisi",
        "alışveriş kredisi",
        "akon alışveriş",
    ]):
        return "Tüketici Kredisi"

    return satir["kategori"]


# ============================================================
# 4. BAŞLIK AİLESİNİ FİNAL SEÇİM İÇİN NORMALLEŞTİR
# ============================================================

AYLAR = (
    "ocak|şubat|mart|nisan|mayıs|haziran|"
    "temmuz|ağustos|eylül|ekim|kasım|aralık"
)


def final_aile_olustur(baslik):

    b = temiz_metin(baslik)

    # Türkçe ibaresi sürüm farkı değildir
    b = re.sub(
        r"\b(?:türkçe|turkce)\b",
        " ",
        b,
    )

    # v1, v2, v3...
    b = re.sub(
        r"\bv\s*\d+\b",
        " ",
        b,
    )

    # Tam tarihler: 08.08.2026 / 08-08-2026
    b = re.sub(
        r"\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b",
        " ",
        b,
    )

    # Ay + yıl: Ocak 2025
    b = re.sub(
        rf"\b(?:{AYLAR})\s+20\d{{2}}\b",
        " ",
        b,
    )

    # Ay.yıl: 03.2022
    b = re.sub(
        r"\b\d{1,2}[./-]20\d{2}\b",
        " ",
        b,
    )

    # Tek başına yıl
    b = re.sub(
        r"\b20\d{2}\b",
        " ",
        b,
    )

    # Akbank doküman/sürüm kodları:
    # 6GC, 6DD, 6FC, 6DK vb.
    b = re.sub(
        r"\b\d+[a-zçğıöşü]{1,4}\b",
        " ",
        b,
    )

    # Bazı basit yazım farklarını birleştir
    b = b.replace(
        "kartlarıı",
        "kartları",
    )

    # Çoğul / tekil sözleşme farklarını normalize et
    b = re.sub(
        r"\bsözleşmeleri\b",
        "sözleşme",
        b,
    )

    b = re.sub(
        r"\bsözleşmesi\b",
        "sözleşme",
        b,
    )

    # "önbilgilendirme" / "ön bilgilendirme"
    b = b.replace(
        "önbilgilendirme",
        "ön bilgilendirme",
    )

    # Noktalama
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


# ============================================================
# 5. BAŞLANGIÇ HAVUZU
# ============================================================

aday = df[
    df["indirme_adayi"].isin(
        ["EVET", "KONTROL"]
    )
].copy()

baslangic = len(aday)


# ============================================================
# 6. KAPSAM DIŞILARI TEKRAR KONTROL ET
# ============================================================

aday = aday[
    ~aday["belge_adi"]
    .apply(kapsam_disi_mi)
].copy()


# ============================================================
# 7. BOZUK TARİHLERİ ÇIKAR
# ============================================================

aday = aday[
    ~aday["belge_adi"]
    .apply(bozuk_tarih_var_mi)
].copy()


# ============================================================
# 8. KATEGORİLERİ DÜZELT
# ============================================================

aday["kategori"] = aday.apply(
    kategori_duzelt,
    axis=1,
)


UYGUN_KATEGORILER = {
    "Bankacılık Hizmetleri",
    "Hesap ve Mevduat",
    "Konut Finansmanı",
    "Kredi Kartı",
    "Kredili Mevduat",
    "Taşıt Kredisi",
    "Tüketici Kredisi",
    "Para Transferleri",
    "Ödeme ve Fatura",
}

aday = aday[
    aday["kategori"].isin(
        UYGUN_KATEGORILER
    )
].copy()


# ============================================================
# 9. TARİH
# ============================================================

aday["baslik_tarihi"] = pd.to_datetime(
    aday["baslik_tarihi"],
    errors="coerce",
)


# ============================================================
# 10. FİNAL BELGE AİLESİ
# ============================================================

aday["final_aile"] = (
    aday["belge_adi"]
    .apply(final_aile_olustur)
)


# ============================================================
# 11. SEÇİM GRUBU
# ============================================================

# Sözleşme ile bilgilendirme formunu birbirine ezdirmiyoruz.
#
# Aynı ürün:
# - sözleşme
# - ön bilgilendirme
#
# ayrı belge olarak kalabilir.

def tur_grubu(tur):

    if pd.isna(tur):
        return "Diğer"

    tur = str(tur)

    if tur == "Sözleşme":
        return "Sözleşme"

    if tur in [
        "Bilgilendirme Formu",
        "Sözleşme Öncesi Bilgi Formu",
        "Bilgi Formu",
    ]:
        return "Bilgilendirme"

    if tur in [
        "Form",
        "Başvuru Formu",
    ]:
        return "Form"

    if tur == "Talimat":
        return "Talimat"

    if tur == "Taahhütname":
        return "Taahhütname"

    return "Diğer"


aday["tur_grubu"] = (
    aday["belge_turu"]
    .apply(tur_grubu)
)

aday["secim_grubu"] = (
    aday["final_aile"]
    + " || "
    + aday["tur_grubu"]
)


# ============================================================
# 12. HER GRUPTAN EN İYİ BELGEYİ SEÇ
# ============================================================

def en_iyi_belgeyi_sec(grup):

    grup = grup.copy()

    # EVET varsa KONTROL yerine onu tercih et.
    evet = grup[
        grup["indirme_adayi"] == "EVET"
    ]

    if not evet.empty:
        grup = evet.copy()

    # Tarihli kayıt varsa en güncelini seç.
    tarihli = grup[
        grup["baslik_tarihi"].notna()
    ]

    if not tarihli.empty:

        tarihli = tarihli.sort_values(
            "baslik_tarihi",
            ascending=False,
        )

        return tarihli.iloc[0]

    # Tarih yoksa kaybetme.
    return grup.iloc[0]


secilenler = []

for _, grup in aday.groupby(
    "secim_grubu",
    dropna=False,
):

    secilenler.append(
        en_iyi_belgeyi_sec(grup)
    )


final = pd.DataFrame(
    secilenler
).copy()


# ============================================================
# 13. SON TEKRAR TEMİZLİĞİ
# ============================================================

final = final.drop_duplicates(
    subset=["kaynak_url"],
    keep="first",
).copy()


# ============================================================
# 14. ÇIKTI
# ============================================================

final = final[
    [
        "belge_adi",
        "kaynak_url",
        "kategori",
        "belge_turu",
        "final_aile",
        "baslik_tarihi",
        "surum_durumu",
        "indirme_adayi",
    ]
].copy()

final = final.sort_values(
    [
        "kategori",
        "final_aile",
        "belge_turu",
    ]
).reset_index(drop=True)

final.insert(
    0,
    "belge_id",
    range(1, len(final) + 1),
)

final.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 15. RAPOR
# ============================================================

print("\n==========================================")
print("FINAL BELGE SEÇİMİ")
print("==========================================")

print(
    f"Banka: {config['banka_adi']}"
)

print(
    f"Toplam kaynak belge: {len(df)}"
)

print(
    f"EVET + KONTROL başlangıç: {baslangic}"
)

print(
    f"Final seçilen belge: {len(final)}"
)


print("\nKATEGORİ DAĞILIMI")
print("------------------------------------------")

print(
    final["kategori"]
    .value_counts()
    .to_string()
)


print("\nBELGE TÜRÜ DAĞILIMI")
print("------------------------------------------")

print(
    final["belge_turu"]
    .value_counts()
    .to_string()
)


print("\nSÜRÜM DAĞILIMI")
print("------------------------------------------")

print(
    final["surum_durumu"]
    .value_counts()
    .to_string()
)


print("\nSEÇİLEN BELGELER")
print("------------------------------------------")

for _, satir in final.iterrows():

    print(
        f"{satir['belge_id']:03d} | "
        f"{satir['kategori']} | "
        f"{satir['belge_turu']} | "
        f"{satir['belge_adi']}"
    )


print("\n==========================================")
print("TAMAMLANDI")
print("==========================================")

print("\nSeçili PDF listesi:")
print(cikti_yolu)

print(
    "\nNOT: Henüz hiçbir PDF indirilmedi."
)