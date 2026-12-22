import argparse
import re
from pathlib import Path

import pandas as pd


# ============================================================
# AYARLAR
# ============================================================

MIN_KELIME = 35
MAX_KELIME = 200

PROJE_KOK = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJE_KOK / "data" / "candidates"


# ============================================================
# TEMEL FONKSIYONLAR
# ============================================================

def temiz_metin(metin):
    if pd.isna(metin):
        return ""

    metin = str(metin)
    metin = metin.replace("\u00a0", " ")
    metin = metin.replace("\u200b", "")
    metin = re.sub(r"\s+", " ", metin)

    return metin.strip()


def kelime_sayisi(metin):
    return len(re.findall(r"\S+", temiz_metin(metin)))


def normalize_duplicate(metin):
    s = temiz_metin(metin).casefold()

    s = (
        s.replace("“", '"')
        .replace("”", '"')
        .replace("„", '"')
        .replace("’", "'")
        .replace("‘", "'")
    )

    s = re.sub(r"\s+", " ", s)

    return s.strip()


def parantez_dengeli_mi(metin):
    return (
        metin.count("(") == metin.count(")")
        and metin.count("[") == metin.count("]")
    )


# ============================================================
# BAŞLANGIÇ / BİTİŞ
# ============================================================

def supheli_baslangic_var_mi(metin):
    s = temiz_metin(metin)

    if not s:
        return True

    # 1. ...
    # 1.2 ...
    # 3.2.1 ...
    if re.match(r"^\d+(?:\.\d+)*[\.\)]?\s+", s):
        return False

    eslesme = re.match(
        r"^[\"'“”‘’(\[]*([A-Za-zÇĞİÖŞÜçğıöşü]+)",
        s
    )

    if not eslesme:
        return False

    ilk_kelime = eslesme.group(1)

    if ilk_kelime[0].islower():
        return True

    devam_kelimeleri = {
        "ve",
        "veya",
        "ile",
        "ise",
        "ancak",
        "fakat",
        "çünkü",
        "dolayısıyla",
        "ayrıca",
        "bununla",
        "buna",
        "bunu",
        "bunların",
        "bu",
        "halinde",
        "durumunda",
        "nedeniyle",
        "sebebiyle",
        "kapsamında",
        "uyarınca",
        "göre",
    }

    return ilk_kelime.casefold() in devam_kelimeleri


def supheli_bitis_var_mi(metin):
    s = temiz_metin(metin)

    if not s:
        return True

    return s[-1] not in ".?!"


# ============================================================
# FORM / TABLO / PDF ARTIFAKTI
# ============================================================

def form_tablo_var_mi(metin):
    s = temiz_metin(metin)
    lower = s.casefold()

    # Noktalı/alt çizgili doldurma alanları
    if re.search(r"(?:\.{5,}|_{4,}|…{2,}|(?:…\s*){2,})", s):
        return True

    # Bozuk PDF karakter dizisi
    if re.search(r"\bjcb[a-zA-Z0-9+/=]{8,}", s):
        return True

    tablo_kaliplari = [
        r"müşteri numarası\s*:\s*adı[- ]soyadı\s*:",
        r"masrafın tanımı\s+ürün adı\s+ücreti\s+tahsilat periyodu",
        r"ürün adı\s+ücreti\s+tahsilat periyodu",
        r"müşteri adı[- ]soyadı\s*:",
        r"müşteri adı\s*:",
        r"müşteri soyadı\s*:",
        r"t\.?c\.?\s*kimlik\s*(?:no|numarası)\s*:",
        r"adres[i]?\s*:",
        r"telefon[u]?\s*:",
        r"imza\s*:",
    ]

    for kalip in tablo_kaliplari:
        if re.search(kalip, lower, flags=re.IGNORECASE):
            return True

    # Akbank'ta görülen birleşmiş kimlik/form blokları.
    form_alanlari = [
        r"\bmüşteri numarası\b",
        r"\btckn\b",
        r"\btc kimlik\b",
        r"\bt\.c\. kimlik\b",
        r"\badı[/ -]*soyadı\b",
        r"\badı soyadı\b",
        r"\btebligat adresi\b",
        r"\be[- ]?posta adresi\b",
        r"\btelefon numarası\b",
        r"\bcep telefonu\b",
    ]

    form_eslesme_sayisi = sum(
        1 for kalip in form_alanlari
        if re.search(kalip, lower, flags=re.IGNORECASE)
    )

    # Bir metinde birden fazla kimlik/form alanı birlikteyse
    # normal hukuki paragraf değil, form artığı olma ihtimali yüksek.
    if form_eslesme_sayisi >= 3:
        return True

    # Çok sayıda "Alan:" biçimi
    kolonlar = re.findall(
        r"\b[A-Za-zÇĞİÖŞÜçğıöşü]"
        r"[A-Za-zÇĞİÖŞÜçğıöşü\s/-]{1,30}\s*:",
        s
    )

    if len(kolonlar) >= 5:
        return True

    return False


