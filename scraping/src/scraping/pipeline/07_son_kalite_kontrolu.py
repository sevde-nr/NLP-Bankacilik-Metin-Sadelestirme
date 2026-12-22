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
# 1. ARGÜMAN
# ============================================================

parser = argparse.ArgumentParser(
    description="Aday metinlerde son kalite kontrolü yapar."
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
    f"{BANKA_KODU}_aday_metinler_temiz.csv"
)

benzerlik_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_benzerlik_raporu.csv"
)

gecen_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_kalite_kontrol_gecen.csv"
)

kontrol_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_manuel_kontrol.csv"
)

silinen_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_kalite_kontrol_silinen.csv"
)


if not girdi_yolu.exists():
    raise FileNotFoundError(
        f"Girdi bulunamadı:\n{girdi_yolu}"
    )


# ============================================================
# 3. VERİLERİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

if benzerlik_yolu.exists():
    benzerlik_df = pd.read_csv(benzerlik_yolu)
else:
    benzerlik_df = pd.DataFrame()


print("==========================================")
print("SON KALİTE KONTROLÜ")
print("==========================================")
print(f"Banka: {config['banka_adi']}")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 4. NORMALİZASYON
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    m = str(metin)

    m = (
        m.replace("\u00ad", "")
         .replace("\u200b", "")
         .replace("\ufeff", "")
         .replace("\xa0", " ")
    )

    m = re.sub(
        r"\s+",
        " ",
        m
    )

    return m.strip()


def kelime_sayisi(metin):

    return len(
        re.findall(
            r"\b[\wÇĞİÖŞÜçğıöşü]+\b",
            str(metin),
            flags=re.UNICODE
        )
    )


# ============================================================
# 5. BENZERLİK BİLGİSİ
# ============================================================

# Benzerlik SILME nedeni değildir.
# Sadece ileride örnek seçerken bilgi olarak tutulur.

benzerlik_bilgisi = {}


if not benzerlik_df.empty:

    yuksek = benzerlik_df[
        benzerlik_df["benzerlik_yuzde"] >= 95
    ]

    for _, satir in yuksek.iterrows():

        id1 = int(
            satir["aday_id_1"]
        )

        id2 = int(
            satir["aday_id_2"]
        )

        oran = float(
            satir["benzerlik_yuzde"]
        )

        benzerlik_bilgisi.setdefault(
            id1,
            []
        ).append(
            (id2, oran)
        )

        benzerlik_bilgisi.setdefault(
            id2,
            []
        ).append(
            (id1, oran)
        )


def benzerlik_detayi(aday_id):

    try:
        aday_id = int(aday_id)
    except Exception:
        return ""

    eslesmeler = benzerlik_bilgisi.get(
        aday_id,
        []
    )

    if not eslesmeler:
        return ""

    eslesmeler = sorted(
        eslesmeler,
        key=lambda x: x[1],
        reverse=True
    )

    return " | ".join(
        f"{diger} (%{oran:.2f})"
        for diger, oran in eslesmeler
    )


# ============================================================
# 6. KESİN SİLİNECEK YAPILAR
# ============================================================

