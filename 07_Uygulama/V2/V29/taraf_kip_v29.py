"""V2.9 taraf, kisi eki, iyelik ve kip denetimi.

V2.8 denetimi yalnizca "banka" / "musteri" sozcuklerini ariyordu. Bu modul
Turkce kisi ve iyelik eklerini de taraf bilgisine cevirir:

  -ebiliriz, bankamiz, tarafimizca  -> banka   (sozlesmede "Biz" = banka)
  -ebilirsiniz, hesabiniz, size     -> musteri

Uc tur kayit cikarilir ve kaynak ile tahmin arasinda karsilastirilir:
  eylem : (taraf, kip, eylem koku)       "banka tahsil edebilir"
  iyelik: (isim koku, sahip)             "hesabiniz" / "bankanin hesabi"
  yon   : (eylem koku, durum, taraf)     "size iade", "bankaya odeme"

Taraf bulunamayan durum "basarili" sayilmaz; durum alani BELIRSIZ olur.
Sozluk ve kurallar yalnizca train verisiyle gelistirildi.
"""

import re
import sys
import unicodedata

from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kategori_kontrolu import kok_bul, kok_esit
from sayi_normalizasyonu import tr_lower

VERSION = "2.9.0"

BANKA, MUSTERI, KEFIL = "banka", "musteri", "kefil"

UYUMLU, BELIRSIZ, UYUMSUZ = "UYUMLU", "BELIRSIZ", "UYUMSUZ"

# Ayni eylemin iki metinde ayni baglamda gectigini kabul etmek icin
# gereken en az cevre ortusmesi. Train referanslarinda secildi.
BAGLAM_ESIGI = 0.25
PENCERE = 7

CUMLE = re.compile(r"(?<!\d)[.!?](?!\w)|[\n•●]")

TARAF_KOKU = (
    (r"banka(?:m[ıi]z|n[ıi]z)?", BANKA),
    (r"m[üu]şteri(?:m[ıi]z)?", MUSTERI),
    (r"t[üu]ketici", MUSTERI),
    (r"hamil[ıi]?", MUSTERI),
    (r"kefil(?:ler)?", KEFIL),
)

# Ek -> durum. "ca" edeni gosterir (Bankaca, tarafimizca).
DURUM_EKI = (
    ("yalin", r""),
    ("ilgi", r"n?[ıiuü]n"),
    ("yonelme", r"[yn]?[ae]"),
    ("ayrilma", r"n?[dt][ae]n"),
    ("belirtme", r"[yn]?[ıiuü]"),
    ("eden", r"n?c[ae]"),
)

ZAMIR = {
    "siz": (MUSTERI, "yalin"), "sizin": (MUSTERI, "ilgi"),
    "size": (MUSTERI, "yonelme"), "sizden": (MUSTERI, "ayrilma"),
    "sizi": (MUSTERI, "belirtme"),
    "biz": (BANKA, "yalin"), "bizim": (BANKA, "ilgi"),
    "bize": (BANKA, "yonelme"), "bizden": (BANKA, "ayrilma"),
    "bizi": (BANKA, "belirtme"),
    "tarafınıza": (MUSTERI, "yonelme"), "tarafınızdan": (MUSTERI, "eden"),
    "tarafınızca": (MUSTERI, "eden"),
    "tarafımıza": (BANKA, "yonelme"), "tarafımızdan": (BANKA, "eden"),
    "tarafımızca": (BANKA, "eden"),
}

# "Musteri Iletisim Merkezi", "banka subeleri": taraf degil, tamlama.
TAMLAMA_SONRASI = re.compile(
    r"(?:iletişim|hizmet|şube|kart|hesa[bp]|numara|ad[ıi]na|merkez|"
    r"internet|mobil|pos|çalışan|personel|kayı|veya|veyahut|"
    r"yahut|grup|nezd|fiyat|kredi|defter|sır|sigorta|bilgi)\w*"
)

