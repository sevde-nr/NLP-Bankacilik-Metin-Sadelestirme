import argparse
import re
from difflib import SequenceMatcher

import pandas as pd

from config import (
    BANKALAR,
    CANDIDATES_DIR,
    banka_config,
    klasorleri_hazirla,
    BENZERLIK_ESIGI,
)


# ============================================================
# 1. ARGÜMAN
# ============================================================

parser = argparse.ArgumentParser(
    description="Temiz aday metinler arasında yüksek benzerlikleri bulur."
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

cikti_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_benzerlik_raporu.csv"
)

if not girdi_yolu.exists():
    raise FileNotFoundError(
        f"Temiz aday dosyası bulunamadı:\n{girdi_yolu}"
    )


# ============================================================
# 3. VERİYİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

zorunlu = {
    "temiz_aday_id",
    "belge_id",
    "kategori",
    "belge_adi",
    "metin",
}

eksik = zorunlu - set(df.columns)

if eksik:
    raise ValueError(
        f"Eksik sütunlar: {eksik}"
    )


print("==========================================")
print("BENZERLİK KONTROLÜ")
print("==========================================")
print(f"Banka: {config['banka_adi']}")
print(f"Temiz aday sayısı: {len(df)}")
print(
    f"Benzerlik eşiği: "
    f"%{BENZERLIK_ESIGI * 100:.0f}"
)
print()


# ============================================================
# 4. KARŞILAŞTIRMA NORMALİZASYONU
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    m = str(metin).casefold()

    m = (
        m.replace("“", '"')
         .replace("”", '"')
         .replace("’", "'")
         .replace("‘", "'")
         .replace("\u00ad", "")
         .replace("\xa0", " ")
    )

    # Noktalama farklılıklarının etkisini azalt.
    m = re.sub(
        r"[^\wçğıöşü]+",
        " ",
        m,
        flags=re.UNICODE
    )

    m = re.sub(
        r"\s+",
        " ",
        m
    )

    return m.strip()


df["_norm"] = (
    df["metin"]
    .apply(normalize)
)


# ============================================================
# 5. HIZLI ÖN ELEME İÇİN KELİME KÜMELERİ
# ============================================================

def kelime_kumesi(metin):

    return set(
        metin.split()
    )


df["_kelimeler"] = (
    df["_norm"]
    .apply(kelime_kumesi)
)

df["_uzunluk"] = (
    df["_norm"]
    .str.len()
)


# ============================================================
# 6. JACCARD BENZERLİĞİ
# ============================================================

def jaccard(kume1, kume2):

    if not kume1 or not kume2:
        return 0.0

    birlesim = (
        kume1 | kume2
    )

    if not birlesim:
        return 0.0

    return (
        len(kume1 & kume2)
        / len(birlesim)
    )


# ============================================================
# 7. ÇİFTLERİ KARŞILAŞTIR
# ============================================================

sonuclar = []

toplam = len(df)

karsilastirma_sayisi = 0
detayli_karsilastirma = 0


for i in range(toplam):

    if (
        i == 0
        or (i + 1) % 100 == 0
        or i + 1 == toplam
    ):
        print(
            f"İlerleme: {i + 1}/{toplam}"
        )

    satir1 = df.iloc[i]

    norm1 = satir1["_norm"]
    uzunluk1 = satir1["_uzunluk"]
    kelimeler1 = satir1["_kelimeler"]

    for j in range(i + 1, toplam):

        satir2 = df.iloc[j]

        karsilastirma_sayisi += 1

        norm2 = satir2["_norm"]
        uzunluk2 = satir2["_uzunluk"]

        if not norm1 or not norm2:
            continue

        # ----------------------------------------------------
        # UZUNLUK ÖN ELEME
        # ----------------------------------------------------
        # %85 SequenceMatcher benzerliği için çok farklı
        # uzunluklardaki iki metnin eşik üstüne çıkması mümkün
        # değildir. Önce bunları eliyoruz.
        # ----------------------------------------------------

        uzun = max(
            uzunluk1,
            uzunluk2
        )

        kisa = min(
            uzunluk1,
            uzunluk2
        )

        if uzun == 0:
            continue

        uzunluk_orani = (
            kisa / uzun
        )

        if uzunluk_orani < 0.75:
            continue

        # ----------------------------------------------------
        # JACCARD ÖN ELEME
        # ----------------------------------------------------

        jac = jaccard(
            kelimeler1,
            satir2["_kelimeler"]
        )

        # Burada eşiği düşük tutuyoruz.
        # Amaç yalnızca açıkça alakasız çiftleri elemek.
        if jac < 0.35:
            continue

        # ----------------------------------------------------
        # DETAYLI SEQUENCEMATCHER
        # ----------------------------------------------------

        detayli_karsilastirma += 1

        oran = SequenceMatcher(
            None,
            norm1,
            norm2,
            autojunk=False
        ).ratio()

        if oran < BENZERLIK_ESIGI:
            continue

        sonuclar.append(
            {
                "aday_id_1":
                    satir1["temiz_aday_id"],

                "aday_id_2":
                    satir2["temiz_aday_id"],

                "benzerlik":
                    round(oran, 4),

                "benzerlik_yuzde":
                    round(oran * 100, 2),

                "jaccard":
                    round(jac, 4),

                "kategori_1":
                    satir1["kategori"],

                "kategori_2":
                    satir2["kategori"],

                "belge_id_1":
                    satir1["belge_id"],

                "belge_id_2":
                    satir2["belge_id"],

                "belge_adi_1":
                    satir1["belge_adi"],

                "belge_adi_2":
                    satir2["belge_adi"],

                "metin_1":
                    satir1["metin"],

                "metin_2":
                    satir2["metin"],
            }
        )


