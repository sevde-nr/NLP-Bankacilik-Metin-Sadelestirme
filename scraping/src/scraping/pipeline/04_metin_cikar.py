import argparse
import re
from pathlib import Path

import pymupdf as fitz
import pandas as pd

from config import (
    BANKALAR,
    CANDIDATES_DIR,
    banka_config,
    klasorleri_hazirla,
    MIN_KELIME,
    MAX_KELIME,
)


# ============================================================
# 1. ARGÜMANLAR
# ============================================================

parser = argparse.ArgumentParser(
    description="PDF'lerden paragraf/madde bütünlüğünü koruyarak aday metin çıkarır."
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

raw_klasoru = config["raw_klasoru"]

secili_liste_yolu = (
    CANDIDATES_DIR
    / f"{BANKA_KODU}_secili_pdf_linkleri.csv"
)

cikti_yolu = (
    CANDIDATES_DIR
    / f"{BANKA_KODU}_aday_metinler.csv"
)

rapor_yolu = (
    CANDIDATES_DIR
    / f"{BANKA_KODU}_metin_cikarma_raporu.csv"
)


if not raw_klasoru.exists():
    raise FileNotFoundError(
        f"RAW klasörü bulunamadı:\n{raw_klasoru}"
    )

if not secili_liste_yolu.exists():
    raise FileNotFoundError(
        f"Seçili PDF listesi bulunamadı:\n{secili_liste_yolu}"
    )


# ============================================================
# 3. BELGE BİLGİLERİ
# ============================================================

secili_df = pd.read_csv(secili_liste_yolu)

belge_bilgileri = {}

for sira, (_, satir) in enumerate(
    secili_df.iterrows(),
    start=1
):

    # Bazı banka CSV'lerinde belge_id bulunuyor,
    # Garanti CSV'sinde ise PDF numarası satır sırasına karşılık geliyor.
    if "belge_id" in secili_df.columns:
        belge_id = int(satir["belge_id"])
    else:
        belge_id = sira

    belge_bilgileri[belge_id] = {
        "belge_adi": satir["belge_adi"],
        "kaynak_url": satir["kaynak_url"],
        "kategori": satir["kategori"],

        # Garanti seçili PDF listesinde belge_turu sütunu yok.
        "belge_turu": (
            satir["belge_turu"]
            if "belge_turu" in secili_df.columns
            else ""
        ),
    }


# ============================================================
# 4. TEMEL FONKSİYONLAR
# ============================================================

def metin_temizle(metin):

    if not metin:
        return ""

    metin = str(metin)

    metin = (
        metin
        .replace("\u00ad", "")
        .replace("\u200b", "")
        .replace("\ufeff", "")
        .replace("\xa0", " ")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )

    # Satır sonunda tire ile bölünmüş kelime:
    # sözleş-
    # menin -> sözleşmenin
    metin = re.sub(
        r"(\w)-\s*\n\s*(\w)",
        r"\1\2",
        metin
    )

    metin = re.sub(r"[ \t]+", " ", metin)
    metin = re.sub(r"\n{3,}", "\n\n", metin)

    return metin.strip()


def tek_satir(metin):

    metin = metin_temizle(metin)
    metin = re.sub(r"\s+", " ", metin)

    return metin.strip()


def kelime_sayisi(metin):

    return len(
        re.findall(
            r"\b[\wÇĞİÖŞÜçğıöşü]+\b",
            str(metin),
            flags=re.UNICODE
        )
    )


# ============================================================
# 5. YENİ MADDE / BAŞLIK TESPİTİ
# ============================================================

def yeni_madde_baslangici_mi(metin):

    s = tek_satir(metin)

    if not s:
        return False

    kaliplar = [
        r"^\d+\.\s+",
        r"^\d+\.\d+(?:\.\d+)*\.?\s+",
        r"^\d+\)\s+",
        r"^[a-zçğıöşü]\)\s+",
        r"^\([a-zçğıöşü]\)\s+",
        r"^madde\s+\d+\b",
        r"^\d+\s*[-–]\s+",
        r"^[A-ZÇĞİÖŞÜ]\.\s+",
        r"^[A-ZÇĞİÖŞÜ]\.\d+(?:\.\d+)*\.?\s+",
        r"^[A-ZÇĞİÖŞÜ]\s*[-–]\s+",
    ]

    return any(
        re.match(kalip, s, flags=re.IGNORECASE)
        for kalip in kaliplar
    )


# ============================================================
# 6. TAMAMLANMIŞ CÜMLE KONTROLÜ
# ============================================================

def tamamlanmis_bitis_mi(metin):

    s = tek_satir(metin)

    if not s:
        return False

    # Kapanış tırnak/parantezlerini yok say.
    s = s.rstrip(' "\'”’)]}')

    if not s:
        return False

    return s[-1] in ".!?"


# ============================================================
# 7. AÇIK DEVAM SİNYALİ
# ============================================================

def devam_ediyor_mu(metin):
    """
    Bir parçanın gerçekten sonraki blokta devam ettiğine dair
    güçlü dilsel sinyal olup olmadığını kontrol eder.

    Sadece nokta olmaması artık yeterli değildir.
    """

    s = tek_satir(metin)

    if not s:
        return False

    if tamamlanmis_bitis_mi(s):
        return False

    temiz = s.rstrip(' "\'”’)]}').casefold()

    # Güçlü noktalama devam sinyalleri.
    # ':' özellikle liste/başlık başlangıcı olabileceği için
    # burada otomatik devam kabul edilmiyor.
    if temiz.endswith((",", ";")):
        return True

    # Cümlenin açıkça devam ettiğini gösteren kelimeler.
    devam_kelimeleri = [
        "ve",
        "veya",
        "ile",
        "ancak",
        "için",
        "göre",
        "olarak",
        "üzere",
        "tarafından",
        "nedeniyle",
        "sebebiyle",
        "halinde",
        "durumunda",
        "kapsamında",
        "ilişkin",
        "suretiyle",
        "itibarıyla",
        "karşılığında",
        "oranında",
        "dahil",
        "hariç",
    ]

    for kelime in devam_kelimeleri:
        if re.search(
            rf"\b{re.escape(kelime)}$",
            temiz
        ):
            return True

    # Açık parantez kapanmamışsa devam etmesi muhtemel.
    if temiz.count("(") > temiz.count(")"):
        return True

    # Artık:
    # "nokta yok = devam ediyor"
    # şeklinde agresif bir varsayım YAPMIYORUZ.
    return False


# ============================================================
# 8. GEREKSİZ / FORM / FOOTER PARÇALARI
# ============================================================

def gereksiz_parca_mi(metin):

    m = tek_satir(metin)

    if not m:
        return True

    lower = m.casefold()
    ks = kelime_sayisi(m)

    if ks < 3:
        return True

    # Sayfa numarası
    if re.fullmatch(
        r"(sayfa\s*)?\d+(\s*/\s*\d+)?",
        lower
    ):
        return True

    # Açık PDF bozulması
    if re.search(
        r"\bjcb[a-zA-Z0-9+/=]{8,}",
        m
    ):
        return True

    # Örnek / şablon damgası
    if (
        "örnektir" in lower
        and ks < 25
    ):
        return True

    form_ifadeleri = [
        "müşterinin adı soyadı",
        "müşteri adı soyadı",
        "müşteri imzası",
        "müşterinin imzası",
        "ad soyad imza",
        "adı soyadı imza",
        "tarih imza",
        "kaşe imza",
        "şube kaşesi",
        "banka yetkilisi",
        "t.c. kimlik no",
        "tc kimlik no",
        "müşteri no",
        "cep telefonu",
    ]

    form_sayisi = sum(
        x in lower
        for x in form_ifadeleri
    )

    # Birden fazla form alanı + kısa metin
    if form_sayisi >= 2 and ks < 80:
        return True

    footer_ifadeleri = [
        "www.isbank.com.tr",
        "www.akbank.com",
        "www.garantibbva.com.tr",
        "mersis no",
        "ticaret sicil",
        "genel müdürlük",
        "çağrı merkezi",
    ]

    footer_sayisi = sum(
        x in lower
        for x in footer_ifadeleri
    )

    if footer_sayisi >= 2 and ks < 80:
        return True

    return False


# ============================================================
# 9. SAYFADAN METİN BLOKLARINI AL
# ============================================================

def sayfa_bloklarini_al(sayfa, sayfa_no):

    ham_bloklar = sayfa.get_text(
        "blocks",
        sort=False
    )

    sayfa_genisligi = float(sayfa.rect.width)

    bloklar = []

    for blok in ham_bloklar:

        if len(blok) < 7:
            continue

        x0, y0, x1, y1, metin, _, block_type = blok[:7]

        if block_type != 0:
            continue

        metin = metin_temizle(metin)

        if not metin:
            continue

        bloklar.append(
            {
                "x0": float(x0),
                "y0": float(y0),
                "x1": float(x1),
                "y1": float(y1),
                "sayfa_no": sayfa_no,
                "metin": metin,
            }
        )

    return bloklar, sayfa_genisligi


# ============================================================
# 10. SAYFA DÜZENİ
# ============================================================

def sayfa_duzeni_belirle(bloklar, sayfa_genisligi):

    if len(bloklar) < 4:
        return "TEK_SUTUN"

    orta = sayfa_genisligi / 2

    sol = []
    sag = []

    for b in bloklar:

        blok_genisligi = b["x1"] - b["x0"]

        if blok_genisligi >= sayfa_genisligi * 0.62:
            continue

        merkez = (b["x0"] + b["x1"]) / 2

        if merkez < orta:
            sol.append(b)
        else:
            sag.append(b)

    if len(sol) >= 2 and len(sag) >= 2:

        sol_kelime = sum(
            kelime_sayisi(b["metin"])
            for b in sol
        )

        sag_kelime = sum(
            kelime_sayisi(b["metin"])
            for b in sag
        )

        if sol_kelime >= 20 and sag_kelime >= 20:
            return "IKI_SUTUN"

    return "TEK_SUTUN"


# ============================================================
# 11. BLOKLARI OKUMA SIRASINA KOY
# ============================================================

def bloklari_sirala(bloklar, sayfa_genisligi):

    duzen = sayfa_duzeni_belirle(
        bloklar,
        sayfa_genisligi
    )

    if duzen == "TEK_SUTUN":

        return (
            sorted(
                bloklar,
                key=lambda b: (
                    round(b["y0"], 1),
                    round(b["x0"], 1)
                )
            ),
            duzen
        )

    orta = sayfa_genisligi / 2

    tam_genislik = []
    sol = []
    sag = []

    for b in bloklar:

        blok_genisligi = b["x1"] - b["x0"]

        if blok_genisligi >= sayfa_genisligi * 0.62:
            tam_genislik.append(b)
            continue

        merkez = (b["x0"] + b["x1"]) / 2

        if merkez < orta:
            sol.append(b)
        else:
            sag.append(b)

    max_y = max(
        b["y1"]
        for b in bloklar
    )

    ust = []
    alt = []

    for b in tam_genislik:
        if b["y0"] < 0.35 * max_y:
            ust.append(b)
        else:
            alt.append(b)

    anahtar = lambda b: (b["y0"], b["x0"])

    ust.sort(key=anahtar)
    sol.sort(key=anahtar)
    sag.sort(key=anahtar)
    alt.sort(key=anahtar)

    return ust + sol + sag + alt, duzen


# ============================================================
# 12. BLOK İÇİNDE MADDELERİ AYIR
# ============================================================

def blok_icini_ayir(metin):

    metin = metin_temizle(metin)

    satirlar = [
        s.strip()
        for s in metin.split("\n")
        if s.strip()
    ]

    if not satirlar:
        return []

    parcalar = []
    mevcut = []

    for satir in satirlar:

        if (
            yeni_madde_baslangici_mi(satir)
            and mevcut
        ):
            parcalar.append(
                tek_satir(" ".join(mevcut))
            )

            mevcut = [satir]

        else:
            mevcut.append(satir)

    if mevcut:
        parcalar.append(
            tek_satir(" ".join(mevcut))
        )

    return [
        p for p in parcalar
        if p
    ]


# ============================================================
# 13. EN ÖNEMLİ YENİ KISIM:
# BLOKLAR ARASINDA PARAGRAF BÜTÜNLÜĞÜ
# ============================================================

def gercek_paragraflari_olustur(sirali_bloklar):
    """
    PyMuPDF bloklarından kontrollü paragraf/madde oluşturur.

    Temel kurallar:
    - Yeni madde başlangıcı mümkün olduğunca korunur.
    - Farklı maddeler otomatik olarak birbirine yapıştırılmaz.
    - Bloklar yalnızca güçlü devam sinyali varsa birleştirilir.
    - Sadece nokta eksikliği birleştirme nedeni değildir.
    """

    ham_parcalar = []

    for blok in sirali_bloklar:

        parcalar = blok_icini_ayir(
            blok["metin"]
        )

        for parca in parcalar:

            parca = tek_satir(parca)

            if not parca:
                continue

            if gereksiz_parca_mi(parca):
                continue

            ham_parcalar.append(
                {
                    "metin": parca,
                    "sayfa_no": blok["sayfa_no"],
                    "x0": blok["x0"],
                    "y0": blok["y0"],
                    "x1": blok["x1"],
                    "y1": blok["y1"],
                }
            )

    if not ham_parcalar:
        return []

    sonuc = []

    mevcut = ham_parcalar[0]["metin"]
    mevcut_kayit = ham_parcalar[0]

    for kayit in ham_parcalar[1:]:

        parca = kayit["metin"]

        # --------------------------------------------------
        # 1. Yeni açık madde başladıysa öncekiyle birleştirme.
        # --------------------------------------------------

        if yeni_madde_baslangici_mi(parca):

            if mevcut:
                sonuc.append(
                    tek_satir(mevcut)
                )

            mevcut = parca
            mevcut_kayit = kayit
            continue

        # --------------------------------------------------
        # 2. Sayfa kontrolü
        # --------------------------------------------------

        ayni_sayfa = (
            kayit["sayfa_no"]
            == mevcut_kayit["sayfa_no"]
        )

        sonraki_sayfa = (
            kayit["sayfa_no"]
            == mevcut_kayit["sayfa_no"] + 1
        )

        # --------------------------------------------------
        # 3. Önceki parça zaten tam cümleyse ayır.
        # --------------------------------------------------

        if tamamlanmis_bitis_mi(mevcut):

            sonuc.append(
                tek_satir(mevcut)
            )

            mevcut = parca
            mevcut_kayit = kayit
            continue

        # --------------------------------------------------
        # 4. Güçlü devam sinyali var mı?
        # --------------------------------------------------

        guclu_devam = devam_ediyor_mu(
            mevcut
        )

        # --------------------------------------------------
        # 5. Aynı sayfadaki fiziksel yakınlık
        # --------------------------------------------------

        yakin = False

        if ayni_sayfa:

            dikey_bosluk = (
                kayit["y0"]
                - mevcut_kayit["y1"]
            )

            # Aynı sütunda / yakın x konumunda mı?
            x_farki = abs(
                kayit["x0"]
                - mevcut_kayit["x0"]
            )

            yakin = (
                -5 <= dikey_bosluk <= 35
                and x_farki <= 40
            )

        # --------------------------------------------------
        # 6. Birleştirme kararı
        # --------------------------------------------------

        birlestir = False

        # Aynı sayfada hem dilsel devam hem fiziksel yakınlık
        # varsa güvenli şekilde birleştir.
        if ayni_sayfa and guclu_devam and yakin:
            birlestir = True

        # Sayfa değişiminde çok daha temkinliyiz.
        # Yalnızca güçlü devam sinyali varsa birleştir.
        elif sonraki_sayfa and guclu_devam:
            birlestir = True

        if birlestir:

            mevcut = tek_satir(
                mevcut + " " + parca
            )

            # Son fiziksel parçayı takip et.
            mevcut_kayit = kayit

        else:

            sonuc.append(
                tek_satir(mevcut)
            )

            mevcut = parca
            mevcut_kayit = kayit

    if mevcut:
        sonuc.append(
            tek_satir(mevcut)
        )

    return [
        p
        for p in sonuc
        if p
    ]

# ============================================================
# 14. CÜMLELERE AYIR
# ============================================================

def cumlelere_ayir(metin):

    metin = tek_satir(metin)

    if not metin:
        return []

    cumleler = re.split(
        r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9(])",
        metin
    )

    return [
        c.strip()
        for c in cumleler
        if c.strip()
    ]