YARDIMCI = re.compile(
    r"(?:ed|et|ol|bulun|k[ıi]l|yap|edil|olun|eyle|kal|ver|al)"
)

KIP = (
    ("yetki", re.compile(
        r"\w{2,}[ae]b[ıi]l(?:ir|ece[kğ])\w*")),
    ("yasak", re.compile(
        r"\w+[ae]m[ae]z(?:s[ıi]n[ıi]z|l[ae]r|d[ıi]r)?"
        r"|\w+[ae]m[ae]yac[ae][kğ]\w*|\w+[ae]m[ae]y[ıi]z")),
    ("zorunluluk", re.compile(
        r"\w{2,}m[ae]l[ıi](?:d[ıi]r(?:l[ae]r)?|s[ıi]n[ıi]z|y[ıi]z|l[ae]r)?")),
)

AD_KIPI = (
    ("yetki", re.compile(r"yetkili(?:dir(?:ler)?|siniz|yiz)?")),
    ("zorunluluk", re.compile(
        r"(?:zorunda|yükümlü|mükellef|mecbur)"
        r"(?:d[ıiuü]rl?[ae]?r?|s[ıiuü]n[ıiuü]z|y[ıiuü]z|[ıiuü]z)?")),
)

KESIN = re.compile(
    r"(?!\w+[dt][ıiuü]r$)(?!\w*[^ıiuüae\W]l[ae]r$)(?!\w*[ıiuüae][^r\W]?l[ae]r$)"
    r"\w{2,}(?:[ıiuüae]r|[ae]z)(?:s[ıiuü]n[ıiuü]z|[ıiuü]z|l[ae]r)?"
    r"|\w{2,}[ae]c[ae][kğ](?:t[ıi]r|l[ae]rd[ıi]r|s[ıi]n[ıi]z|[ıi]z)"
    r"|\w{2,}m[ae]kt[ae](?:d[ıi]r(?:l[ae]r)?|s[ıi]n[ıi]z|y[ıi]z)"
    r"|\w{2,}[ıiuü]yor(?:s?un?uz|lar|um)?"
)

COGUL_1 = re.compile(
    r"\w+(?:[ae]b[ıi]liriz|[ae]c[ae]ğ[ıi]z|[ıiuü]yoruz|m[ae]l[ıi]y[ıi]z|"
    r"[ıiuüae]r[ıiuü]z|m[ae]y[ıi]z|t[ae]y[ıi]z|l[ıi]y[ıi]z|l[üu]y[üu]z)"
)
COGUL_2 = re.compile(r"\w{2,}s[ıiuü]n[ıiuü]z(?:d[ıi]r)?|\w{2,}(?:[ıiuü]r|m[ae]z)?s[ae]n[ıi]z")
TEKIL_1 = re.compile(r"\w+(?:[ıiuüae]r[ıiuü]m|[ıiuü]yorum|[ae]c[ae]ğ[ıi]m)")

# Musteri beyani: "kabul ederiz" banka demek degildir.
BEYAN = re.compile(r"(?:kabul|beyan|taahhüt|talep|rica|onay|teyit|muvafakat)\w*")

EYLEM_EKI = re.compile(
    r"(?:y?[ae]b[ıi]l(?:ir|ece[kğ])|y?[ae]m[ae][zy]|m[ae]l[ıi]|m[ae]kt[ae]|"
    r"y?[ae]c[ae][kğ]|[ıiuü]yor|m[ae][zy]|[ıiuüae]r|[ae]n$)\w*$"
)
EDILGEN_KOK = re.compile(r"\w+(?:[ıiuü]l|[ıiuü]n|l[ae]n|[ae]n)")
# -n / -l ile biten ama etken eylemler.
ETKEN = re.compile(
    r"(?:kullan|bulun|yararlan|faydalan|edin|kazan|öğren|savun|güven|"
    r"üstlen|dayan|say[ıi]l|çekil|katlan|borçlan|\w*len(?=dir)|kon|sun|tan[ıi])"
)