def kesin_silme_nedeni(metin):

    m = normalize(metin)
    lower = m.casefold()

    ks = kelime_sayisi(m)


    # --------------------------------------------------------
    # A) İMZA / TESLİM FORMU
    # --------------------------------------------------------

    imza_isaretleri = [
        "müşterinin adı soyadı",
        "müşteri'nin adı soyadı",
        "müşteri adı soyadı",
        "banka yetkilileri ad soyadı",
        "banka yetkilisi ad soyadı",
        "adı soyadı ve imzası",
        "ad soyadı ve imzası",
        "elden teslim aldım",
        "el yazısı ile yazınız",
        "altını imzalayınız",
        "müşteri imzası",
        "müşterinin imzası",
    ]

    imza_sayisi = sum(
        ifade.casefold() in lower
        for ifade in imza_isaretleri
    )

    if imza_sayisi >= 2:
        return "İMZA / TESLİM FORMU"


    # --------------------------------------------------------
    # B) BOŞ DOLDURMA ALANI
    # --------------------------------------------------------

    nokta_dizileri = len(
        re.findall(
            r"\.{5,}",
            m
        )
    )

    alt_cizgi_dizileri = len(
        re.findall(
            r"_{3,}",
            m
        )
    )

    if (
        nokta_dizileri >= 3
        or alt_cizgi_dizileri >= 3
    ):
        return "BOŞ DOLDURMA ALANI"


    # --------------------------------------------------------
    # C) ÖDEME PLANI / TABLO ŞABLONU
    # --------------------------------------------------------

    tablo_isaretleri = [
        "tak no",
        "taksit no",
        "taksit tarihi",
        "anapara",
        "kalan anapara",
        "taksit tutarı",
        "ödeme planı",
    ]

    tablo_sayisi = sum(
        ifade in lower
        for ifade in tablo_isaretleri
    )

    if tablo_sayisi >= 4:
        return "ÖDEME PLANI / TABLO ŞABLONU"


    # --------------------------------------------------------
    # D) ÜCRET / ORAN FORM ŞABLONU
    # --------------------------------------------------------

    alan_isaretleri = [
        "efektif yıllık faiz oranı (%)",
        "tahsis ücreti",
        "rehin tesis ücreti",
        "ekspertiz",
    ]

    alan_sayisi = sum(
        ifade in lower
        for ifade in alan_isaretleri
    )

    if (
        alan_sayisi >= 3
        and ks < 80
        and (
            m.count(":") >= 3
            or "1234.5678" in m
        )
    ):
        return "ÜCRET / ORAN FORM ŞABLONU"


    # --------------------------------------------------------
    # E) SAF BORÇ / TUTAR FORMU
    # --------------------------------------------------------

    borc_form_isaretleri = [
        "toplam borç",
        "toplam anapara",
        "toplam faiz",
        "toplam vergi",
        "toplam masraf",
    ]

    borc_form_sayisi = sum(
        ifade in lower
        for ifade in borc_form_isaretleri
    )

    if (
        borc_form_sayisi >= 3
        and m.count(":") >= 3
        and ks < 90
    ):
        return "BORÇ / TUTAR FORM ŞABLONU"


    return ""


# ============================================================
# 7. MANUEL KONTROL GEREKTİREN YAPILAR
# ============================================================

def kontrol_nedeni(metin):

    m = normalize(metin)
    lower = m.casefold()

    nedenler = []

    ks = kelime_sayisi(m)


    # --------------------------------------------------------
    # A) GERÇEK KURUMSAL FOOTER ŞÜPHESİ
    # --------------------------------------------------------
    #
    # ÖNEMLİ:
    # www.isbank.com.tr TEK BAŞINA footer değildir.
    # Gerçek sözleşme hükmünün parçası olabilir.
    #
    # Ancak birden fazla kurumsal iletişim bilgisi birlikte
    # bulunuyorsa manuel kontrol gerekir.
    # --------------------------------------------------------

    footer_isaretleri = [
        "mersis no",
        "ticaret sicil no",
        "esas faaliyet konusu",
        "0 850 724 0 724",
        "0392 228 36 06",
        "genel müdürlük",
    ]

    footer_sayisi = sum(
        ifade in lower
        for ifade in footer_isaretleri
    )

    if footer_sayisi >= 2:
        nedenler.append(
            "KURUMSAL FOOTER ŞÜPHESİ"
        )


    # --------------------------------------------------------
    # B) PDF KARAKTER BOZULMASI
    # --------------------------------------------------------

    if any(
        x in m
        for x in [
            "�",
            "□",
            "■",
        ]
    ):
        nedenler.append(
            "PDF KARAKTER BOZULMASI"
        )


    # --------------------------------------------------------
    # C) YOĞUN SAYISAL YAPI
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
        and ks < 100
    ):
        nedenler.append(
            "YOĞUN SAYISAL YAPI"
        )


    # --------------------------------------------------------
    # D) FORM YAPISI ŞÜPHESİ
    # --------------------------------------------------------

    if (
        m.count(":") >= 10
        and ks < 70
    ):
        nedenler.append(
            "FORM YAPISI ŞÜPHESİ"
        )


    # --------------------------------------------------------
    # E) AŞIRI KISA / YAPISAL OLARAK ŞÜPHELİ
    # --------------------------------------------------------

    if (
        ks < 35
        and (
            m.count(":") >= 5
            or m.count("/") >= 5
        )
    ):
        nedenler.append(
            "KISA FORM / TABLO ŞÜPHESİ"
        )


    return nedenler