# ============================================================
# ŞABLON
# ============================================================

def sablon_var_mi(metin):
    s = temiz_metin(metin)
    lower = s.casefold()

    if "örnektir" in lower:
        return True

    koseli_icerikler = re.findall(r"\[([^\]]+)\]", s)

    if len(koseli_icerikler) >= 2:
        return True

    sablon_kelimeleri = {
        "varsa",
        "ise",
        "müşteri",
        "tahsilat",
        "doldur",
        "doldurunuz",
        "belirt",
        "belirtiniz",
        "seç",
        "seçiniz",
    }

    for icerik in koseli_icerikler:
        icerik_lower = icerik.casefold()

        if any(
            kelime in icerik_lower
            for kelime in sablon_kelimeleri
        ):
            return True

    return False


# ============================================================
# BİRLEŞMİŞ BÖLÜM
# ============================================================

def birlesmis_bolum_var_mi(metin):
    s = temiz_metin(metin)

    kontrol = s[20:]

    basliklar = re.findall(
        r"(?:^|\s)"
        r"\d{1,2}\.\s+"
        r"[A-ZÇĞİÖŞÜ]"
        r"[A-ZÇĞİÖŞÜ0-9 /(),'-]{4,}",
        kontrol
    )

    return len(basliklar) >= 2


# ============================================================
# TANIM / SÖZLÜK BLOĞU
# ============================================================

def tanim_blogu_var_mi(metin):
    s = temiz_metin(metin)
    lower = s.casefold()

    if re.match(r"^(tanımlar|terimler listesi)\b", lower):
        return True

    tanim_sayisi = len(
        re.findall(
            r"\b[A-ZÇĞİÖŞÜ]"
            r"[A-Za-zÇĞİÖŞÜçğıöşü\s/-]{1,35}\s*:",
            s
        )
    )

    return tanim_sayisi >= 5


# ============================================================
# KAPSAM DIŞI İÇERİK
# ============================================================

def kapsam_disi_var_mi(metin):
    """
    Projemizin bireysel/perakende bankacılık odağının dışında kalan
    yatırım ve sermaye piyasası ağırlıklı metinleri yakalar.
    """
    lower = temiz_metin(metin).casefold()

    guclu_kaliplar = [
        "sermaye piyasası",
        "yatırım hizmet",
        "yatırım kuruluş",
        "yatırım danışman",
        "portföy yönet",
        "menkul kıymet",
        "merkezi kayıt kuruluş",
        "takasbank",
        "borsa istanbul",
        "açığa satış",
        "ödünç alma",
        "ödünç verme",
        "vadeli işlem",
        "opsiyon sözleş",
        "türev araç",
        "halka arz",
        "ak yatırım",
    ]

    bulunanlar = [
        kalip
        for kalip in guclu_kaliplar
        if kalip in lower
    ]

    # Bu terimler tek başlarına da güçlü kapsam dışı sinyaldir.
    tek_basina_guclu = [
        "sermaye piyasası",
        "yatırım hizmet",
        "yatırım kuruluş",
        "portföy yönet",
        "menkul kıymet",
        "takasbank",
        "borsa istanbul",
        "açığa satış",
        "ödünç alma",
        "ödünç verme",
        "türev araç",
        "halka arz",
        "ak yatırım",
    ]

    if any(kalip in lower for kalip in tek_basina_guclu):
        return True

    # Diğer yatırım sinyallerinden en az iki tanesi varsa da kapsam dışı.
    return len(bulunanlar) >= 2