def edilgen_mi(kelime):
    kok = EYLEM_EKI.sub("", kelime)
    return bool(EDILGEN_KOK.fullmatch(kok)) and not ETKEN.fullmatch(kok)


# Ozne aranmayan kisisiz yuklemler.
KISISIZ = re.compile(r"(?:gerek|geçerl|mümkün|söz)\w*")

# "bankanin belirledigi", "banka tarafindan belirlenen"
SIFAT_3 = re.compile(r"\w{2,}(?:d[ıiuü]ğ|t[ıiuü]ğ|[ae]c[ae]ğ)[ıiuü]\w{0,3}")
SIFAT_EDILGEN = re.compile(r"\w{2,}(?:[ıiuü]l|[ıiuü]n|l[ae]n)(?:[ae]n|m[ıiuü]ş|[ae]c[ae]k)")

ILGI_YAN = re.compile(
    r"\w+(?:d[ıiuü]ğ|t[ıiuü]ğ|[ae]c[ae]ğ)(?P<kisi>[ıiuü]m[ıiuü]z|[ıiuü]n[ıiuü]z)\w*"
)

ISIMLER = (
    "hesab", "borç", "borc", "kredi", "kart", "şube", "alacak", "alacağ",
    "ücret", "talep", "taleb", "onay", "limit", "mevduat", "bakiye",
    "teminat", "sigorta", "adres", "imza", "talimat",
)

IYELIK = re.compile(
    r"(?P<isim>" + "|".join(ISIMLER) + r")"
    r"(?:l[ae]r)?"
    r"(?P<kisi>[ıiuü]?[mn][ıiuü]z|[sıiuü][ıiuü]?)"
    r"(?:n?[ıiuü]n|n?[dt][ae](?:n|ki\w*)?|[yn]?[ae]|[yn]?[ıiuü]|yl[ae])?"
)


def temizle(metin):
    metin = tr_lower(unicodedata.normalize("NFC", metin))
    metin = metin.replace("\u00ad", "").replace("’", "'").replace("‘", "'")
    # "Banka'nin", "Kefil' in" -> tek kelime
    metin = re.sub(r"(?<=\w)'\s?(?=\w)", "", metin)
    return re.sub(r"\([^()]*\)", " ", metin)


@lru_cache(maxsize=65536)
def taraf_coz(kelime):
    """(taraf, durum) veya None"""

    if kelime in ZAMIR:
        return ZAMIR[kelime]

    for kok, taraf in TARAF_KOKU:
        for durum, ek in DURUM_EKI:
            if re.fullmatch(kok + ek, kelime):
                return taraf, durum

    return None


@lru_cache(maxsize=65536)
def _kok(kelime):
    kelime = re.sub(
        r"(?:[ae]b[ıi]l(?:ir|ece[kğ])\w*|[ae]m[ae]z\w*|m[ae]l[ıi]\w*|"
        r"m[ae]kt[ae]\w*|[ae]c[ae][kğ]\w*|m[ae](?:y[ae]|kl[ae]|k)?|[ıiuü]yor\w*)$",
        "", kelime
    ) or kelime
    return kok_bul(kelime)


def cumleler(metin):
    for c in CUMLE.split(temizle(metin)):
        kelimeler = re.findall(r"[^\W\d_]+|,|:", c.replace(";", ":"))
        if len(kelimeler) > 1:
            yield kelimeler


def _eylem_koku(k, i):
    """Yardimci eylemde asil eylemi (onceki adi) dondurur."""

    kelime = k[i]

    if YARDIMCI.match(kelime) and i and k[i - 1] not in ",:":
        onceki = k[i - 1]
        if taraf_coz(onceki) is None:
            return _kok(onceki), i - 1

    return _kok(kelime), i


IYELIKLI = re.compile(r"\w+[ıiuü]n(?:[ıiuüae]|d[ae]n?)")