# ============================================================
# 8. RAPOR DATAFRAME
# ============================================================

rapor = pd.DataFrame(
    sonuclar
)

if not rapor.empty:

    rapor = rapor.sort_values(
        by="benzerlik",
        ascending=False
    ).reset_index(
        drop=True
    )

    rapor.insert(
        0,
        "benzer_cift_id",
        range(1, len(rapor) + 1)
    )


# ============================================================
# 9. KAYDET
# ============================================================

rapor.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 10. ÖZET
# ============================================================

print()
print("==========================================")
print("BENZERLİK KONTROLÜ TAMAMLANDI")
print("==========================================")

print(
    f"Temiz aday: {len(df)}"
)

print(
    f"Toplam olası çift: "
    f"{karsilastirma_sayisi}"
)

print(
    f"Detaylı karşılaştırılan çift: "
    f"{detayli_karsilastirma}"
)

print(
    f"%{BENZERLIK_ESIGI * 100:.0f} ve üzeri "
    f"benzer çift: {len(rapor)}"
)


if not rapor.empty:

    print("\nBENZERLİK ARALIKLARI")
    print("------------------------------------------")

    yuzde_100 = (
        rapor["benzerlik_yuzde"] >= 99.99
    ).sum()

    yuzde_95 = (
        (
            rapor["benzerlik_yuzde"] >= 95
        )
        &
        (
            rapor["benzerlik_yuzde"] < 99.99
        )
    ).sum()

    yuzde_90 = (
        (
            rapor["benzerlik_yuzde"] >= 90
        )
        &
        (
            rapor["benzerlik_yuzde"] < 95
        )
    ).sum()

    yuzde_85 = (
        (
            rapor["benzerlik_yuzde"] >= 85
        )
        &
        (
            rapor["benzerlik_yuzde"] < 90
        )
    ).sum()

    print(
        f"%100'e yakın: {yuzde_100}"
    )

    print(
        f"%95 - %99.99: {yuzde_95}"
    )

    print(
        f"%90 - %94.99: {yuzde_90}"
    )

    print(
        f"%85 - %89.99: {yuzde_85}"
    )


    ayni_belge = (
        rapor["belge_id_1"]
        ==
        rapor["belge_id_2"]
    ).sum()

    farkli_belge = (
        rapor["belge_id_1"]
        !=
        rapor["belge_id_2"]
    ).sum()

    print("\nBELGE DURUMU")
    print("------------------------------------------")

    print(
        f"Aynı belge içindeki çift: "
        f"{ayni_belge}"
    )

    print(
        f"Farklı belgeler arasındaki çift: "
        f"{farkli_belge}"
    )


    farkli_kategori = (
        rapor["kategori_1"]
        !=
        rapor["kategori_2"]
    ).sum()

    print(
        f"Farklı kategoriler arasındaki çift: "
        f"{farkli_kategori}"
    )


    benzersiz_adaylar = set(
        rapor["aday_id_1"].tolist()
        +
        rapor["aday_id_2"].tolist()
    )

    print(
        f"Benzerlik raporuna giren benzersiz aday: "
        f"{len(benzersiz_adaylar)}"
    )


print("\nRapor:")
print(cikti_yolu)

print()
print(
    "NOT: Bu aşamada hiçbir aday metin silinmedi."
)