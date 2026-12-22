"""V2 surumlerini ayni train/val ornekleriyle olcen betik.

Gecis oranlari kural tabanli kontrollerin davranisini gosterir;
model dogrulugu DEGILDIR. test.jsonl bu betikte acilamaz.

Kullanim (V2 klasorunden):
  python olcum_karsilastirma.py uret
  python olcum_karsilastirma.py olc --surum V2.3 --moduller KLASOR --cikti DOSYA
  python olcum_karsilastirma.py uret-tarih
  (--kume DOSYA ile baska bir yapay kume secilir)
  python olcum_karsilastirma.py karsilastir ESKI YENI --cikti DOSYA
  python olcum_karsilastirma.py dogrula SONUC --moduller KLASOR
"""

import argparse
import difflib
import hashlib
import json
import os
import random
import re
import sys

from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True

V2 = Path(__file__).resolve().parent
KOK = V2.parent.parent
VERI = KOK / "01_Orijinal_Proje" / "nlp_proje_v2" / "nlp_proje"
OLCUM = V2 / "olcum_v24"
HATA_DOSYASI = OLCUM / "hata_eklenmis_ornekler.json"
TARIH_DOSYASI = OLCUM / "hata_eklenmis_ornekler_tarih.json"
BOLMELER = ("train", "val")
MODULLER = ("sayi_normalizasyonu", "taraf_eylem_kontrolu",
            "mantiksal_baglac_kontrolu", "hukuki_kontrol",
            "kategori_kontrolu")
SEED = 42


def _test_kumesi_engeli(olay, args):
    """Bu surecte test.jsonl dosyasinin acilmasini engeller."""
    if olay == "open" and args and isinstance(
        args[0], (str, bytes, os.PathLike)
    ):
        if os.path.basename(
            os.fsdecode(args[0])
        ).lower() == "test.jsonl":
            raise PermissionError("Test kumesi gelistirmede kullanilamaz.")


sys.addaudithook(_test_kumesi_engeli)


def sha256(yol):
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def veri_oku(bolme):
    if bolme not in BOLMELER:
        raise PermissionError(f"Izin verilmeyen veri bolmesi: {bolme}")
    with open(VERI / f"{bolme}.jsonl", encoding="utf-8-sig") as f:
        return [json.loads(s) for s in f if s.strip()]


def json_yaz(yol, veri):
    yol = Path(yol)
    if yol.exists():
        raise FileExistsError(f"Mevcut rapor korunuyor: {yol}")
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(
        json.dumps(veri, ensure_ascii=False, indent=1, default=str),
        encoding="utf-8"
    )
    print("Yazildi:", yol)


# ---------------------------------------------------------------
# Hata eklenmis ve esdeger ornekler.
# Sayi islemleri olculen modulden bagimsiz yazilmistir.
# ---------------------------------------------------------------

_BIR = ["", "bir", "iki", "üç", "dört", "beş",
        "altı", "yedi", "sekiz", "dokuz"]
_ON = ["", "on", "yirmi", "otuz", "kırk", "elli",
       "altmış", "yetmiş", "seksen", "doksan"]


