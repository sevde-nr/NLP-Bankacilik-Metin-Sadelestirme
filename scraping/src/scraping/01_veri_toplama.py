import pandas as pd
import re
from pathlib import Path

# --------------------------------------------------
# 1. DOSYALAR
# --------------------------------------------------

proje = Path(__file__).resolve().parents[2]
candidates = proje / "data" / "candidates"

girdi = candidates / "garanti_filtrelenmis_pdf_linkleri.csv"
cikti = candidates / "garanti_secili_pdf_linkleri.csv"

df = pd.read_csv(girdi)

print(f"Başlangıçtaki aday belge: {len(df)}")


# --------------------------------------------------
# 2. KATEGORİ BELİRLE
# --------------------------------------------------
# Daha özel kategoriler önce kontrol ediliyor.
# Örn. "Tüketici Kredisi - Taşıt Kredisi" doğrudan
# Taşıt Kredisi kategorisine girecek.

def kategori_bul(baslik):

    metin = str(baslik).casefold()

    # PARA TRANSFERLERİ
    if any(x in metin for x in [
        "havale",
        "swift",
        "para transfer",
        "fon transfer",
        "eft"
    ]):
        return "Para Transferleri"

    # ÖDEME / FATURA
    if any(x in metin for x in [
        "fatura",
        "otomatik ödeme",
        "otomatik odeme",
        "ödeme hizmet",
        "odeme hizmet",
        "ödeme emri",
        "odeme emri"
    ]):
        return "Ödeme ve Fatura"

    # KREDİ KARTI
    if any(x in metin for x in [
        "kredi kart",
        "kart üyelik",
        "kart uyelik"
    ]):
        return "Kredi Kartı"

    # TAŞIT
    if any(x in metin for x in [
        "taşıt kredi",
        "tasit kredi"
    ]):
        return "Taşıt Kredisi"

    # KONUT
    if any(x in metin for x in [
        "konut finans",
        "konut kredi"
    ]):
        return "Konut Finansmanı"

    # KREDİLİ MEVDUAT
    if "kredili mevduat" in metin:
        return "Kredili Mevduat"

    # TÜKETİCİ / İHTİYAÇ / ALIŞVERİŞ KREDİLERİ
    if any(x in metin for x in [
        "tüketici kredi",
        "tuketici kredi",
        "ihtiyaç kredi",
        "ihtiyac kredi",
        "alışveriş kredi",
        "alisveris kredi"
    ]):
        return "Tüketici Kredisi"

    # BANKACILIK HİZMETLERİ
    if any(x in metin for x in [
        "bankacılık hizmet",
        "bankacilik hizmet"
    ]):
        return "Bankacılık Hizmetleri"

    # HESAP / MEVDUAT
    if any(x in metin for x in [
        "mevduat",
        "vadeli",
        "vadesiz",
        "müşterek hesap",
        "musterek hesap",
        "hesap açılış",
        "hesap acilis"
    ]):
        return "Hesap ve Mevduat"

    return None


df["kategori"] = df["belge_adi"].apply(kategori_bul)

df = df[df["kategori"].notna()].copy()

print(f"Kategorilere ayrılan belge: {len(df)}")


# --------------------------------------------------
# 3. BAŞLIKLARI NORMALLEŞTİR
# --------------------------------------------------

def normalize_baslik(baslik):

    metin = str(baslik).casefold()

    # Aynı belgenin farklı dağıtım / başvuru kanalları
    kanal_ifadeleri = [
        "bayide anında kredi",
        "mağazada anında kredi",
        "magazada aninda kredi",
        "dijital kanallar",
        "internet şubesi",
        "internet subesi",
        "mobil",
        "şube",
        "sube",
        "online"
    ]

    for ifade in kanal_ifadeleri:
        metin = metin.replace(ifade, " ")

    # Yılları temizle
    metin = re.sub(r"\b20\d{2}\b", " ", metin)

    # Parantez içindeki Ek-1, Ek-2 vb.
    metin = re.sub(
        r"\(\s*ek\s*[-–]?\s*\d+\s*\)",
        " ",
        metin
    )

    # Noktalama
    metin = re.sub(
        r"[^\wçğıöşü]+",
        " ",
        metin
    )

    metin = re.sub(r"\s+", " ", metin).strip()

    return metin


df["normalize_baslik"] = df["belge_adi"].apply(normalize_baslik)


# --------------------------------------------------
# 4. TAM AYNI / NORMALLEŞTİRİLMİŞ TEKRARLARI SİL
# --------------------------------------------------

once = len(df)

df = df.drop_duplicates(
    subset=["kategori", "normalize_baslik"],
    keep="first"
).copy()

print(f"Tekilleştirme öncesi: {once}")
print(f"Tekilleştirme sonrası: {len(df)}")


# --------------------------------------------------
# 5. KIYMETLİ MADEN BELGELERİNİ SINIRLA
# --------------------------------------------------
# Altın, gümüş, platin, paladyum belgelerinin tamamını
# almak yerine en fazla 2 tane bırakıyoruz.

maden_mask = (
    (df["kategori"] == "Hesap ve Mevduat")
    &
    df["belge_adi"].str.contains(
        "Altın|Gümüş|Platin|Paladyum|Kıymetli Maden",
        case=False,
        na=False
    )
)

madenler = df[maden_mask].head(2)
digerleri = df[~maden_mask]

df = pd.concat(
    [digerleri, madenler],
    ignore_index=True
)


# --------------------------------------------------
# 6. KATEGORİ BAŞINA ÜST SINIR
# --------------------------------------------------
# Bu sadece belge çeşitliliğini kontrol ediyor.
# Nihai dataset örnek sayısı değildir.

limitler = {
    "Tüketici Kredisi": 10,
    "Taşıt Kredisi": 6,
    "Konut Finansmanı": 7,
    "Kredi Kartı": 8,
    "Kredili Mevduat": 5,
    "Hesap ve Mevduat": 8,
    "Para Transferleri": 8,
    "Ödeme ve Fatura": 8,
    "Bankacılık Hizmetleri": 6
}

secili_parcalar = []

for kategori, limit in limitler.items():

    alt = df[df["kategori"] == kategori]

    secili_parcalar.append(
        alt.head(limit)
    )


secili = pd.concat(
    secili_parcalar,
    ignore_index=True
)


# --------------------------------------------------
# 7. SONUCU KAYDET
# --------------------------------------------------

secili = secili[
    [
        "kategori",
        "belge_adi",
        "kaynak_url"
    ]
]

secili.to_csv(
    cikti,
    index=False,
    encoding="utf-8-sig"
)


# --------------------------------------------------
# 8. RAPOR
# --------------------------------------------------

print("\n======================================")
print("YENİ BELGE SEÇİMİ TAMAMLANDI")
print("======================================")

print(f"\nToplam seçilen belge: {len(secili)}")

print("\nKategori dağılımı:")

for kategori in limitler:

    adet = len(
        secili[secili["kategori"] == kategori]
    )

    print(f"{kategori}: {adet}")


print("\n======================================")
print("SEÇİLEN BELGELER")
print("======================================")

for kategori in limitler:

    alt = secili[
        secili["kategori"] == kategori
    ]

    if len(alt) == 0:
        continue

    print(f"\n### {kategori}")

    for _, satir in alt.iterrows():
        print(f"- {satir['belge_adi']}")


print("\n--------------------------------------")
print("Hiçbir PDF indirilmedi.")
print("--------------------------------------")

print(f"\nListe kaydedildi:\n{cikti}")