def _ozne(k, son, edilgen, ilgi=False):
    """Yuklemden geriye en yakin eden. Bulunamazsa None."""

    for j in range(son - 1, -1, -1):
        t = taraf_coz(k[j])

        if t is None:
            continue

        taraf, durum = t
        sonraki = k[j + 1] if j + 1 < len(k) else ""

        # "Musteri tarafindan imzalanmis ... yerine getirebilir": eden,
        # yalnizca edilgen yuklemin tarafidir.
        if durum == "eden" or (durum == "yalin" and sonraki == "tarafından"):
            if edilgen:
                return taraf
            continue

        if ilgi and durum == "ilgi":
            # "kart hamilinin mevduat hesabina": eden degil, tamlayan.
            if any(IYELIKLI.fullmatch(x) for x in k[j + 1:j + 3]):
                continue
            return taraf

        if edilgen or ilgi or durum != "yalin":
            continue

        if TAMLAMA_SONRASI.fullmatch(sonraki):
            continue

        return taraf

    return None


def _ilk_ozne(k, son):
    ilk = None

    for j in range(son):
        t = taraf_coz(k[j])
        sonraki = k[j + 1] if j + 1 < len(k) else ""

        if (t and t[1] == "yalin" and sonraki != "tarafından"
                and not TAMLAMA_SONRASI.fullmatch(sonraki)):
            # "Musteri, ..." virgulu ozneyi acikca ayirir.
            if sonraki == ",":
                return t[0]
            ilk = ilk or t[0]

    return ilk


def _cevre(k, i):
    bas, son = max(0, i - PENCERE), i + 3
    return frozenset(
        kok_bul(w) for w in k[bas:son]
        if len(w) > 3 and taraf_coz(w) is None
    )