def sayi_yaz(n):
    if not 0 < n < 1000000:
        raise ValueError(n)
    if n >= 1000:
        bas = "" if n // 1000 == 1 else sayi_yaz(n // 1000) + " "
        son = sayi_yaz(n % 1000) if n % 1000 else ""
        return (bas + "bin " + son).strip()
    yuz, kalan = divmod(n, 100)
    p = []
    if yuz:
        p.append((_BIR[yuz] + " " if yuz > 1 else "") + "yüz")
    p += [_ON[kalan // 10], _BIR[kalan % 10]]
    return " ".join(x for x in p if x)


def bicimle(n, noktali):
    return f"{n:,}".replace(",", ".") if noktali else str(n)


_N = r"(?<![\d.,/])(?P<n>\d{1,3}(?:\.\d{3})+|\d+)"
_PAR = r"(?P<par>\s*\((?P<yazi>[^\W\d]+(?:\s+[^\W\d]+)*)\))?"
_BUYUK = "A-ZÇĞİÖŞÜ"
SURE = re.compile(
    _N + _PAR + r"(?P<ara>\s*)(?P<birim>iş\s?günü|takvim günü|"
    r"günlük|günden|günü|gün|haftalık|hafta|aylık|aydan|ayı|ay|"
    r"yıllık|yıldan|yıldır|yıl)\b", re.I)
ORAN = re.compile(r"(?P<isaret>%\s*)(?P<n>\d+)(?P<kesir>[.,]\d+)?" + _PAR)
TUTAR = re.compile(
    _N + r"(?P<kesir>,\d+)?(?P<ara>\s*)(?P<birim>TL|USD|EUR)\b")
TARIH = re.compile(r"(?<!\d)(\d{1,2})([./])(\d{1,2})\2(\d{4})(?!\d)")
AY_ADI = re.compile(r"(\d{1,2}\s+)(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|"
                    r"Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)(\s+\d{4})")
KANUN = re.compile(_N + r"(?P<son>\s+[Ss]ayılı\b)")
MADDE_ATIF = re.compile(_N + r"(?P<son>\.\s*madde\w*)")
BASLIK = re.compile(
    rf"^(?P<on>\s*(?:Madde\s+)?)(?P<no>\d{{1,2}}(?:\.\d{{1,2}})*)"
    rf"(?P<son>\s*[.\-]\s*)(?=[{_BUYUK}])(?!Madde)")

BIRIM_ESLEME = {
    "gün": "ay", "günü": "ayı", "günlük": "aylık", "günden": "aydan",
    "ay": "yıl", "ayı": "yılı", "aylık": "yıllık", "aydan": "yıldan",
    "yıl": "ay", "yıllık": "aylık", "yıldan": "aydan", "yıldır": "aydır",
    "hafta": "ay"
}


def sonuc(metin, bas, son, yeni):
    return metin[:bas] + yeni + metin[son:], metin[bas:son], yeni


def adaylar(desen, metin):
    basl = BASLIK.match(metin)
    bas = basl.end() if basl else 0
    return [m for m in desen.finditer(metin) if m.start() >= bas]


def sec(rng, liste):
    return rng.choice(liste) if liste else None


def par_yaz(m, n, on=""):
    if not m.group("par"):
        return ""
    return m.group("par").replace(m.group("yazi"), on + sayi_yaz(n))


def parantezsiz_tutarlar(t):
    return [m for m in adaylar(TUTAR, t)
            if not re.match(r"(?:['’]\w+)?\s*\(", t[m.end():])]


def h_sure_degeri(t, rng):
    m = sec(rng, adaylar(SURE, t))
    if not m:
        return None
    n = int(m["n"].replace(".", "")) + rng.choice([1, 5, 10])
    return sonuc(t, m.start(), m.end(),
                 f"{n}{par_yaz(m, n)}{m['ara']}{m['birim']}")


def h_sure_birimi(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t)
                  if m["birim"].lower() in BIRIM_ESLEME])
    if not m:
        return None
    return sonuc(t, m.start("birim"), m.end("birim"),
                 BIRIM_ESLEME[m["birim"].lower()])


def h_is_gunu_gun(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t) if m["birim"].lower()
                  in ("gün", "günlük", "iş günü", "işgünü")])
    if not m:
        return None
    b = m["birim"].lower()
    yeni = {"gün": "iş günü", "günlük": "iş günlük"}.get(b, "takvim günü")
    return sonuc(t, m.start("birim"), m.end("birim"), yeni)


def h_oran_degeri(t, rng):
    m = sec(rng, adaylar(ORAN, t))
    if not m:
        return None
    n = int(m["n"]) + rng.choice([1, 2, 5])
    return sonuc(t, m.start(), m.end(), m["isaret"] + str(n)
                 + (m["kesir"] or "") + par_yaz(m, n, "yüzde "))


def h_tutar_degeri(t, rng):
    m = sec(rng, adaylar(TUTAR, t))
    if not m:
        return None
    n = int(m["n"].replace(".", ""))
    yeni = n * 10 if n else 5
    return sonuc(t, m.start("n"), m.end("n"),
                 bicimle(yeni, "." in m["n"]))


def h_para_birimi(t, rng):
    m = sec(rng, adaylar(TUTAR, t))
    if not m:
        return None
    return sonuc(t, m.start("birim"), m.end("birim"),
                 "USD" if m["birim"] == "TL" else "TL")


def h_tarih(t, rng):
    m = sec(rng, adaylar(TARIH, t) or list(TARIH.finditer(t)))
    if not m:
        return None
    g, a, s, y = m.groups()[0], m[2], m[3], int(m[4])
    return sonuc(t, m.start(), m.end(), f"{g}{a}{s}{a}{y + 1}")


def h_tarih_ay_adi(t, rng):
    m = sec(rng, adaylar(AY_ADI, t))
    if not m:
        return None
    return sonuc(t, m.start(2), m.end(2),
                 "Ocak" if m[2] != "Ocak" else "Mart")


