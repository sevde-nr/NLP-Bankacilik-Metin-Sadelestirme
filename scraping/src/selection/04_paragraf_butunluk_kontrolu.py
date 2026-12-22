from pathlib import Path
import re
import pandas as pd


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJECT_ROOT / "data" / "candidates"

GIRDI = CANDIDATES_DIR / "etiketleme_final_adaylari_395.csv"
CIKTI = CANDIDATES_DIR / "paragraf_butunluk_kontrolu.csv"


# ============================================================
# 2. VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(f"Girdi bulunamadı:\n{GIRDI}")

df = pd.read_csv(GIRDI)

zorunlu = {
    "final_aday_id",
    "banka",
    "kategori",
    "metin",
}

eksik = zorunlu - set(df.columns)

if eksik:
    raise ValueError(f"Eksik sütunlar: {eksik}")

print("==========================================")
print("PARAGRAF BÜTÜNLÜK KONTROLÜ")
print("==========================================")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 3. METİN NORMALİZASYONU
# ============================================================

def normalize(metin):

    if pd.isna(metin):
        return ""

    metin = str(metin)

    metin = (
        metin
        .replace("\u00ad", "")
        .replace("\u200b", "")
        .replace("\ufeff", "")
        .replace("\xa0", " ")
    )

    return re.sub(r"\s+", " ", metin).strip()


# ============================================================
# 4. BAŞLANGIÇ KONTROLÜ
# ============================================================

def baslangic_kontrol(metin):

    nedenler = []

    if not metin:
        return ["BOŞ METİN"]

    ilk_kelime_eslesme = re.search(
        r"[A-Za-zÇĞİÖŞÜçğıöşü]+",
        metin
    )

    if not ilk_kelime_eslesme:
        return ["BAŞLANGIÇ YAPISI ŞÜPHELİ"]

    ilk_kelime = ilk_kelime_eslesme.group()

    # Küçük harfle başlayan metinler cümle ortasından
    # kopmuş olabilir.
    if ilk_kelime[0].islower():
        nedenler.append(
            "KÜÇÜK HARFLE BAŞLIYOR"
        )

    # Bağlaç / devam ifadesiyle başlayan paragraflar
    # önceki cümlenin devamı olabilir.
    supheli_baslangiclar = [
        "ve ",
        "veya ",
        "ile ",
        "ise ",
        "ancak ",
        "fakat ",
        "çünkü ",
        "dolayısıyla ",
        "bu nedenle ",
        "bununla birlikte ",
        "ayrıca ",
    ]

    lower = metin.casefold()

    if any(
        lower.startswith(ifade)
        for ifade in supheli_baslangiclar
    ):
        nedenler.append(
            "DEVAM İFADESİYLE BAŞLIYOR"
        )

    return nedenler


# ============================================================
# 5. BİTİŞ KONTROLÜ
# ============================================================

def bitis_kontrol(metin):

    nedenler = []

    if not metin:
        return nedenler

    temiz = metin.rstrip()

    # Normal paragraf sonları.
    normal_sonlar = (
        ".",
        "!",
        "?",
        ":",
        ";",
        ")",
        "]",
        '"',
        "”",
    )

    if not temiz.endswith(normal_sonlar):
        nedenler.append(
            "NOKTALAMA OLMADAN BİTİYOR"
        )

    # Son kelime bu yapılardan biriyse cümle kesilmiş olabilir.
    son_kelime_eslesme = re.findall(
        r"[A-Za-zÇĞİÖŞÜçğıöşü]+",
        temiz
    )

    if son_kelime_eslesme:

        son_kelime = son_kelime_eslesme[-1].casefold()

        supheli_son_kelimeler = {
            "ve",
            "veya",
            "ile",
            "ancak",
            "fakat",
            "için",
            "göre",
            "olan",
            "olarak",
            "tarafından",
            "üzerinden",
            "hakkında",
            "kapsamında",
            "nedeniyle",
        }

        if son_kelime in supheli_son_kelimeler:
            nedenler.append(
                "DEVAM ETMESİ BEKLENEN KELİMEYLE BİTİYOR"
            )

    return nedenler


# ============================================================
# 6. PARANTEZ / TIRNAK DENGESİ
# ============================================================

def karakter_dengesi_kontrol(metin):

    nedenler = []

    if metin.count("(") != metin.count(")"):
        nedenler.append(
            "PARANTEZ DENGESİZ"
        )

    if metin.count("[") != metin.count("]"):
        nedenler.append(
            "KÖŞELİ PARANTEZ DENGESİZ"
        )

    return nedenler


# ============================================================
# 7. TÜM METİNLERİ KONTROL ET
# ============================================================

durumlar = []
neden_listesi = []

for metin in df["metin"]:

    metin = normalize(metin)

    nedenler = []

    nedenler.extend(
        baslangic_kontrol(metin)
    )

    nedenler.extend(
        bitis_kontrol(metin)
    )

    nedenler.extend(
        karakter_dengesi_kontrol(metin)
    )

    # Aynı neden iki kez oluşmasın.
    nedenler = list(dict.fromkeys(nedenler))

    if nedenler:
        durumlar.append("KONTROL")
        neden_listesi.append(
            " | ".join(nedenler)
        )
    else:
        durumlar.append("GECER")
        neden_listesi.append("")


df["paragraf_butunluk_durumu"] = durumlar
df["paragraf_butunluk_nedeni"] = neden_listesi


# ============================================================
# 8. KAYDET
# ============================================================

df.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 9. RAPOR
# ============================================================

kontrol = df[
    df["paragraf_butunluk_durumu"] == "KONTROL"
].copy()

gecen = df[
    df["paragraf_butunluk_durumu"] == "GECER"
]

print()
print("==========================================")
print("PARAGRAF BÜTÜNLÜK KONTROLÜ TAMAMLANDI")
print("==========================================")

print(f"Toplam aday: {len(df)}")
print(f"Doğrudan geçen: {len(gecen)}")
print(f"Kontrol gerektiren: {len(kontrol)}")


if not kontrol.empty:

    print("\nKONTROL NEDENLERİ")
    print("------------------------------------------")

    tum_nedenler = []

    for deger in kontrol[
        "paragraf_butunluk_nedeni"
    ].dropna():

        tum_nedenler.extend(
            str(deger).split(" | ")
        )

    print(
        pd.Series(tum_nedenler)
        .value_counts()
        .to_string()
    )

    print("\nKONTROL ADAYLARI - BANKA")
    print("------------------------------------------")

    print(
        kontrol["banka"]
        .value_counts()
        .to_string()
    )

    print("\nKONTROL ADAYLARI - KATEGORİ")
    print("------------------------------------------")

    print(
        kontrol["kategori"]
        .value_counts()
        .to_string()
    )

    print("\nKONTROL EDİLECEK ID'LER")
    print("------------------------------------------")

    print(
        kontrol[
            [
                "final_aday_id",
                "banka",
                "kategori",
                "paragraf_butunluk_nedeni",
            ]
        ].to_string(index=False)
    )


print("\nÇıktı:")
print(CIKTI)

print()
print(
    "NOT: Hiçbir aday otomatik olarak silinmedi."
)