def kayitlari_cikar(metin):
    eylem, iyelik, yon = [], [], []

    for k in cumleler(metin):
        yuklemler = []

        for i, w in enumerate(k):
            if w in ",:":
                continue

            t = taraf_coz(w)

            # --- iyelik ---
            m = IYELIK.fullmatch(w) if t is None else None

            if m:
                kisi = m.group("kisi")
                sahip = None

                if kisi.endswith("z"):
                    sahip = BANKA if "m" in kisi else MUSTERI
                else:
                    for j in range(i - 1, max(-1, i - 4), -1):
                        s = taraf_coz(k[j])
                        if s and s[1] == "ilgi":
                            sahip = s[0]
                            break

                if sahip:
                    iyelik.append({
                        "isim": kok_bul(m.group("isim")),
                        "sahip": sahip, "kelime": w
                    })

            # --- ilgi yan cumlesi: yaptigimiz / yaptiginiz ---
            m = ILGI_YAN.fullmatch(w)

            if m:
                kok, yer = _eylem_koku(k, i)
                eylem.append({
                    "taraf": BANKA if "m" in m.group("kisi") else MUSTERI,
                    "kip": "yan", "kok": kok, "kelime": w,
                    "cevre": _cevre(k, yer), "yer": i
                })
                continue

            # --- 3. kisi sifat-fiil: bankanin belirledigi ---
            if t is None and SIFAT_3.fullmatch(w) or SIFAT_EDILGEN.fullmatch(w):
                edilgen = not SIFAT_3.fullmatch(w)
                sahip = None

                for j in range(i - 1, max(-1, i - (4 if edilgen else 3)), -1):
                    s = taraf_coz(k[j])
                    if s and (s[1] == "eden" if edilgen else s[1] == "ilgi"):
                        sahip = s[0]
                    elif s and edilgen and s[1] == "yalin" and k[j + 1] == "tarafından":
                        sahip = s[0]
                    if s:
                        break

                # "bankanin kurallarina uyacagini": ilgi eki eylemin degil
                # aradaki adin sahibini gosterir.
                if sahip and not edilgen and j < i - 1 and re.search(
                    r"[ıiuü](?:n[ıiuüae]|nd[ae]n?)$", k[j + 1]
                ):
                    sahip = None

                kok, yer = _eylem_koku(k, i)

                if sahip and not YARDIMCI.fullmatch(kok[:3]):
                    eylem.append({
                        "taraf": sahip, "kip": "yan", "kok": kok,
                        "kelime": w, "cevre": _cevre(k, yer), "yer": i
                    })
                continue

            # --- yetkili / yukumlu / zorunda ---
            kip = next((a for a, d in AD_KIPI if d.fullmatch(w)), None)

            if kip:
                j = i - 1
                while j > 0 and not re.search(r"m[ae](?:y[ae]|kl[ae]|k)$", k[j]):
                    j -= 1
                    if i - j > 3:
                        j = -1
                        break

                if j < 1:
                    continue

                kok, yer = _eylem_koku(k, j)
                yan = i + 1 < len(k) and re.fullmatch(
                    r"olduğunu|olacağını|olduğu|bulunduğunu", k[i + 1]
                )

                if COGUL_2.fullmatch(w):
                    taraf = MUSTERI
                elif COGUL_1.fullmatch(w):
                    taraf = BANKA
                else:
                    taraf = _ozne(k, j, False, ilgi=bool(yan))

                eylem.append({
                    "taraf": taraf, "kip": kip, "kok": kok, "kelime": w,
                    "cevre": _cevre(k, yer), "yer": i
                })
                yuklemler.append((i, kok))
                continue

            # --- cekimli eylem ---
            kip = next((a for a, d in KIP if d.fullmatch(w)), None)

            if kip is None and KESIN.fullmatch(w) and (
                i + 1 == len(k) or k[i + 1] in ",:"
                or k[i + 1] in ("ve", "veya", "ancak")
            ):
                kip = "kesin"

            if kip is None and not COGUL_2.fullmatch(w):
                continue

            kip = kip or ("kosul" if re.search(r"s[ae]n[ıi]z$", w) else "kesin")
            kok, yer = _eylem_koku(k, i)

            beyan = BEYAN.match(k[max(0, i - 1)])

            if KISISIZ.match(w):
                taraf = None
            elif TEKIL_1.fullmatch(w):
                taraf = MUSTERI
            elif COGUL_1.fullmatch(w):
                taraf = None if beyan else BANKA
            elif COGUL_2.fullmatch(w):
                taraf = MUSTERI
            elif beyan:
                # Ana yuklem yan cumlelerden sonra gelir: ilk yalin ozne.
                taraf = _ilk_ozne(k, i)
            else:
                taraf = _ozne(k, i, edilgen_mi(w))

            eylem.append({
                "taraf": taraf, "kip": kip, "kok": kok, "kelime": w,
                "cevre": _cevre(k, yer), "yer": i
            })
            yuklemler.append((i, kok))

        # --- yonelme / ayrilma: en yakin sonraki yuklem ---
        for i, w in enumerate(k):
            t = taraf_coz(w)

            if t and t[1] in ("yonelme", "ayrilma"):
                hedef = next((r for j, r in yuklemler if j > i), None)
                izleyen = frozenset(
                    kok_bul(x) for x in k[i + 1:i + 5]
                    if len(x) > 2 and taraf_coz(x) is None
                )
                yon.append({
                    "kok": hedef, "durum": t[1], "taraf": t[0],
                    "izleyen": izleyen
                })

    return {"eylem": eylem, "iyelik": iyelik, "yon": yon}


def _ortus(a, b):
    if not a or not b:
        return 0.0
    ortak = sum(any(kok_esit(x, y) for y in b) for x in a)
    return ortak / min(len(a), len(b))


def _kisa(r):
    return {x: r[x] for x in ("taraf", "kip", "kok", "kelime") if x in r}