def h_atif_degistirme(t, rng):
    m = sec(rng, adaylar(KANUN, t) + adaylar(MADDE_ATIF, t))
    if not m:
        return None
    return sonuc(t, m.start("n"), m.end("n"), str(int(m["n"]) + 1))


def h_atif_silme(t, rng):
    m = sec(rng, adaylar(KANUN, t))
    if m:
        return sonuc(t, m.start(), m.end(), "ilgili")
    m = sec(rng, adaylar(MADDE_ATIF, t))
    if not m:
        return None
    return sonuc(t, m.start("n"), m.start("son") + 1, "ilgili")


def h_sure_silme(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t)
                  if m["birim"].lower() in ("gün", "ay", "yıl", "iş günü")])
    if not m:
        return None
    return sonuc(t, m.start(), m.end(), "belirli bir süre")


def h_tutar_silme(t, rng):
    # Parantezde yazili karsiligi kalan tutar silinmis sayilmaz.
    m = sec(rng, parantezsiz_tutarlar(t))
    if not m:
        return None
    return sonuc(t, m.start(), m.end(), "belirli bir tutar")


def h_oran_silme(t, rng):
    m = sec(rng, adaylar(ORAN, t))
    if not m:
        return None
    return sonuc(t, m.start(), m.end(), "belirli bir oran")


def h_parantez_celiskisi(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t) + adaylar(ORAN, t)
                  if m["par"]])
    if not m:
        return None
    n = int(m["n"])
    on = "yüzde " if m["yazi"].lower().startswith("yüzde") else ""
    return sonuc(t, m.start("yazi"), m.end("yazi"),
                 on + sayi_yaz(n + 10))


def h_madde_no_degisimi(t, rng):
    m = BASLIK.match(t)
    if not m:
        return None
    p = m["no"].split(".")
    p[-1] = str(int(p[-1]) + 1)
    return sonuc(t, m.start("no"), m.end("no"), ".".join(p))


def h_farkli_hukum_tekrar_silme(t, rng):
    gruplar = defaultdict(list)
    for desen, ad in ((SURE, "belirli bir süre"),
                      (ORAN, "belirli bir oran"),
                      (TUTAR, "belirli bir tutar")):
        for m in (parantezsiz_tutarlar(t) if desen is TUTAR
                  else adaylar(desen, t)):
            b = m.groupdict().get("birim") or "%"
            gruplar[m["n"], m.groupdict().get("kesir"),
                    b.lower(), ad].append(m)
    uygun = []
    for (*_, ad), ms in gruplar.items():
        for a, b in zip(ms, ms[1:]):
            if baglam(t, a) != baglam(t, b):
                uygun.append((b, ad))
    s = sec(rng, uygun)
    if not s:
        return None
    return sonuc(t, s[0].start(), s[0].end(), s[1])


def baglam(t, m):
    return (re.findall(r"\w+", t[max(0, m.start() - 60):m.start()].lower()),
            re.findall(r"\w+", t[m.end():m.end() + 60].lower()))


def h_yer_degistirme(t, rng):
    for desen in (SURE, ORAN, TUTAR):
        ms = [m for m in adaylar(desen, t)
              if not m.groupdict().get("par")]
        for a in ms:
            for b in ms:
                if (a.start() < b.start() and a["n"] != b["n"]
                        and a.groupdict().get("birim")
                        == b.groupdict().get("birim")
                        and not a.groupdict().get("kesir")
                        and not b.groupdict().get("kesir")):
                    y = (t[:a.start("n")] + b["n"]
                         + t[a.end("n"):b.start("n")] + a["n"]
                         + t[b.end("n"):])
                    return y, f"{a.group()} / {b.group()}", "yerleri degisti"
    return None


def h_sayi_ekleme(t, rng):
    ek = " Ayrıca 45 gün içinde 750 TL ödenir."
    return t.rstrip() + ek, "", ek.strip()


HATALAR = {f.__name__[2:]: f for f in (
    h_sure_degeri, h_sure_birimi, h_is_gunu_gun, h_sure_silme,
    h_oran_degeri, h_oran_silme, h_tutar_degeri, h_tutar_silme,
    h_para_birimi, h_tarih, h_tarih_ay_adi, h_atif_degistirme,
    h_atif_silme, h_parantez_celiskisi, h_madde_no_degisimi,
    h_farkli_hukum_tekrar_silme, h_yer_degistirme, h_sayi_ekleme)}