# ============================================================
# 15. UZUN PARAGRAFI SADECE TAM CÜMLELERDEN BÖL
# ============================================================

def uzun_parcayi_bol(parca):

    parca = tek_satir(parca)

    if not parca:
        return []

    if kelime_sayisi(parca) <= MAX_KELIME:
        return [parca]

    cumleler = cumlelere_ayir(parca)

    # Tek bir aşırı uzun cümleyi ortasından kesmiyoruz.
    if len(cumleler) <= 1:
        return []

    sonuc = []
    mevcut = []

    for cumle in cumleler:

        aday = tek_satir(
            " ".join(mevcut + [cumle])
        )

        if kelime_sayisi(aday) <= MAX_KELIME:
            mevcut.append(cumle)
            continue

        if mevcut:

            onceki = tek_satir(
                " ".join(mevcut)
            )

            if (
                kelime_sayisi(onceki) >= MIN_KELIME
                and tamamlanmis_bitis_mi(onceki)
            ):
                sonuc.append(onceki)

        mevcut = [cumle]

    if mevcut:

        son = tek_satir(
            " ".join(mevcut)
        )

        if (
            kelime_sayisi(son) >= MIN_KELIME
            and kelime_sayisi(son) <= MAX_KELIME
            and tamamlanmis_bitis_mi(son)
        ):
            sonuc.append(son)

    return sonuc


