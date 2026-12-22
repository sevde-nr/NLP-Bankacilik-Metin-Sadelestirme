import re
from pathlib import Path

import pandas as pd


# ============================================================
# DOSYA YOLLARI
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

GIRDI = ROOT / "data" / "candidates" / "garanti_aday_metinler.csv"

CIKTI = ROOT / "data" / "candidates" / "garanti_kaliteli_adaylar.csv"
RAPOR = ROOT / "data" / "candidates" / "garanti_kalite_raporu.csv"


# ============================================================
# AYARLAR
# ============================================================

MIN_KELIME = 35
MAX_KELIME = 200


# ============================================================
# TEMEL FONKSİYONLAR
# ============================================================

def temiz_metin(metin):
    if pd.isna(metin):
        return ""

    return re.sub(r"\s+", " ", str(metin)).strip()


def kelime_sayisi(metin):
    return len(
        re.findall(
            r"\b[\wÇĞİÖŞÜçğıöşü]+\b",
            str(metin),
            flags=re.UNICODE,
        )
    )


def normalize_duplicate(metin):
    """
    Exact duplicate kontrolünde biçim farklarının aynı metni
    farklı göstermesini engeller.
    """
    s = temiz_metin(metin).casefold()
    s = s.replace("’", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\s+", " ", s)
    return s.strip()


# ============================================================
# BAŞLANGIÇ / BİTİŞ KONTROLÜ
# ============================================================

def baslangic_temiz_mi(metin):
    s = temiz_metin(metin)

    if not s:
        return False

    madde_kaliplari = [
        r"^\d+\.\s+",
        r"^\d+\.\d+(?:\.\d+)*\.?\s*",
        r"^\d+\)\s*",
        r"^[a-zçğıöşü]\)\s*",
        r"^\([a-zçğıöşü]\)\s*",
        r"^madde\s+\d+\b",
    ]

    if any(
        re.match(k, s, flags=re.IGNORECASE)
        for k in madde_kaliplari
    ):
        return True

    eslesme = re.match(
        r'^[“"\'(]*([A-Za-zÇĞİÖŞÜçğıöşü]+)',
        s,
    )

    if not eslesme:
        return True

    ilk = eslesme.group(1)

    # Açık biçimde önceki parçanın devamı.
    if ilk[0].islower():
        return False

    supheli = {
        "ve",
        "veya",
        "ancak",
        "ise",
        "ile",
        "için",
        "dolayı",
        "dolayısıyla",
    }

    if ilk.casefold() in supheli:
        return False

    return True


def bitis_temiz_mi(metin):
    s = temiz_metin(metin)

    if not s:
        return False

    s = s.rstrip(' "\'”’)]}')

    return bool(s) and s[-1] in ".!?"


def parantez_dengeli_mi(metin):
    return (
        metin.count("(") == metin.count(")")
        and metin.count("[") == metin.count("]")
    )


# ============================================================
# FORM / TABLO / ŞABLON
# ============================================================

def form_tablo_var_mi(metin):
    s = temiz_metin(metin)
    lower = s.casefold()

    # ........, ________, ……… gibi doldurma alanları
    if re.search(r"(?:\.{5,}|_{4,}|…{2,}|(?:…\s*){2,})", s):
        return True

    # PDF bozulması
    if re.search(r"\bjcb[a-zA-Z0-9+/=]{8,}", s):
        return True

    form_ifadeleri = [
        "müşteri numarası",
        "müşteri no",
        "adı-soyadı",
        "adı soyadı",
        "müşterinin adı soyadı",
        "müşteri adı soyadı",
        "müşteri imzası",
        "müşterinin imzası",
        "t.c. kimlik no",
        "tc kimlik no",
        "cep telefonu",
        "telefon no",
        "kaşe imza",
        "şube kaşesi",
        "banka yetkilisi",
    ]

    form_sayisi = sum(
        ifade in lower
        for ifade in form_ifadeleri
    )

    if form_sayisi >= 2:
        return True

    # Çok sayıda form etiketi
    etiket_sayisi = len(
        re.findall(
            r"\b(?:"
            r"müşteri numarası|"
            r"adı[- ]soyadı|"
            r"adres|"
            r"telefon|"
            r"tarih|"
            r"imza"
            r")\s*:",
            lower,
        )
    )

    if etiket_sayisi >= 2:
        return True

    tablo_kaliplari = [
        r"masrafın tanımı\s+ürün adı",
        r"ürün adı\s+ücreti\s+tahsilat periyodu",
        r"ücret türü\s+ücret tutarı",
        r"faiz oranı\s+yıllık maliyet oranı",
        r"masrafın tanımı.*tahsilat periyodu",
        r"müşteri numarası\s*:\s*adı[- ]soyadı\s*:",
    ]

    if any(
        re.search(k, lower)
        for k in tablo_kaliplari
    ):
        return True

    return False


def sablon_var_mi(metin):
    s = temiz_metin(metin)
    lower = s.casefold()

    if "örnektir" in lower:
        return True

    # [Rehin Tesis ücreti varsa] gibi doldurulabilir şablon alanları
    koseli_icerikler = re.findall(r"\[[^\]]+\]", s)

    if koseli_icerikler:
        sablon_kelimeleri = [
            "varsa",
            "ise",
            "müşteri",
            "tahsilat",
            "doldur",
            "belirt",
            "seç",
        ]

        for icerik in koseli_icerikler:
            ic = icerik.casefold()

            if any(
                kelime in ic
                for kelime in sablon_kelimeleri
            ):
                return True

    if len(koseli_icerikler) >= 2:
        return True

    return False


# ============================================================
# METİN ORTASINDA YENİ BÖLÜM / MADDE
# ============================================================

def ortada_yeni_bolum_var_mi(metin):
    """
    Bir adayın içinde birbirinden bağımsız birkaç bölümün
    yanlışlıkla birleşmiş olma ihtimalini yakalar.

    Örn:
    "... açıklama. 5. EKSPERTİZ ÜCRETİ ..."
    """

    s = temiz_metin(metin)

    if not s:
        return False

    # İlk karakterlerdeki normal madde numarasını kontrol etmiyoruz.
    govde = s[20:] if len(s) > 20 else ""

    if not govde:
        return False

    # Ortada başlayan numaralı ana bölüm.
    ana_bolumler = re.findall(
        r"(?<!\d)(?:^|\s)"
        r"(\d{1,2})\.\s+"
        r"(?=[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ\s/-]{3,})",
        govde,
    )

    if ana_bolumler:
        return True

    # Aynı metinde birden fazla açık numaralı bölüm başlığı.
    basliklar = re.findall(
        r"(?:^|\s)"
        r"\d{1,2}\.\s+"
        r"[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ\s/-]{3,}",
        s,
    )

    if len(basliklar) >= 2:
        return True

    return False


# ============================================================
# KAPSAM KONTROLÜ
# ============================================================

def kapsam_disi_mi(metin):
    lower = temiz_metin(metin).casefold()

    terimler = [
        "dış ticaret",
        "ithalat",
        "ihracat",
        "akreditif",
        "vesaik mukabili",
        "mal mukabili",
        "ihracat bedeli",
        "ithalat bedeli",
        "türev işlem",
        "vadeli işlem ve opsiyon",
        "sermaye piyasası aracı",
        "yatırım danışmanlığı",
        "portföy yönetimi",
        "merkezi kayıt kuruluşu",
        "borsa istanbul",
    ]

    return any(
        terim in lower
        for terim in terimler
    )


# ============================================================
# KALİTE DEĞERLENDİRME
# ============================================================

def kalite_degerlendir(metin):
    metin = temiz_metin(metin)

    nedenler = []
    kritik = False

    ks = kelime_sayisi(metin)
    # PDF dipnot numarasının kelimeye yapışması:
       # 1Kredi..., 3Yıllık... gibi.
    if re.match(r"^\d+[A-Za-zÇĞİÖŞÜçğıöşü]", metin):
        nedenler.append("yapisik_dipnot")
        kritik = True

    if ks < MIN_KELIME:
        nedenler.append("cok_kisa")
        kritik = True

    if ks > MAX_KELIME:
        nedenler.append("cok_uzun")
        kritik = True

    if not baslangic_temiz_mi(metin):
        nedenler.append("supheli_baslangic")
        kritik = True

    if not bitis_temiz_mi(metin):
        nedenler.append("supheli_bitis")
        kritik = True

    if not parantez_dengeli_mi(metin):
        nedenler.append("dengesiz_parantez")
        kritik = True

    if form_tablo_var_mi(metin):
        nedenler.append("form_tablo")
        kritik = True

    if sablon_var_mi(metin):
        nedenler.append("sablon")
        kritik = True

    if ortada_yeni_bolum_var_mi(metin):
        nedenler.append("birlesmis_bolum")
        kritik = True

    kapsam = kapsam_disi_mi(metin)

    if kapsam:
        nedenler.append("kapsam_kontrolu")

    if kritik:
        kalite = "C_CIKAR"

    elif kapsam:
        kalite = "B_KONTROL"

    else:
        kalite = "A_TEMIZ"

    return kalite, nedenler, ks


# ============================================================
# VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(
        f"Girdi bulunamadı:\n{GIRDI}"
    )