def e_madde_no_kaldirma(t, rng):
    m = BASLIK.match(t)
    return m and sonuc(t, m.start(), m.end(), "")


def e_parantez_sadelestirme(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t) + adaylar(ORAN, t)
                  if m["par"] and m["yazi"].lower().replace("yüzde ", "")
                  == sayi_yaz(int(m["n"]))])
    return m and sonuc(t, m.start("par"), m.end("par"), "")


def e_is_gunu_yazimi(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t)
                  if m["birim"].lower() in ("iş günü", "işgünü")])
    return m and sonuc(t, m.start("birim"), m.end("birim"),
                       "işgünü" if " " in m["birim"] else "iş günü")


def e_tl_yazimi(t, rng):
    m = sec(rng, [m for m in adaylar(TUTAR, t) if m["birim"] == "TL"
                  and not t[m.end():].startswith(("'", "’"))])
    return m and sonuc(t, m.start("birim"), m.end("birim"), "Türk lirası")


def e_yazili_sure(t, rng):
    m = sec(rng, [m for m in adaylar(SURE, t) if not m["par"]
                  and m["birim"].lower() in ("gün", "ay", "iş günü")
                  and int(m["n"].replace(".", "")) > 1])
    return m and sonuc(t, m.start("n"), m.end("n"),
                       sayi_yaz(int(m["n"].replace(".", ""))))


ESDEGERLER = {f.__name__[2:]: f for f in (
    e_madde_no_kaldirma, e_parantez_sadelestirme,
    e_is_gunu_yazimi, e_tl_yazimi, e_yazili_sure)}

_ANLAMLI = re.compile(
    r"\d|%|\b(?:bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|"
    r"kırk|elli|altmış|yetmiş|seksen|doksan|yüz|bin|gün\w*|iş|takvim|"
    r"ay\w*|yıl\w*|hafta|tl|usd|eur|ocak|mart|şubat|aralık)\b", re.I)


def degisiklik_dogrula(eski, yeni):
    """Degisikligin sayi, birim veya tarih ifadesini etkiledigini
    olculen modulden bagimsiz olarak kelime farkiyla denetler."""
    a, b = re.findall(r"\S+", eski), re.findall(r"\S+", yeni)
    cikan, giren = [], []
    for tur, i1, i2, j1, j2 in difflib.SequenceMatcher(
        None, a, b, autojunk=False
    ).get_opcodes():
        if tur != "equal":
            cikan += a[i1:i2]
            giren += b[j1:j2]
    etkili = bool(_ANLAMLI.search(" ".join(cikan + giren)))
    return {"gecerli": etkili and cikan != giren,
            "cikan": cikan, "giren": giren}


def bilgi_hala_var(kaynak, once, tahmin):
    """Silinen sayi ve birim tahminde kaynaktaki kadar geciyorsa
    silme islemi gercek bir bilgi kaybi olusturmamistir."""
    def say(metin, aranan):
        return sum(
            (m["n"], (m.groupdict().get("birim") or "%").lower()) == aranan
            for d in (SURE, ORAN, TUTAR) for m in adaylar(d, metin))
    for d in (SURE, ORAN, TUTAR):
        m = d.fullmatch(once)
        if m:
            a = (m["n"], (m.groupdict().get("birim") or "%").lower())
            return say(tahmin, a) >= max(say(kaynak, a), 1)
    return False


def uret():
    kayitlar, elenen = [], []
    for bolme in BOLMELER:
        for r in veri_oku(bolme):
            for taban, metin in (("kaynak_kopyasi", r["orijinal"]),
                                 ("referans", r["sade"])):
                for sinif, islevler in (("hata", HATALAR),
                                        ("esdeger", ESDEGERLER)):
                    if sinif == "esdeger" and taban == "referans":
                        continue
                    for tur, f in islevler.items():
                        rng = random.Random(
                            f"{SEED}-{bolme}-{r['id']}-{taban}-{tur}")
                        s = f(metin, rng)
                        if not s:
                            continue
                        k = {"ornek_id": r["id"], "bolme": bolme,
                             "taban": taban, "sinif": sinif, "tur": tur,
                             "once": s[1], "sonra": s[2],
                             "kaynak": r["orijinal"], "tahmin": s[0],
                             "dogrulama": degisiklik_dogrula(metin, s[0])}
                        if tur.endswith("silme") and bilgi_hala_var(
                                r["orijinal"], s[1], s[0]):
                            k["dogrulama"]["gecerli"] = False
                            k["dogrulama"]["neden"] = "bilgi hala var"
                        (kayitlar if k["dogrulama"]["gecerli"]
                         else elenen).append(k)
    ozet = Counter((k["sinif"], k["taban"], k["tur"]) for k in kayitlar)
    json_yaz(HATA_DOSYASI, {
        "aciklama": "Yapay ornekler. Gercek veri setinin parcasi degildir.",
        "seed": SEED,
        "veri_sha256": {b: sha256(VERI / f"{b}.jsonl") for b in BOLMELER},
        "adet": len(kayitlar), "dogrulamada_elenen": elenen,
        "dagilim": {"/".join(k): v for k, v in sorted(ozet.items())},
        "ornekler": kayitlar})
    print("Uretilen:", len(kayitlar), "elenen:", len(elenen))