def taraf_kip_kontrolu(kaynak, tahmin):
    K, T = kayitlari_cikar(kaynak), kayitlari_cikar(tahmin)
    uyari, eslesen, taraf_eslesen = [], 0, 0

    for t in T["eylem"]:
        adaylar = sorted((
            (_ortus(s["cevre"], t["cevre"]), n)
            for n, s in enumerate(K["eylem"])
            if kok_esit(s["kok"], t["kok"])
        ), reverse=True)
        adaylar = [(o, K["eylem"][n]) for o, n in adaylar if o >= BAGLAM_ESIGI]

        if not adaylar:
            continue

        eslesen += 1
        en_iyi = adaylar[0][0]
        yakin = [s for o, s in adaylar if o >= en_iyi - 0.15]
        bilinen = {s["taraf"] for s in yakin if s["taraf"]}

        if t["taraf"] and bilinen:
            taraf_eslesen += 1

            if t["taraf"] not in bilinen:
                # Eylemi kaynakta iki taraf da yapiyorsa eslesme belirsizdir.
                hepsi = {s["taraf"] for s in K["eylem"]
                         if kok_esit(s["kok"], t["kok"])
                         and (s["kip"] != "yan" or t["kip"] == "yan")}
                yan = "yan" in (t["kip"], yakin[0]["kip"])
                belirsiz = t["taraf"] in hepsi or (yan and en_iyi < 0.5)

                uyari.append({
                    "tur": "taraf_degisti",
                    "onem": "orta" if belirsiz else "yuksek",
                    "kaynak": _kisa(yakin[0]), "tahmin": _kisa(t)
                })
                continue

        kipler = {s["kip"] for s in yakin} - {"yan", "kosul"}

        if t["kip"] in ("yan", "kosul") or not kipler or t["kip"] in kipler:
            continue

        cift = (sorted(kipler)[0], t["kip"])
        guclu = {"yetki", "zorunluluk"} == set(cift)

        # yasak <-> digerleri olumsuzluk kontrolunun konusudur.
        if "yasak" in cift:
            continue

        uyari.append({
            "tur": "kip_degisti",
            "onem": "yuksek" if guclu else "orta",
            "kaynak": _kisa(yakin[0]), "tahmin": _kisa(t)
        })

    for isim in sorted({r["isim"] for r in T["iyelik"]}):
        s = {r["sahip"] for r in K["iyelik"] if r["isim"] == isim}
        p = {r["sahip"] for r in T["iyelik"] if r["isim"] == isim}

        if s and p - s:
            uyari.append({
                "tur": "iyelik_degisti", "onem": "yuksek",
                "kaynak": {"isim": isim, "sahip": sorted(s)},
                "tahmin": {"isim": isim, "sahip": sorted(p)}
            })

    for t in T["yon"]:
        # Ayni fiil ya da izleyen en az iki ortak kelime: ayni islem.
        benzer = []

        for s in K["yon"]:
            if s["durum"] != t["durum"]:
                continue
            ortak = sum(any(kok_esit(x, y) for y in s["izleyen"])
                        for x in t["izleyen"])
            ayni_fiil = bool(
                s["kok"] and t["kok"] and kok_esit(s["kok"], t["kok"])
            )
            if ortak >= 2 or (ayni_fiil and ortak):
                benzer.append((ortak + ayni_fiil, s["taraf"]))

        if benzer and t["taraf"] not in {x for _, x in benzer}:
            uyari.append({
                "tur": "yon_degisti",
                "onem": "yuksek" if max(benzer)[0] >= 2 else "orta",
                "kaynak": {"durum": t["durum"], "taraf": max(benzer)[1]},
                "tahmin": {"durum": t["durum"], "taraf": t["taraf"],
                           "kok": t["kok"]}
            })

    if any(u["onem"] == "yuksek" for u in uyari):
        durum = UYUMSUZ
    elif uyari or not taraf_eslesen:
        durum = BELIRSIZ
    else:
        durum = UYUMLU

    return {
        "durum": durum,
        "uyarilar": uyari,
        "kapsam": {
            "kaynak_eylem": len(K["eylem"]),
            "kaynak_tarafli": sum(bool(r["taraf"]) for r in K["eylem"]),
            "tahmin_eylem": len(T["eylem"]),
            "eslesen": eslesen,
            "taraf_eslesen": taraf_eslesen
        }
    }