df = pd.read_csv(GIRDI)

if "metin" not in df.columns:
    raise KeyError(
        "CSV içinde 'metin' sütunu bulunamadı."
    )

df["metin"] = df["metin"].apply(temiz_metin)


# ============================================================
# KALİTE KONTROLÜ
# ============================================================

sonuclar = df["metin"].apply(kalite_degerlendir)

df["kalite"] = sonuclar.apply(lambda x: x[0])

df["kalite_nedeni"] = sonuclar.apply(
    lambda x: " | ".join(x[1]) if x[1] else "temiz"
)

df["kelime_sayisi_yeni"] = sonuclar.apply(
    lambda x: x[2]
)


# ============================================================
# EXACT DUPLICATE KONTROLÜ
# ============================================================

df["_duplicate_key"] = df["metin"].apply(
    normalize_duplicate
)

# Önce kalite sıralaması:
# A_TEMIZ > B_KONTROL > C_CIKAR
kalite_sirasi = {
    "A_TEMIZ": 0,
    "B_KONTROL": 1,
    "C_CIKAR": 2,
}

df["_kalite_sira"] = (
    df["kalite"]
    .map(kalite_sirasi)
    .fillna(9)
)

df = df.sort_values(
    by=[
        "_kalite_sira",
        "belge_id",
        "belge_aday_no",
    ],
    kind="stable",
)