# ---------------------------------------------------------------
# Yapay tarih ornekleri (genisletilmis kume).
# Gercek veride tarih az oldugu icin gercek metnin sonuna tarihli
# bir cumle eklenir; degisiklik yalnizca bu cumlede yapilir.
# ---------------------------------------------------------------

_AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
          "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def tarih_ornekleri(rng):
    """(sinif, tur, kaynak cumle, tahmin cumle) listesi."""
    g, a, y = rng.randint(1, 27), rng.randrange(12), rng.randint(2020, 2030)
    g2 = g + 1
    a2 = (a + rng.randint(1, 11)) % 12
    ad, ad2 = _AYLAR[a], _AYLAR[a2]
    c = "Son ödeme {} tarihinde yapılır.".format
    b = "Başvurular {} gününe kadar alınır.".format
    r = "Kampanya {} arasında geçerlidir.".format
    k = "Bildirim {} sonuna kadar gönderilir.".format
    iki = "Başvuru {} tarihinde başlar, ödeme {} tarihinde yapılır.".format
    t, n = f"{g} {ad} {y}", f"{g:02}.{a + 1:02}.{y}"
    kucuk = ad.replace("İ", "i").replace("I", "ı").lower()
    buyuk = ad.replace("i", "İ").replace("ı", "I").upper()
    return [
        ("hata", "tarih_ay_adi", c(t), c(f"{g} {ad2} {y}")),
        ("hata", "tarih_ay_adi_yilsiz", b(f"{g} {ad}"), b(f"{g} {ad2}")),
        ("hata", "tarih_ay_adi_rakamli", c(t),
         c(f"{g:02}.{a2 + 1:02}.{y}")),
        ("hata", "tarih_gun", c(t), c(f"{g2} {ad} {y}")),
        ("hata", "tarih_yil", c(t), c(f"{g} {ad} {y + 1}")),
        ("hata", "tarih_yil_silme", c(t), c(f"{g} {ad}")),
        ("hata", "tarih_silme", c(t), "Son ödeme zamanında yapılır."),
        ("hata", "tarih_ekleme", "Son ödeme zamanında yapılır.", c(t)),
        ("hata", "tarih_yer_degistirme", iki(t, f"{g2} {ad2} {y}"),
         iki(f"{g2} {ad2} {y}", t)),
        ("hata", "tarih_araligi_ay", r(f"{g} {ad} {y} - {g2} {ad2} {y + 1}"),
         r(f"{g} {ad} {y} - {g2} {ad} {y + 1}")),
        ("hata", "tarih_araligi_gun", r(f"{g}-{g2} {ad} {y}"),
         r(f"{g}-{g2 + 1} {ad} {y}")),
        ("hata", "yalniz_ay_adi", k(f"{ad} ayı"), k(f"{ad2} ayı")),
        ("hata", "ay_ve_yil", k(f"{ad} {y} dönemi"), k(f"{ad2} {y} dönemi")),
        ("esdeger", "tarih_rakamli_yazim", c(t), c(n)),
        ("esdeger", "tarih_ay_adli_yazim", c(n), c(t)),
        ("esdeger", "tarih_kucuk_harf", c(t), c(f"{g} {kucuk} {y}")),
        ("esdeger", "tarih_buyuk_harf", c(t), c(f"{g} {buyuk} {y}")),
        ("esdeger", "tarih_yazili_gun", c(t), c(
            f"{sayi_yaz(g) if g > 1 else g} {ad} {y}")),
        ("esdeger", "tarih_yilsiz_kucuk_harf", b(f"{g} {ad}"),
         b(f"{g} {kucuk}")),
        ("esdeger", "tarih_araligi_kisa_yazim",
         r(f"{g} {ad} {y} - {g2} {ad} {y}"), r(f"{g}-{g2} {ad} {y}")),
        ("esdeger", "tarih_disi_aralik",
         "Satırlar arasında 5 aralık bırakılır.",
         "Satırlar arasında 5 boşluk bırakılır."),
        ("esdeger", "tarih_disi_ocak",
         "Mutfakta 2 ocak bulunur.", "Mutfakta 2 adet ocak bulunur."),
    ]