# ============================================================
# 16. FINAL ADAY UYGUNLUĞU
# ============================================================

def final_aday_uygun_mu(metin):

    metin = tek_satir(metin)

    if not metin:
        return False

    ks = kelime_sayisi(metin)

    if not (
        MIN_KELIME
        <= ks
        <= MAX_KELIME
    ):
        return False

    if gereksiz_parca_mi(metin):
        return False

    # Final havuza yarım cümle sokmuyoruz.
    if not tamamlanmis_bitis_mi(metin):
        return False

    # Dengesiz parantez açık extraction problemi olabilir.
    if metin.count("(") != metin.count(")"):
        return False

    return True


# ============================================================
# 17. PDF'LER
# ============================================================

pdfler = sorted(
    raw_klasoru.glob("*.pdf")
)

if not pdfler:
    raise FileNotFoundError(
        f"PDF bulunamadı:\n{raw_klasoru}"
    )


print("=" * 70)
print("PDF METİN ÇIKARMA V3 - PARAGRAF BÜTÜNLÜĞÜ")
print("=" * 70)
print(f"Banka        : {config['banka_adi']}")
print(f"PDF sayısı   : {len(pdfler)}")
print(f"Kelime aralığı: {MIN_KELIME}-{MAX_KELIME}")
print()