# Aynı normalize edilmiş metnin ilk ve en kaliteli örneğini tut.
df["duplicate"] = df.duplicated(
    subset=["_duplicate_key"],
    keep="first",
)

duplicate_sayisi = int(df["duplicate"].sum())

df.loc[
    df["duplicate"],
    "kalite_nedeni"
] = (
    df.loc[df["duplicate"], "kalite_nedeni"]
    .astype(str)
    .apply(
        lambda x:
        "exact_duplicate"
        if x == "temiz"
        else x + " | exact_duplicate"
    )
)

df.loc[
    df["duplicate"],
    "kalite"
] = "C_CIKAR"


# ============================================================
# TEMİZ HAVUZ
# ============================================================

kaliteli_df = df[
    df["kalite"].isin(
        ["A_TEMIZ", "B_KONTROL"]
    )
].copy()

kaliteli_df = kaliteli_df.sort_values(
    by=[
        "kalite",
        "kategori",
        "belge_id",
        "belge_aday_no",
    ],
    kind="stable",
).reset_index(drop=True)

kaliteli_df.insert(
    0,
    "kaliteli_aday_id",
    range(1, len(kaliteli_df) + 1),
)

# Geçici teknik sütunları çıktıdan kaldır.
kaliteli_df = kaliteli_df.drop(
    columns=[
        "_duplicate_key",
        "_kalite_sira",
        "duplicate",
    ],
    errors="ignore",
)

rapor_df = df.drop(
    columns=[
        "_duplicate_key",
        "_kalite_sira",
    ],
    errors="ignore",
).copy()


# ============================================================
# KAYDET
# ============================================================

kaliteli_df.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig",
)

rapor_df.to_csv(
    RAPOR,
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# RAPOR
# ============================================================

print("=" * 70)
print("GARANTİ NİHAİ ADAY KALİTE KONTROLÜ TAMAMLANDI")
print("=" * 70)

print(f"Başlangıç aday      : {len(df)}")
print(f"Exact duplicate     : {duplicate_sayisi}")
print(f"Nihai kaliteli havuz: {len(kaliteli_df)}")

print("\nKALİTE DAĞILIMI")
print("-" * 70)

print(
    df["kalite"]
    .value_counts()
    .to_string()
)

print("\nKATEGORİ x KALİTE")
print("-" * 70)

print(
    pd.crosstab(
        df["kategori"],
        df["kalite"],
    ).to_string()
)

print("\nEN SIK NEDENLER")
print("-" * 70)

nedenler = (
    df["kalite_nedeni"]
    .astype(str)
    .str.split(r"\s*\|\s*")
    .explode()
)

nedenler = nedenler[
    nedenler != "temiz"
]

if not nedenler.empty:
    print(
        nedenler
        .value_counts()
        .head(20)
        .to_string()
    )
else:
    print("Sorun bulunmadı.")

print("\nÇıktılar:")
print(CIKTI)
print(RAPOR)