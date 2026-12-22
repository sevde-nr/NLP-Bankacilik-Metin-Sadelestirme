import argparse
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
    description="Son kalite kontrolünden geçen metinlerden final aday havuzu oluşturur."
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

cikti_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_final_aday_havuzu.csv"
)


if not girdi_yolu.exists():
    raise FileNotFoundError(
        f"Kalite kontrolünden geçen aday dosyası bulunamadı:\n"
        f"{girdi_yolu}"
    )


# ============================================================
# 3. VERİLERİ OKU
# ============================================================

gecen_df = pd.read_csv(girdi_yolu)

if kontrol_yolu.exists():
    kontrol_df = pd.read_csv(kontrol_yolu)
else:
    kontrol_df = pd.DataFrame()

if silinen_yolu.exists():
    silinen_df = pd.read_csv(silinen_yolu)
else:
    silinen_df = pd.DataFrame()


print("==========================================")
print("FINAL ADAY HAVUZU")
print("==========================================")
print(f"Banka: {config['banka_adi']}")
print(f"Doğrudan geçen aday: {len(gecen_df)}")
print(f"Manuel kontrole ayrılan: {len(kontrol_df)}")
print(f"Silinen: {len(silinen_df)}")


# ============================================================
# 4. SADECE GEÇENLERİ FINAL HAVUZUNA AL
# ============================================================
#
# Proje kararı:
#
# GECER   -> final havuzuna alınır
# KONTROL -> final havuzuna alınmaz
# SIL     -> final havuzuna alınmaz
#
# Manuel kontrol grubundaki metinler kaybedilmez.
# Ayrı CSV dosyasında kayıt olarak kalmaya devam eder.
# ============================================================

final_df = gecen_df.copy()


# ============================================================
# 5. FINAL ID
# ============================================================

final_df = final_df.reset_index(drop=True)

final_df.insert(
    0,
    "final_aday_id",
    range(1, len(final_df) + 1)
)


# ============================================================
# 6. GEREKSİZ KALİTE KONTROL SÜTUNLARINI ÇIKAR
# ============================================================

gereksiz_sutunlar = [
    "kalite_durumu",
    "kontrol_nedeni",
]

final_df = final_df.drop(
    columns=[
        sutun
        for sutun in gereksiz_sutunlar
        if sutun in final_df.columns
    ]
)


# ============================================================
# 7. KAYDET
# ============================================================

final_df.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 8. RAPOR
# ============================================================

print()
print("==========================================")
print("FINAL ADAY HAVUZU OLUŞTURULDU")
print("==========================================")

print(f"Final aday sayısı: {len(final_df)}")

print(
    f"Final havuzuna alınmayan manuel kontrol adayı: "
    f"{len(kontrol_df)}"
)

print(
    f"Final havuzuna alınmayan silinmiş aday: "
    f"{len(silinen_df)}"
)


if "kategori" in final_df.columns and not final_df.empty:

    print("\nKATEGORİ DAĞILIMI")
    print("------------------------------------------")

    print(
        final_df["kategori"]
        .value_counts()
        .to_string()
    )


if "kelime_sayisi" in final_df.columns and not final_df.empty:

    print("\nKELİME İSTATİSTİĞİ")
    print("------------------------------------------")

    print(
        f"Ortalama: "
        f"{final_df['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Minimum: "
        f"{final_df['kelime_sayisi'].min()}"
    )

    print(
        f"Maksimum: "
        f"{final_df['kelime_sayisi'].max()}"
    )


if (
    "yuksek_benzer_eslesmeler" in final_df.columns
    and not final_df.empty
):

    benzer_aday = (
        final_df["yuksek_benzer_eslesmeler"]
        .fillna("")
        .astype(str)
        .str.strip()
        .ne("")
        .sum()
    )

    print(
        f"\n%95+ benzer eşleşmesi bulunan final aday: "
        f"{benzer_aday}"
    )


print("\nFinal aday havuzu:")
print(cikti_yolu)

print()
print(
    "NOT: Manuel kontrol adayları final havuzuna "
    "dahil edilmemiştir."
)

print(
    "NOT: Benzerlik bilgisi korunmuştur; "
    "benzerlik nedeniyle otomatik silme yapılmamıştır."
)