# ============================================================
# 8. TÜM ADAYLARI İŞLE
# ============================================================

yeni_metinler = []
yeni_kelime_sayilari = []
durumlar = []
nedenler = []
benzerlikler = []


for _, satir in df.iterrows():

    metin = normalize(
        satir["metin"]
    )

    yeni_metinler.append(
        metin
    )

    yeni_kelime_sayilari.append(
        kelime_sayisi(
            metin
        )
    )


    # --------------------------------------------------------
    # Benzerlik ID'si
    # --------------------------------------------------------

    aday_id = None

    if "temiz_aday_id" in df.columns:
        aday_id = satir["temiz_aday_id"]

    elif "aday_id" in df.columns:
        aday_id = satir["aday_id"]


    if aday_id is not None:
        benzerlikler.append(
            benzerlik_detayi(
                aday_id
            )
        )
    else:
        benzerlikler.append(
            ""
        )


    # --------------------------------------------------------
    # Önce kesin silme
    # --------------------------------------------------------

    silme = kesin_silme_nedeni(
        metin
    )

    if silme:

        durumlar.append(
            "SIL"
        )

        nedenler.append(
            silme
        )

        continue


    # --------------------------------------------------------
    # Sonra manuel kontrol
    # --------------------------------------------------------

    kontrol = kontrol_nedeni(
        metin
    )

    if kontrol:

        durumlar.append(
            "KONTROL"
        )

        nedenler.append(
            " | ".join(
                kontrol
            )
        )

    else:

        durumlar.append(
            "GECER"
        )

        nedenler.append(
            ""
        )


# ============================================================
# 9. DATAFRAME'E EKLE
# ============================================================

df["metin"] = yeni_metinler

df["kelime_sayisi"] = (
    yeni_kelime_sayilari
)

df["kalite_durumu"] = (
    durumlar
)

df["kontrol_nedeni"] = (
    nedenler
)

df["yuksek_benzer_eslesmeler"] = (
    benzerlikler
)


# ============================================================
# 10. AYIR
# ============================================================

gecen = df[
    df["kalite_durumu"] == "GECER"
].copy()

kontrol = df[
    df["kalite_durumu"] == "KONTROL"
].copy()

silinen = df[
    df["kalite_durumu"] == "SIL"
].copy()


if not kontrol.empty:

    kontrol["manuel_karar"] = ""
    kontrol["manuel_not"] = ""


# ============================================================
# 11. KAYDET
# ============================================================

gecen.to_csv(
    gecen_yolu,
    index=False,
    encoding="utf-8-sig"
)

kontrol.to_csv(
    kontrol_yolu,
    index=False,
    encoding="utf-8-sig"
)

silinen.to_csv(
    silinen_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 12. RAPOR
# ============================================================

print()
print("==========================================")
print("SON KALİTE KONTROLÜ TAMAMLANDI")
print("==========================================")

print(
    f"Başlangıç: {len(df)}"
)

print(
    f"Doğrudan geçen: {len(gecen)}"
)

print(
    f"Manuel kontrol: {len(kontrol)}"
)

print(
    f"Silinecek: {len(silinen)}"
)


if not silinen.empty:

    print("\nSİLME NEDENLERİ")
    print("------------------------------------------")

    print(
        silinen["kontrol_nedeni"]
        .value_counts()
        .to_string()
    )


if not kontrol.empty:

    print("\nMANUEL KONTROL NEDENLERİ")
    print("------------------------------------------")

    tum_nedenler = []

    for deger in kontrol[
        "kontrol_nedeni"
    ].dropna():

        tum_nedenler.extend(
            str(deger).split(" | ")
        )

    print(
        pd.Series(
            tum_nedenler
        )
        .value_counts()
        .to_string()
    )


print("\nDoğrudan geçen:")
print(gecen_yolu)

print("\nManuel kontrol:")
print(kontrol_yolu)

print("\nSilinecek:")
print(silinen_yolu)

print()
print(
    "NOT: www.isbank.com.tr tek başına footer "
    "olarak değerlendirilmez."
)

print(
    "NOT: Yüksek benzerlik silme nedeni değildir; "
    "bilgi olarak korunur."
)