def kapsam_kontrolu_gerekli_mi(metin):
    """
    Doğrudan çıkarmadığımız fakat final seçimde insan gözüyle
    kontrol edilmesi gereken ticari/dış ticaret içerikleri.
    """
    lower = temiz_metin(metin).casefold()

    kontrol_kelimeleri = [
        "akreditif",
        "ithalat",
        "ihracat",
        "dış ticaret",
        "teminat mektubu",
    ]

    bulunan = sum(
        1
        for kelime in kontrol_kelimeleri
        if kelime in lower
    )

    return bulunan >= 2


# ============================================================
# KALİTE DEĞERLENDİRMESİ
# ============================================================

def kalite_degerlendir(metin):
    metin = temiz_metin(metin)

    nedenler = []
    kritik = False

    ks = kelime_sayisi(metin)

    # 1Kredi..., 3Yıllık... gibi PDF dipnot birleşmeleri
    if re.match(
        r"^\d+[A-Za-zÇĞİÖŞÜçğıöşü]",
        metin
    ):
        nedenler.append("yapisik_dipnot")
        kritik = True

    if ks < MIN_KELIME:
        nedenler.append("cok_kisa")
        kritik = True

    if ks > MAX_KELIME:
        nedenler.append("cok_uzun")
        kritik = True

    if supheli_baslangic_var_mi(metin):
        nedenler.append("supheli_baslangic")
        kritik = True

    if supheli_bitis_var_mi(metin):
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

    if birlesmis_bolum_var_mi(metin):
        nedenler.append("birlesmis_bolum")
        kritik = True

    if tanim_blogu_var_mi(metin):
        nedenler.append("tanim_blogu")
        kritik = True

    if kapsam_disi_var_mi(metin):
        nedenler.append("kapsam_disi_yatirim")
        kritik = True

    kapsam_kontrol = kapsam_kontrolu_gerekli_mi(metin)

    if kapsam_kontrol:
        nedenler.append("kapsam_kontrolu")

    if kritik:
        kalite = "C_CIKAR"
    elif kapsam_kontrol:
        kalite = "B_KONTROL"
    else:
        kalite = "A_TEMIZ"

    return kalite, "; ".join(nedenler)


