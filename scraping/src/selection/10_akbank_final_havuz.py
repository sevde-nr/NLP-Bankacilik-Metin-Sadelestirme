from pathlib import Path

import pandas as pd


# ============================================================
# DOSYA YOLLARI
# ============================================================

PROJE_KOK = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJE_KOK / "data" / "candidates"

GIRDI = CANDIDATES_DIR / "akbank_kaliteli_adaylar.csv"
CIKTI = CANDIDATES_DIR / "akbank_final_adaylar.csv"


# ============================================================
# MANUEL KAPSAM KONTROLÜNDE ÇIKARILAN ID'LER
# ============================================================

CIKARILACAK_IDLER = {
    102,
    103,
    112,
    141,
    312,
    1072,
    1768,
    1774,
    2268,
    2269,
    2271,
    2274,
    2275,
    2277,
    2306,
    2308,
    2314,
    2316,
    2319,
    2324,
    2485,
    2546,
    111,
    144,
    1795,
    2315,
}


def main():

    if not GIRDI.exists():
        raise FileNotFoundError(
            f"Girdi dosyası bulunamadı:\n{GIRDI}"
        )

    df = pd.read_csv(GIRDI)

    if "aday_id" not in df.columns:
        raise ValueError(
            "CSV içinde 'aday_id' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {list(df.columns)}"
        )

    baslangic_sayisi = len(df)

    # Gerçekten dosyada bulunan çıkarılacak ID'leri kontrol et
    bulunan_idler = set(
        df.loc[
            df["aday_id"].isin(CIKARILACAK_IDLER),
            "aday_id"
        ].astype(int)
    )

    bulunamayan_idler = CIKARILACAK_IDLER - bulunan_idler

    # Manuel kontrolde kapsam dışı bulunan kayıtları çıkar
    final_df = df[
        ~df["aday_id"].isin(CIKARILACAK_IDLER)
    ].copy()

    final_df = final_df.reset_index(drop=True)

    # Final sıra numarası ekle
    final_df.insert(
        0,
        "final_id",
        range(1, len(final_df) + 1)
    )

    final_df.to_csv(
        CIKTI,
        index=False,
        encoding="utf-8-sig"
    )

    print("=" * 70)
    print("AKBANK FİNAL ADAY HAVUZU HAZIRLANDI")
    print("=" * 70)

    print(f"Başlangıç kaliteli havuz : {baslangic_sayisi}")
    print(f"Manuel çıkarılan         : {len(bulunan_idler)}")
    print(f"Final Akbank havuzu      : {len(final_df)}")

    if bulunamayan_idler:
        print("\nUYARI - Girdi dosyasında bulunamayan ID'ler:")
        print(sorted(bulunamayan_idler))

    if "kategori" in final_df.columns:
        print("\nFİNAL KATEGORİ DAĞILIMI")
        print("-" * 70)
        print(
            final_df["kategori"]
            .value_counts()
        )

    print("\nÇıktı:")
    print(CIKTI)


if __name__ == "__main__":
    main()