def uret_tarih():
    """Onceki yapay kumeyi aynen korur, tarih orneklerini ekler."""
    eski = json.loads(HATA_DOSYASI.read_text(encoding="utf-8"))
    yeni, elenen = [], []
    for bolme, adet in (("train", 40), ("val", 12)):
        # Madde numarasi V2.3'te tek basina uyari urettigi icin
        # tasiyici metinler rakamla baslamayanlardan secilir.
        uygun = [r for r in veri_oku(bolme)
                 if not re.match(r"\s*(?:\d|madde)", r["orijinal"], re.I)]
        rng = random.Random(f"{SEED}-tarih-{bolme}")
        for r in rng.sample(uygun, adet):
            for sinif, tur, kc, tc in tarih_ornekleri(rng):
                d = degisiklik_dogrula(kc, tc)
                d["gecerli"] = d["cikan"] != d["giren"]
                (yeni if d["gecerli"] else elenen).append({
                    "ornek_id": r["id"], "bolme": bolme,
                    "taban": "kaynak_kopyasi", "sinif": sinif, "tur": tur,
                    "once": kc, "sonra": tc,
                    "kaynak": r["orijinal"].rstrip() + " " + kc,
                    "tahmin": r["orijinal"].rstrip() + " " + tc,
                    "dogrulama": d})
    json_yaz(TARIH_DOSYASI, {
        **{k: eski[k] for k in ("aciklama", "seed", "veri_sha256")},
        "onceki_kume_sha256": sha256(HATA_DOSYASI),
        "onceki_adet": len(eski["ornekler"]), "yeni_adet": len(yeni),
        "dogrulamada_elenen": elenen,
        "ornekler": eski["ornekler"] + yeni})
    print("Onceki:", len(eski["ornekler"]), "yeni:", len(yeni),
          "elenen:", len(elenen))


# ---------------------------------------------------------------
# Olcum
# ---------------------------------------------------------------

def modulleri_yukle(klasor):
    klasor = Path(klasor).resolve()
    sys.path[:] = [p for p in sys.path
                   if Path(p or ".").resolve() != V2]
    sys.path.insert(0, str(klasor))
    yuklenen = {}
    for ad in MODULLER:
        m = __import__(ad)
        if Path(m.__file__).resolve().parent != klasor:
            raise RuntimeError(f"Yanlis modul yuklendi: {m.__file__}")
        yuklenen[ad] = m
    return yuklenen


def sayisal_uyarilar(s):
    u = [{"tur": t, "gerekce": f"{o[0]} {o[1]}".strip()}
         for t in ("eksik", "yeni", "gecersiz_kaynak", "gecersiz_tahmin")
         for o in s[t]]
    return {"basarili": s["basarili"], "uyarilar": u,
            "ayrinti": {k: s[k] for k in (
                "uyarilar", "bilgiler", "onem", "madde_no") if k in s}}


def hukuki_uyarilar(s):
    u = [{"tur": t, "gerekce": o} for t in ("eksik", "yeni") for o in s[t]]
    u += [{"tur": "celiski", "gerekce": f"{c['kaynak']} -> {c['tahmin']}"}
          for c in s["celiskiler"]]
    u += [{"tur": x["hata"], "gerekce": alan}
          for alan in ("taraf_eylem", "mantiksal_baglac")
          for x in s[alan]["uyumsuzluklar"]]
    return {"basarili": s["basarili"], "uyarilar": u}


def kategori_uyarilar(s):
    u = [{"tur": t, "gerekce": f"{x['kategori']}: {x['bilgi']}"}
         for t in ("kategori_supheleri", "belirsiz_bilgiler",
                   "sayisal_supheler") for x in s[t]]
    u += [{"tur": "eksik_kategori", "gerekce": k}
          for k in s["eksik_kategori_supheleri"]]
    return {"basarili": s["basarili"], "uyarilar": u}