# ============================================================
# ANA PROGRAM
# ============================================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--banka",
        required=True,
        choices=["garanti", "akbank", "isbankasi"],
        help="İşlenecek banka kodu"
    )

    args = parser.parse_args()
    banka = args.banka

    girdi = CANDIDATES_DIR / f"{banka}_aday_metinler.csv"
    cikti = CANDIDATES_DIR / f"{banka}_kaliteli_adaylar.csv"
    rapor = CANDIDATES_DIR / f"{banka}_kalite_raporu.csv"

    if not girdi.exists():
        raise FileNotFoundError(
            f"Girdi dosyası bulunamadı:\n{girdi}"
        )

    df = pd.read_csv(girdi)

    if "metin" not in df.columns:
        raise ValueError(
            "CSV içinde 'metin' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {list(df.columns)}"
        )

    # --------------------------------------------------------
    # METİN TEMİZLİĞİ
    # --------------------------------------------------------

    df["metin"] = df["metin"].apply(temiz_metin)

    df["kelime_sayisi_yeni"] = (
        df["metin"].apply(kelime_sayisi)
    )

    # --------------------------------------------------------
    # KALİTE DEĞERLENDİRMESİ
    # --------------------------------------------------------

    sonuclar = df["metin"].apply(
        kalite_degerlendir
    )

    df["kalite"] = sonuclar.apply(
        lambda x: x[0]
    )

    df["kalite_nedeni"] = sonuclar.apply(
        lambda x: x[1]
    )

    # --------------------------------------------------------
    # EXACT DUPLICATE
    # --------------------------------------------------------

    df["_duplicate_key"] = df["metin"].apply(
        normalize_duplicate
    )

    kalite_onceligi = {
        "A_TEMIZ": 0,
        "B_KONTROL": 1,
        "C_CIKAR": 2,
    }

    df["_kalite_sira"] = df["kalite"].map(
        kalite_onceligi
    )

    df = df.sort_values(
        by=["_duplicate_key", "_kalite_sira"],
        kind="stable"
    )

    duplicate_mask = df.duplicated(
        subset="_duplicate_key",
        keep="first"
    )

    exact_duplicate_sayisi = int(
        duplicate_mask.sum()
    )

    df.loc[
        duplicate_mask,
        "kalite"
    ] = "C_CIKAR"

    bos_neden_mask = (
        duplicate_mask
        & (df["kalite_nedeni"].fillna("") == "")
    )

    df.loc[
        bos_neden_mask,
        "kalite_nedeni"
    ] = "exact_duplicate"

    ek_neden_mask = (
        duplicate_mask
        & (df["kalite_nedeni"].fillna("") != "")
        & (~df["kalite_nedeni"].fillna("").str.contains(
            r"(?:^|;\s*)exact_duplicate(?:;|$)",
            regex=True
        ))
    )

    df.loc[
        ek_neden_mask,
        "kalite_nedeni"
    ] = (
        df.loc[
            ek_neden_mask,
            "kalite_nedeni"
        ]
        + "; exact_duplicate"
    )

    # Orijinal CSV sırasına dön
    df = df.sort_index()

    # --------------------------------------------------------
    # NİHAİ HAVUZ
    # --------------------------------------------------------

    final_df = df[
        df["kalite"].isin(
            ["A_TEMIZ", "B_KONTROL"]
        )
    ].copy()

    final_df = final_df.drop(
        columns=[
            "_duplicate_key",
            "_kalite_sira"
        ],
        errors="ignore"
    )

    rapor_df = df.drop(
        columns=[
            "_duplicate_key",
            "_kalite_sira"
        ],
        errors="ignore"
    )

    # --------------------------------------------------------
    # KAYDET
    # --------------------------------------------------------

    final_df.to_csv(
        cikti,
        index=False,
        encoding="utf-8-sig"
    )

    rapor_df.to_csv(
        rapor,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # RAPOR
    # --------------------------------------------------------

    print("=" * 70)
    print(
        f"{banka.upper()} NİHAİ ADAY "
        f"KALİTE KONTROLÜ TAMAMLANDI"
    )
    print("=" * 70)

    print(f"Başlangıç aday      : {len(df)}")
    print(f"Exact duplicate     : {exact_duplicate_sayisi}")
    print(f"Nihai kaliteli havuz: {len(final_df)}")

    print("\nKALİTE DAĞILIMI")
    print("-" * 70)
    print(df["kalite"].value_counts())

    if "kategori" in df.columns:
        print("\nKATEGORİ x KALİTE")
        print("-" * 70)

        print(
            pd.crosstab(
                df["kategori"],
                df["kalite"]
            )
        )

    print("\nEN SIK NEDENLER")
    print("-" * 70)

    nedenler = (
        df["kalite_nedeni"]
        .fillna("")
        .str.split("; ")
        .explode()
    )

    nedenler = nedenler[
        nedenler != ""
    ]

    if len(nedenler):
        print(
            nedenler
            .value_counts()
            .head(20)
        )
    else:
        print("Kalite sorunu bulunmadı.")

    print("\nÇıktılar:")
    print(cikti)
    print(rapor)


if __name__ == "__main__":
    main()