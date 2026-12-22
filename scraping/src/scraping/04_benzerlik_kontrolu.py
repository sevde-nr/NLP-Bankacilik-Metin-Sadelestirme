import re
import pandas as pd

from pathlib import Path
from difflib import SequenceMatcher


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

proje = Path(__file__).resolve().parents[2]

candidates = proje / "data" / "candidates"

girdi_yolu = (
    candidates /
    "garanti_aday_metinler_temiz.csv"
)

cikti_yolu = (
    candidates /
    "garanti_benzer_metinler.csv"
)


# ============================================================
# 2. VERİYİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

print("==========================================")
print("BENZER METİN KONTROLÜ")
print("==========================================")

print(f"Toplam temiz aday: {len(df)}")


# ============================================================
# 3. BENZERLİK İÇİN NORMALLEŞTİRME
# ============================================================

def normalize(metin):

    metin = str(metin).casefold()

    # Noktalama işaretlerini boşluğa çevir.
    metin = re.sub(
        r"[^\w\sçğıöşü]",
        " ",
        metin
    )

    # Sayıları koruyoruz.
    # Çünkü 14 gün ile 30 gün gibi farklar
    # hukuki açıdan önemli olabilir.

    # Fazla boşlukları temizle.
    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    return metin.strip()


df["_normalize"] = (
    df["metin"]
    .astype(str)
    .apply(normalize)
)


# ============================================================
# 4. BENZERLİK EŞİĞİ
# ============================================================

# %85 ve üzerindeki çiftleri raporlayacağız.
#
# Burada otomatik silme YOK.
# Sadece inceleme listesi oluşturuyoruz.

BENZERLIK_ESIGI = 0.85


# ============================================================
# 5. METİNLERİ KARŞILAŞTIR
# ============================================================

benzer_ciftler = []

toplam = len(df)

for i in range(toplam):

    metin_1 = df.iloc[i]["_normalize"]

    for j in range(i + 1, toplam):

        metin_2 = df.iloc[j]["_normalize"]

        # ----------------------------------------------------
        # HIZLI UZUNLUK KONTROLÜ
        # ----------------------------------------------------

        uzunluk_1 = len(metin_1)
        uzunluk_2 = len(metin_2)

        if uzunluk_1 == 0 or uzunluk_2 == 0:
            continue

        oran = min(
            uzunluk_1,
            uzunluk_2
        ) / max(
            uzunluk_1,
            uzunluk_2
        )

        # Uzunlukları çok farklıysa yüksek benzerlik
        # çıkması zaten düşük ihtimal.
        if oran < 0.65:
            continue

        # ----------------------------------------------------
        # BENZERLİK
        # ----------------------------------------------------

        benzerlik = SequenceMatcher(
            None,
            metin_1,
            metin_2,
            autojunk=False
        ).ratio()

        if benzerlik >= BENZERLIK_ESIGI:

            satir_1 = df.iloc[i]
            satir_2 = df.iloc[j]

            benzer_ciftler.append({

                "benzerlik": round(
                    benzerlik,
                    4
                ),

                "benzerlik_yuzde": round(
                    benzerlik * 100,
                    2
                ),

                "kategori_1":
                    satir_1["kategori"],

                "belge_1":
                    satir_1["belge_adi"],

                "aday_no_1":
                    satir_1["aday_no"],

                "metin_1":
                    satir_1["metin"],

                "kategori_2":
                    satir_2["kategori"],

                "belge_2":
                    satir_2["belge_adi"],

                "aday_no_2":
                    satir_2["aday_no"],

                "metin_2":
                    satir_2["metin"]
            })

    # İlerlemeyi görelim.
    if (
        (i + 1) % 25 == 0
        or i + 1 == toplam
    ):

        print(
            f"Kontrol edilen: "
            f"{i + 1}/{toplam}"
        )


# ============================================================
# 6. SONUÇ DATAFRAME
# ============================================================

benzer_df = pd.DataFrame(
    benzer_ciftler
)

if len(benzer_df) > 0:

    # En çok benzeyenler en üstte.
    benzer_df = benzer_df.sort_values(
        by="benzerlik",
        ascending=False
    )

    benzer_df.to_csv(
        cikti_yolu,
        index=False,
        encoding="utf-8-sig"
    )

else:

    # Hiç eşleşme çıkmazsa yine de
    # boş CSV oluştur.
    pd.DataFrame(
        columns=[
            "benzerlik",
            "benzerlik_yuzde",
            "kategori_1",
            "belge_1",
            "aday_no_1",
            "metin_1",
            "kategori_2",
            "belge_2",
            "aday_no_2",
            "metin_2"
        ]
    ).to_csv(
        cikti_yolu,
        index=False,
        encoding="utf-8-sig"
    )


# ============================================================
# 7. ÖZET
# ============================================================

print("\n==========================================")
print("BENZERLİK KONTROLÜ TAMAMLANDI")
print("==========================================")

print(f"Toplam temiz aday: {len(df)}")

print(
    f"%{BENZERLIK_ESIGI * 100:.0f} ve üzeri "
    f"benzer çift: {len(benzer_df)}"
)

if len(benzer_df) > 0:

    print(
        "En yüksek benzerlik: "
        f"%{benzer_df['benzerlik_yuzde'].max():.2f}"
    )

    print(
        "En düşük raporlanan benzerlik: "
        f"%{benzer_df['benzerlik_yuzde'].min():.2f}"
    )

print("\nSonuç dosyası:")
print(cikti_yolu)

print(
    "\nNOT: Bu aşamada hiçbir aday otomatik olarak silinmedi."
)