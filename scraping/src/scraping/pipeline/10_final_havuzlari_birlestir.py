import pandas as pd

from config import CANDIDATES_DIR, klasorleri_hazirla


# ============================================================
# 1. HAZIRLIK
# ============================================================

klasorleri_hazirla()

BANKALAR = [
    "garanti",
    "isbankasi",
    "akbank",
]

cikti_yolu = CANDIDATES_DIR / "tum_bankalar_final_aday_havuzu.csv"


# ============================================================
# 2. FINAL HAVUZLARI OKU
# ============================================================

veriler = []

for banka in BANKALAR:

    dosya_yolu = (
        CANDIDATES_DIR /
        f"{banka}_final_aday_havuzu.csv"
    )

    if not dosya_yolu.exists():
        raise FileNotFoundError(
            f"Final aday havuzu bulunamadı:\n{dosya_yolu}"
        )

    df = pd.read_csv(dosya_yolu)

    df["banka"] = banka

    veriler.append(df)

    print(
        f"{banka}: {len(df)} aday okundu."
    )


# ============================================================
# 3. BİRLEŞTİR
# ============================================================

birlesik = pd.concat(
    veriler,
    ignore_index=True
)

birlesik.insert(
    0,
    "genel_aday_id",
    range(1, len(birlesik) + 1)
)


# ============================================================
# 4. KAYDET
# ============================================================

birlesik.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 5. RAPOR
# ============================================================

print()
print("==========================================")
print("FINAL HAVUZLAR BİRLEŞTİRİLDİ")
print("==========================================")

print(f"Toplam aday: {len(birlesik)}")

print("\nBANKA DAĞILIMI")
print("------------------------------------------")
print(
    birlesik["banka"]
    .value_counts()
    .to_string()
)

if "kategori" in birlesik.columns:

    print("\nKATEGORİ DAĞILIMI")
    print("------------------------------------------")

    print(
        birlesik["kategori"]
        .value_counts()
        .to_string()
    )

    print("\nBANKA x KATEGORİ")
    print("------------------------------------------")

    print(
        pd.crosstab(
            birlesik["banka"],
            birlesik["kategori"]
        ).to_string()
    )

if "kelime_sayisi" in birlesik.columns:

    print("\nKELİME İSTATİSTİĞİ")
    print("------------------------------------------")

    print(
        f"Ortalama: "
        f"{birlesik['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Minimum: "
        f"{birlesik['kelime_sayisi'].min()}"
    )

    print(
        f"Maksimum: "
        f"{birlesik['kelime_sayisi'].max()}"
    )

print("\nBirleşik final havuzu:")
print(cikti_yolu)