import re
from pathlib import Path

import pandas as pd


# ============================================================
# DOSYA YOLLARI
# ============================================================

PROJE_KOK = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJE_KOK / "data" / "candidates"

GIRDI = CANDIDATES_DIR / "akbank_kaliteli_adaylar.csv"
CIKTI = CANDIDATES_DIR / "akbank_son_kapsam_kontrolu.csv"


# ============================================================
# ŞÜPHELİ KAPSAM KALIPLARI
# ============================================================

KALIPLAR = {
    "sermaye_piyasasi": [
        r"\bsermaye piyas",
        r"\bsermaye artır",
    ],

    "yatirim_hizmetleri": [
        r"\byatırım hizmet",
        r"\byatırım kuruluş",
        r"\byatırım danışman",
        r"\bportföy yönet",
        r"\bak yatırım",
    ],

    "borsa_islemleri": [
        r"\bborsa\b",
        r"\bborsa istanbul",
        r"\bbist\b",
        r"\bseans\b",
        r"\bkurtaj\b",
    ],

    "menkul_kiymet": [
        r"\bmenkul kıymet",
        r"\bsermaye piyasası arac",
        r"\bsermaye piyasası araç",
    ],

    "takas_saklama": [
        r"\btakasbank\b",
        r"\bmerkezi kayıt kuruluş",
        r"\bmkk\b",
        r"\bsaklama hizmet",
        r"\bsaklama kuruluş",
    ],

    "odunc_aciga_satis": [
        r"\baçığa satış",
        r"\bödünç alma",
        r"\bödünç verme",
        r"\bödünç kıymet",
    ],

    "turev_islemler": [
        r"\btürev araç",
        r"\bvadeli işlem",
        r"\bopsiyon sözleş",
        r"\bvadeli işlem ve opsiyon",
    ],

    "fon_tefas": [
        r"\btefas\b",
        r"\byatırım fon",
        r"\bfon pay",
    ],

    "yatirim_emri": [
        r"\balım emri",
        r"\bsatım emri",
        r"\balım/satım em",
        r"\balım ve satım em",
        r"\bemir iletim",
    ],
}


# ============================================================
# FONKSİYONLAR
# ============================================================

def temiz_metin(metin):
    if pd.isna(metin):
        return ""

    return re.sub(
        r"\s+",
        " ",
        str(metin)
    ).strip()


def supheli_nedenleri_bul(metin):
    """
    Metnin hangi yatırım/sermaye piyasası sinyallerini
    içerdiğini bulur.

    Otomatik TUT/ÇIKAR kararı vermez.
    """
    lower = temiz_metin(metin).casefold()

    nedenler = []

    for neden, kaliplar in KALIPLAR.items():
        if any(
            re.search(kalip, lower, flags=re.IGNORECASE)
            for kalip in kaliplar
        ):
            nedenler.append(neden)

    return nedenler


# ============================================================
# ANA PROGRAM
# ============================================================

def main():

    if not GIRDI.exists():
        raise FileNotFoundError(
            f"Girdi dosyası bulunamadı:\n{GIRDI}"
        )

    df = pd.read_csv(GIRDI)

    if "metin" not in df.columns:
        raise ValueError(
            "CSV içinde 'metin' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {list(df.columns)}"
        )

    df["metin"] = df["metin"].apply(temiz_metin)

    # Her satır için şüpheli kapsam nedenlerini bul
    neden_listeleri = df["metin"].apply(
        supheli_nedenleri_bul
    )

    # En az bir kapsam sinyali bulunanları seç
    supheli_mask = neden_listeleri.apply(
        lambda x: len(x) > 0
    )

    supheli_df = df[
        supheli_mask
    ].copy()

    supheli_df["kapsam_nedeni"] = (
        neden_listeleri[supheli_mask]
        .apply(lambda x: "; ".join(x))
    )

    # Manuel karar için boş sütunlar
    supheli_df["manuel_karar"] = ""
    supheli_df["manuel_not"] = ""

    # Daha rahat kontrol için önemli sütunları öne al
    one_alinacaklar = [
        "aday_id",
        "banka",
        "kategori",
        "belge_adi",
        "metin",
        "kapsam_nedeni",
        "manuel_karar",
        "manuel_not",
    ]

    mevcut_on_sutunlar = [
        sutun
        for sutun in one_alinacaklar
        if sutun in supheli_df.columns
    ]

    diger_sutunlar = [
        sutun
        for sutun in supheli_df.columns
        if sutun not in mevcut_on_sutunlar
    ]

    supheli_df = supheli_df[
        mevcut_on_sutunlar + diger_sutunlar
    ]

    # Aday ID varsa ona göre sırala
    if "aday_id" in supheli_df.columns:
        supheli_df = supheli_df.sort_values(
            "aday_id"
        )

    supheli_df.to_csv(
        CIKTI,
        index=False,
        encoding="utf-8-sig"
    )

    # ========================================================
    # RAPOR
    # ========================================================

    print("=" * 70)
    print("AKBANK SON KAPSAM KONTROL LİSTESİ HAZIRLANDI")
    print("=" * 70)

    print(f"Kaliteli Akbank havuzu : {len(df)}")
    print(f"Şüpheli kapsam adayı   : {len(supheli_df)}")
    print(
        f"Doğrudan şüpheli olmayan: "
        f"{len(df) - len(supheli_df)}"
    )

    if len(supheli_df) > 0:

        print("\nKAPSAM NEDENLERİ")
        print("-" * 70)

        nedenler = (
            supheli_df["kapsam_nedeni"]
            .str.split("; ")
            .explode()
            .value_counts()
        )

        print(nedenler)

        if "kategori" in supheli_df.columns:
            print("\nŞÜPHELİ KAYITLARIN KATEGORİ DAĞILIMI")
            print("-" * 70)
            print(
                supheli_df["kategori"]
                .value_counts()
            )

    print("\nÇıktı:")
    print(CIKTI)


if __name__ == "__main__":
    main()