# ============================================================
# 18. PDF'LERİ İŞLE
# ============================================================

tum_adaylar = []
rapor = []

global_aday_id = 1


for sira, pdf_yolu in enumerate(
    pdfler,
    start=1
):

    eslesme = re.match(
        r"^(\d+)_",
        pdf_yolu.name
    )

    if not eslesme:
        print(
            f"[{sira}/{len(pdfler)}] "
            f"Belge ID okunamadı: {pdf_yolu.name}"
        )
        continue

    belge_id = int(
        eslesme.group(1)
    )

    bilgi = belge_bilgileri.get(
        belge_id
    )

    if bilgi is None:
        print(
            f"[{sira}/{len(pdfler)}] "
            f"CSV eşleşmesi yok: {pdf_yolu.name}"
        )
        continue

    print(
        f"[{sira}/{len(pdfler)}] "
        f"{bilgi['belge_adi']}"
    )

    sayfa_sayisi = 0
    tek_sutun_sayfa = 0
    iki_sutun_sayfa = 0
    ham_karakter = 0
    pdf_aday_sayisi = 0
    elenen_yarim = 0

    doc = None

    try:

        doc = fitz.open(
            pdf_yolu
        )

        sayfa_sayisi = len(doc)

        # ----------------------------------------------------
        # TÜM BELGENİN BLOKLARINI OKUMA SIRASIYLA TOPLA
        # ----------------------------------------------------

        belge_bloklari = []

        for sayfa_no, sayfa in enumerate(
            doc,
            start=1
        ):

            bloklar, genislik = (
                sayfa_bloklarini_al(
                    sayfa,
                    sayfa_no
                )
            )

            if not bloklar:
                continue

            sirali_bloklar, duzen = (
                bloklari_sirala(
                    bloklar,
                    genislik
                )
            )

            if duzen == "IKI_SUTUN":
                iki_sutun_sayfa += 1
            else:
                tek_sutun_sayfa += 1

            for blok in sirali_bloklar:

                ham_karakter += len(
                    blok["metin"]
                )

                belge_bloklari.append(
                    blok
                )

        doc.close()
        doc = None

        # ----------------------------------------------------
        # BLOKLARDAN GERÇEK PARAGRAFLARI OLUŞTUR
        # ----------------------------------------------------

        paragraflar = (
            gercek_paragraflari_olustur(
                belge_bloklari
            )
        )

        # ----------------------------------------------------
        # UZUN PARAGRAFLARI TAM CÜMLE SINIRLARINDAN BÖL
        # ----------------------------------------------------

        final_parcalar = []

        for paragraf in paragraflar:

            if gereksiz_parca_mi(paragraf):
                continue

            bolunmus = uzun_parcayi_bol(
                paragraf
            )

            for parca in bolunmus:

                if final_aday_uygun_mu(parca):
                    final_parcalar.append(parca)
                else:
                    elenen_yarim += 1

        # ----------------------------------------------------
        # ADAYLARI KAYDET
        # ----------------------------------------------------

        belge_aday_no = 1

        for parca in final_parcalar:

            ks = kelime_sayisi(
                parca
            )

            tum_adaylar.append(
                {
                    "aday_id": global_aday_id,
                    "belge_id": belge_id,
                    "belge_aday_no": belge_aday_no,
                    "banka": config["banka_adi"],
                    "kategori": bilgi["kategori"],
                    "belge_turu": bilgi["belge_turu"],
                    "belge_adi": bilgi["belge_adi"],
                    "kaynak_url": bilgi["kaynak_url"],
                    "dosya_adi": pdf_yolu.name,
                    "kelime_sayisi": ks,
                    "metin": parca,
                }
            )

            global_aday_id += 1
            belge_aday_no += 1
            pdf_aday_sayisi += 1

        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": bilgi["belge_adi"],
                "dosya_adi": pdf_yolu.name,
                "sayfa_sayisi": sayfa_sayisi,
                "tek_sutun_sayfa": tek_sutun_sayfa,
                "iki_sutun_sayfa": iki_sutun_sayfa,
                "ham_karakter_sayisi": ham_karakter,
                "aday_sayisi": pdf_aday_sayisi,
                "elenen_final_parca": elenen_yarim,
                "durum": "BASARILI",
                "hata": "",
            }
        )

        print(
            f"   -> {sayfa_sayisi} sayfa | "
            f"{pdf_aday_sayisi} aday | "
            f"finalde elenen: {elenen_yarim}"
        )

    except Exception as e:

        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass

        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": bilgi["belge_adi"],
                "dosya_adi": pdf_yolu.name,
                "sayfa_sayisi": sayfa_sayisi,
                "tek_sutun_sayfa": tek_sutun_sayfa,
                "iki_sutun_sayfa": iki_sutun_sayfa,
                "ham_karakter_sayisi": ham_karakter,
                "aday_sayisi": 0,
                "elenen_final_parca": 0,
                "durum": "HATA",
                "hata": str(e),
            }
        )

        print(
            f"   -> HATA: {e}"
        )