def olcum_yap(surum, klasor):
    m = modulleri_yukle(klasor)
    sk = m["sayi_normalizasyonu"].sayisal_kontrol
    hk = m["hukuki_kontrol"].hukuki_kontrol
    kk = m["kategori_kontrolu"].kategori_kontrolu
    ornekler, ozet, hatasiz_gecen = [], {}, {}
    for bolme in BOLMELER:
        say, tur = Counter(), Counter()
        for r in veri_oku(bolme):
            s = sayisal_uyarilar(sk(r["orijinal"], r["sade"]))
            h = hukuki_uyarilar(hk(r["orijinal"], r["sade"]))
            k = kategori_uyarilar(kk(r["orijinal"], {
                "sadelestirilmis_metin": r["sade"],
                "kritik_bilgiler": r["kritik"]}))
            kimlik = sk(r["orijinal"], r["orijinal"])["basarili"]
            hatasiz_gecen["referans", bolme, r["id"]] = s["basarili"]
            hatasiz_gecen["kaynak_kopyasi", bolme, r["id"]] = kimlik
            ornekler.append({"id": r["id"], "bolme": bolme, "sayisal": s,
                             "hukuki": h, "kategori": k,
                             "sayisal_kimlik_denemesi": kimlik})
            say["ornek"] += 1
            say["kimlik_gecen"] += kimlik
            for ad, x in (("sayisal", s), ("hukuki", h), ("kategori", k)):
                say[ad + "_gecen"] += x["basarili"]
                tur.update(ad + "/" + t for t in
                           {u["tur"] for u in x["uyarilar"]})
        ozet[bolme] = {**say, "uyari_turu_ornek_sayisi":
                       dict(sorted(tur.items()))}

    yapay = json.loads(HATA_DOSYASI.read_text(encoding="utf-8"))
    tablo, yapay_sonuc = defaultdict(Counter), []
    for i, o in enumerate(yapay["ornekler"]):
        gecti = sk(o["kaynak"], o["tahmin"])["basarili"]
        # Hatasiz hali de uyari alan ornek, eklenen hatanin
        # gercekten yakalandigini gostermez.
        ayirt = hatasiz_gecen[o["taban"], o["bolme"], o["ornek_id"]]
        yapay_sonuc.append({"no": i, "gecti": gecti, "ayirt_edici": ayirt})
        a = f"{o['sinif']}/{o['taban']}/{o['tur']}"
        tablo[a]["toplam"] += 1
        tablo[a]["uyari_verilen"] += not gecti
        tablo[a]["ayirt_edici"] += ayirt
        tablo[a]["ayirt_edici_uyari"] += ayirt and not gecti
    return {
        **({} if HATA_DOSYASI.name == "hata_eklenmis_ornekler.json"
           else {"kume": HATA_DOSYASI.name}),
        "surum": surum,
        "not": "Gecis oranlari model dogrulugu degildir.",
        "kapsam": "sayisal, hukuki, kategori (NLI yok); train ve val",
        "modul_sha256": {a: sha256(x.__file__) for a, x in m.items()},
        "veri_sha256": {b: sha256(VERI / f"{b}.jsonl") for b in BOLMELER},
        "yapay_sha256": sha256(HATA_DOSYASI),
        "betik_sha256": sha256(__file__),
        "ozet": ozet, "yapay_ozet": {k: dict(v) for k, v in
                                     sorted(tablo.items())},
        "ornekler": ornekler, "yapay_sonuclar": yapay_sonuc}


def json_esit(a, b):
    """Betik surumu disinda butun olcum icerigini karsilastirir."""
    a = json.loads(json.dumps(a, default=str))
    return {**a, "betik_sha256": 0} == {**b, "betik_sha256": 0}


def karsilastir(eski_yol, yeni_yol, cikti):
    e, y = (json.loads(Path(p).read_text(encoding="utf-8"))
            for p in (eski_yol, yeni_yol))
    for alan in ("veri_sha256", "yapay_sha256", "betik_sha256"):
        if e[alan] != y[alan]:
            raise RuntimeError(f"Olcum kosullari farkli: {alan}")
    gecis = defaultdict(list)
    for a, b in zip(e["ornekler"], y["ornekler"]):
        assert (a["id"], a["bolme"]) == (b["id"], b["bolme"])
        for m in ("sayisal", "hukuki", "kategori"):
            if a[m]["basarili"] != b[m]["basarili"]:
                yon = ("uyari->gecti" if b[m]["basarili"]
                       else "gecti->uyari")
                gecis[f"{m}/{a['bolme']}/{yon}"].append(a["id"])
    tablo, kotulesen = {}, []
    for k in e["yapay_ozet"]:
        a, b = e["yapay_ozet"][k], y["yapay_ozet"][k]
        hata = k.startswith("hata/kaynak")
        satir = {"toplam": a["toplam"], "eski_uyari": a["uyari_verilen"],
                 "yeni_uyari": b["uyari_verilen"],
                 "eski_ayirt": [a["ayirt_edici_uyari"], a["ayirt_edici"]],
                 "yeni_ayirt": [b["ayirt_edici_uyari"], b["ayirt_edici"]]}
        tablo[k] = satir
        if hata and b["uyari_verilen"] < a["uyari_verilen"]:
            kotulesen.append(k)
        if k.startswith("esdeger") and (
                b["uyari_verilen"] > a["uyari_verilen"]):
            kotulesen.append(k)
    yapay = json.loads(HATA_DOSYASI.read_text(encoding="utf-8"))["ornekler"]
    yeni_kacan = [
        {"no": a["no"], "ornek_id": yapay[a["no"]]["ornek_id"],
         "taban": yapay[a["no"]]["taban"], "tur": yapay[a["no"]]["tur"]}
        for a, b in zip(e["yapay_sonuclar"], y["yapay_sonuclar"])
        if not a["gecti"] and b["gecti"]
        and yapay[a["no"]]["sinif"] == "hata"]
    r = {"eski": e["surum"], "yeni": y["surum"],
         "ozet_eski": e["ozet"], "ozet_yeni": y["ozet"],
         "karari_degisen": {k: {"adet": len(v), "id": v}
                            for k, v in sorted(gecis.items())},
         "yapay_tablo": tablo, "kotulesen_turler": kotulesen,
         "eskiden_yakalanip_simdi_gecen_hatalar": yeni_kacan,
         "degisen_moduller": [m for m in e["modul_sha256"]
                              if e["modul_sha256"][m]
                              != y["modul_sha256"][m]]}
    json_yaz(cikti, r)
    ozet_yazdir(r)


def ozet_yazdir(r):
    for b in BOLMELER:
        a, c = r["ozet_eski"][b], r["ozet_yeni"][b]
        for m in ("sayisal", "hukuki", "kategori", "kimlik"):
            print(f"{b:5} {m:9} {a[m + '_gecen']:4} -> "
                  f"{c[m + '_gecen']:4} / {a['ornek']}")
    print("Degisen moduller:", r["degisen_moduller"])
    for k, v in r["karari_degisen"].items():
        print(k, v["adet"])
    print(f"{'tur':52}{'n':>5}{'eski':>6}{'yeni':>6}  ayirt edici")
    for k, v in r["yapay_tablo"].items():
        print(f"{k:52}{v['toplam']:5}{v['eski_uyari']:6}"
              f"{v['yeni_uyari']:6}  {v['eski_ayirt']} {v['yeni_ayirt']}")
    print("Kotulesen turler:", r["kotulesen_turler"])
    print("Yeni kacan hata:",
          len(r["eskiden_yakalanip_simdi_gecen_hatalar"]))


def main():
    global HATA_DOSYASI
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.
                                RawDescriptionHelpFormatter)
    p.add_argument("--kume", default=str(HATA_DOSYASI))
    a = p.add_subparsers(dest="komut", required=True)
    a.add_parser("uret")
    a.add_parser("uret-tarih")
    o = a.add_parser("olc")
    o.add_argument("--surum", required=True)
    o.add_argument("--moduller", required=True)
    o.add_argument("--cikti", required=True)
    k = a.add_parser("karsilastir")
    k.add_argument("eski")
    k.add_argument("yeni")
    k.add_argument("--cikti", required=True)
    d = a.add_parser("dogrula")
    d.add_argument("sonuc")
    d.add_argument("--moduller", required=True)
    x = p.parse_args()
    HATA_DOSYASI = Path(x.kume).resolve()

    if x.komut == "uret":
        uret()
    elif x.komut == "uret-tarih":
        uret_tarih()
    elif x.komut == "olc":
        s = olcum_yap(x.surum, x.moduller)
        json_yaz(x.cikti, s)
        print(json.dumps(s["ozet"], ensure_ascii=False, indent=1))
    elif x.komut == "karsilastir":
        karsilastir(x.eski, x.yeni, x.cikti)
    else:
        kayit = json.loads(Path(x.sonuc).read_text(encoding="utf-8"))
        ayni = json_esit(olcum_yap(kayit["surum"], x.moduller), kayit)
        print("Olcum yeniden uretildi:", "AYNI" if ayni else "FARKLI")
        sys.exit(0 if ayni else 1)


if __name__ == "__main__":
    main()