# ============================================================
# 19. DATAFRAME
# ============================================================

aday_df = pd.DataFrame(
    tum_adaylar
)

rapor_df = pd.DataFrame(
    rapor
)


# ============================================================
# 20. KAYDET
# ============================================================

aday_df.to_csv(
    cikti_yolu,
    index=False,
    encoding="utf-8-sig"
)

rapor_df.to_csv(
    rapor_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 21. RAPOR
# ============================================================

print()
print("=" * 70)
print("METİN ÇIKARMA V3 TAMAMLANDI")
print("=" * 70)

print(
    f"İşlenen PDF       : {len(rapor_df)}"
)

print(
    f"Toplam aday metin : {len(aday_df)}"
)

if not rapor_df.empty:

    print(
        f"Finalde elenen    : "
        f"{rapor_df['elenen_final_parca'].sum()}"
    )

    print("\nPDF DURUMU")
    print("-" * 70)

    print(
        rapor_df["durum"]
        .value_counts()
        .to_string()
    )


if not aday_df.empty:

    print("\nKATEGORİ DAĞILIMI")
    print("-" * 70)

    print(
        aday_df["kategori"]
        .value_counts()
        .to_string()
    )

    print("\nKELİME İSTATİSTİĞİ")
    print("-" * 70)

    print(
        f"Ortalama : "
        f"{aday_df['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Minimum  : "
        f"{aday_df['kelime_sayisi'].min()}"
    )

    print(
        f"Maksimum : "
        f"{aday_df['kelime_sayisi'].max()}"
    )


print("\nAday metinler:")
print(cikti_yolu)

print("\nİşleme raporu:")
print(rapor_yolu)