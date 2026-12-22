
import re
import json
import unicodedata

from collections import defaultdict
from functools import lru_cache

from sayi_normalizasyonu import (
    metni_hazirla,
    normalize_metin,
    tr_lower
)

from hukuki_kontrol import hukuki_ogeleri_cikar


KATEGORILER = (
    "islem",
    "kosul",
    "sure",
    "tutar_oran",
    "yukumluluk",
    "hak_yetki",
    "kisitlama_yasak",
    "sonuc"
)


KATEGORI_ADLARI = {
    "islem": "Islem",
    "kosul": "Kosul",
    "sure": "Sure",
    "tutar_oran": "Tutar / Oran",
    "yukumluluk": "Yukumluluk",
    "hak_yetki": "Hak / Yetki",
    "kisitlama_yasak": "Kisitlama / Yasak",
    "sonuc": "Sonuc"
}


# ---------------------------------------------------------------
# Baslik ipuclari. Desenler normalize edilmis metinde aranir.
# ---------------------------------------------------------------

# Kelime sonu denetlenir: "ayrica", "ayni", "aykiri", "guncel"
# gibi kelimeler sure sayilmaz.

SURE_DESENI = (
    r"\b(?:"
    r"iş gün\w*|takvim gün\w*|gün(?!c|eş|ah|dem)\w*|hafta\w*|"
    r"ay|ay(?:ı|ın|ında|ından|ının|ına|lık\w*|lığ\w*|lar\w*|da|dan|a|dır)|"
    r"yıl(?!dız|dırım|maz)\w*|saat\w*|dakika\w*|saniye\w*|"
    r"vade(?!siz|li\b)\w*|süre(?:si|sin\w*|ler\w*|yle|ye|den|li|dir)?|"
    r"tarih\w*|dönem\w*|zaman(?:ında|a|dan|lar\w*)?|anında|anına|"
    r"anından|ana|anda|sırasında|esnasında|aşamasında|"
    r"derhal|hemen|ivedi\w*|gecikmeden|gecikmeksizin|"
    r"itibaren|kadar|önce\w*|sonra\w*|müteakip\w*|birlikte|"
    r"\w+[dt][ıiuü]ğ\w*[nz]d[ae]|\w+[ae]r \w+m[ae]z"
    r")\b"
)

# Yalnizca bir zaman olcusu veya tarih bildiren kesin ifadeler.

KESIN_SURE_DESENI = (
    r"\d+\s*(?:iş gün|takvim gün|gün|hafta|ay(?!r|n)|yıl|saat)\w*|"
    r"\ben geç\b|\bderhal\b|\bgecikmeden\b"
)

TUTAR_DESENI = (
    r"[%‰]\s*\d|\b(?:tl|usd|eur|dolar\w*|euro\w*|kuruş\w*|lira\w*|"
    r"tutar\w*|miktar\w*|oran\w*|ücret\w*|faiz\w*|komisyon\w*|"
    r"masraf\w*|vergi\w*|bsmv|kkdf|harç\w*|harc\w*|prim\w*|"
    r"bedel\w*|maliyet\w*|fiyat\w*|kur|kuru(?:n\w*|yla|dur)?|kurla\w*|kurdur|"
    r"limit\w*|bakiye\w*|indirim\w*|puan\w*|mil|miller\w*|"
    r"nispet\w*|getiri\w*|ödeme\w*|değer\w*)\b"
)

# Para veya oran oldugu acik ifadeler.

KESIN_TUTAR_DESENI = (
    r"[%‰]\s*\d|\b(?:tl|usd|eur|ücret\w*|faiz\w*|komisyon\w*|"
    r"masraf\w*|vergi\w*|oranı\w*|oranlar\w*)\b"
)

KOSUL_DESENI = (
    r"\b(?:eğer|şayet|halinde|hâlinde|hallerde|hallerinde|durumunda|"
    r"durumlarda|durumlarında|koşuluyla|şartıyla|takdirde|"
    r"kaydıyla|sürece|ise)\b|"
    r"\b\w+(?:[aeıiuü]r|z|d[ıiuü]|t[ıiuü]|m[ıiuü]ş|yor|var|yok|değil|"
    r"acak|ecek)y?s[ae](?:n[ıi]z|k|lar|ler|n)?\b"
)

SONUC_DESENI = (
    r"\b(?:sonuç|sonucunda|böylece|dolayısıyla|kapanır|sona erer|"
    r"iptal edilir|iade edilir|uygulanır|ödenir|tahsil edilir|"
    r"geçersiz|feshedilir)"
)

HAK_DESENI = (
    r"\b\w+[ae]bil(?:ir|ecek|eceğ|iyor)\w*|\bhakk(?:ı|ına|ını)\b"
    r".{0,40}\b(?:vardır|sahip\w*|saklı\w*|mevcut\w*|bulun\w*)|"
    r"\byetki(?:lidir|si|sine|lendir\w*)\b|\bserbest\w*|"
    r"\bizin ver\w*|\bmümkün(?:dür)?\b(?! değil)"
)

YUKUMLULUK_DESENI = (
    r"\b\w+m[ae]l[ıi](?:d[ıi]r|y[ıi]z|s[ıi]n[ıi]z)?\b|"
    r"\bzorunda\w*|\bzorunlu\w*|\byükümlü\w*|\bmecbur\w*|"
    r"\bgerek(?:ir|mektedir|li|lidir|ecektir)\b|\bsorumlu\w*|"
    r"\btaahhüt e\w*|\bkabul(?:,| ve)? (?:beyan|taahhüt|e[dt])\w*|"
    r"\bbeyan (?:ve |e)\w*|\baittir\b|\bözen göster\w*|\bşarttır\b"
)

YASAK_DESENI = (
    r"\b\w+m[ae]z(?:lar|ler)?\b|\b\w+m[ae]y[ae]c[ae][kğ]\w*|"
    r"\b\w+m[ae]m[ae]kted\w*|"
    r"\byasak\w*|\bmümkün değil\w*|\bsınırlı\w*|"
    r"\bhariç\w*|\bdışında\b|\byalnızca\b|\bsadece\b|"
    r"\bancak\b|\bdahilinde\b|\ben fazla\b|\bazami\b|"
    r"\byoktur\b|\bolmaksızın\b"
)

# Eylemi adlastiran yapilar: "yapilmasi", "iadesi", "kullanimi".

AD_EYLEM_DESENI = (
    r"(?:\w+m[ae](?:s[ıi]|l[ae]r[ıi])|\w*iadesi|\w*tahsili|\w*devri|"
    r"\w*tespiti|\w*feshi|\w*talebi|\w*teslimi|\w*ihlali|\w*tesisi|"
    r"\w+[ıiuü]m[ıiuü]|\w+[ıiuü]ş[ıiuü])$"
)


@lru_cache(maxsize=2048)
def hazirla(metin):
    """Ayni metin tekrar tekrar cozumlenmez. Sonuc salt okunurdur."""

    return metni_hazirla(metin)


@lru_cache(maxsize=2048)
def temizle(metin):

    metin = unicodedata.normalize(
        "NFC", metin
    )

    metin = normalize_metin(metin)

    metin = re.sub(
        r"\s+", " ", metin
    ).strip()

    return metin


def json_ayristir(veri):

    if isinstance(veri, dict):
        return veri

    if not isinstance(veri, str):
        raise ValueError(
            "Girdi JSON metni veya sozluk olmali."
        )

    veri = veri.strip()

    try:
        sonuc = json.loads(veri)

    except json.JSONDecodeError:

        baslangic = veri.find("{")
        bitis = veri.rfind("}")

        if baslangic == -1 or bitis <= baslangic:
            raise ValueError(
                "Gecerli JSON bulunamadi."
            )

        sonuc = json.loads(
            veri[baslangic:bitis + 1]
        )

    if not isinstance(sonuc, dict):
        raise ValueError(
            "JSON nesnesi bekleniyor."
        )

    return sonuc


def yapi_kontrolu(veri):

    hatalar = []
    uyarilar = []

    temiz_kritik = {
        k: [] for k in KATEGORILER
    }

    try:
        veri = json_ayristir(veri)

    except (ValueError, TypeError) as hata:

        return {
            "basarili": False,
            "hatalar": [str(hata)],
            "uyarilar": [],
            "kritik_bilgiler": temiz_kritik,
            "sadelestirilmis_metin": ""
        }

    sade = veri.get(
        "sadelestirilmis_metin", ""
    )

    if not isinstance(sade, str) or not sade.strip():

        hatalar.append(
            "Sadelestirilmis metin bos veya gecersiz."
        )

        sade = ""

    kritik = veri.get("kritik_bilgiler")

    if not isinstance(kritik, dict):

        hatalar.append(
            "kritik_bilgiler sozluk olmali."
        )

        kritik = {}

    for kategori, deger in kritik.items():

        if kategori not in KATEGORILER:

            hatalar.append(
                f"Bilinmeyen kategori: {kategori}"
            )

            continue

        if not isinstance(deger, list):

            hatalar.append(
                f"{kategori}: Liste bekleniyor."
            )

            continue

        for bilgi in deger:

            if not isinstance(bilgi, str):

                hatalar.append(
                    f"{kategori}: Metin olmayan bilgi."
                )

                continue

            bilgi = bilgi.strip()

            if not bilgi:

                uyarilar.append(
                    f"{kategori}: Bos bilgi."
                )

                continue

            temiz_kritik[kategori].append(bilgi)

    if not any(temiz_kritik.values()):

        uyarilar.append(
            "Hic kritik bilgi cikarilmamis."
        )

    return {
        "basarili": not hatalar,
        "hatalar": hatalar,
        "uyarilar": uyarilar,
        "kritik_bilgiler": temiz_kritik,
        "sadelestirilmis_metin": sade
    }


@lru_cache(maxsize=2048)
def kategori_ipuclari(metin):
    """Metnin tasidigi baslik ipuclarini verir."""

    norm = temizle(metin)

    hukuki = hukuki_ogeleri_cikar(metin)

    bulunan = set()

    for kategori, desen in (
        ("sure", SURE_DESENI),
        ("tutar_oran", TUTAR_DESENI),
        ("kosul", KOSUL_DESENI),
        ("sonuc", SONUC_DESENI),
        ("hak_yetki", HAK_DESENI),
        ("yukumluluk", YUKUMLULUK_DESENI),
        ("kisitlama_yasak", YASAK_DESENI)
    ):

        if re.search(desen, norm):
            bulunan.add(kategori)

    if "gerekce_zorunlulugu" in hukuki or "ceza_odeme" in hukuki:
        bulunan.add("yukumluluk")

    if "ucret_muafiyeti" in hukuki:
        bulunan.add("kisitlama_yasak")

    if ad_eylem_mi(metin):
        bulunan.add("islem")

    return frozenset(bulunan)


def son_kelime(metin):

    norm = re.sub(r"\([^()]*\)", " ", temizle(metin))
    norm = re.sub(r"\bvb\b\.?", " ", norm)

    kelimeler = re.findall(r"[^\W\d]+", norm)

    return kelimeler[-1] if kelimeler else ""


def ad_eylem_mi(metin):
    """Bilgi adlasmis bir eylemle mi bitiyor?"""

    return bool(re.fullmatch(AD_EYLEM_DESENI, son_kelime(metin)))


def acik_kip(metin):
    """Yuklemin tasidigi acik hak, yukumluluk veya yasak isareti."""

    son = son_kelime(metin)

    if re.search(r"[ae]m[ae]z(?:lar|ler)?$", son):
        return "kisitlama_yasak"

    if re.search(r"[ae]bilir(?:ler|siniz)?$", son):
        return "hak_yetki"

    if re.search(
        r"(?:m[ae]l[ıi](?:d[ıi]r)?|zorundadır|yükümlüdür)$", son
    ):
        return "yukumluluk"

    return None


def kategori_uyumu(kategori, bilgi):
    """Bilginin bicimi basliga uyuyor mu? (kaynaga bakilmaz)

    uyumlu: True, False (kesin celiski) veya None (belirsiz).
    """

    if kategori not in KATEGORILER:

        return {
            "uyumlu": False,
            "durum": "gecersiz_kategori",
            "onerilen_kategoriler": []
        }

    ipuclari = kategori_ipuclari(bilgi)
    oneriler = sorted(ipuclari)
    kip = acik_kip(bilgi)
    ad_eylem = ad_eylem_mi(bilgi)
    norm = temizle(bilgi)

    def sonuc(uyumlu, durum):
        return {
            "uyumlu": uyumlu,
            "durum": durum,
            "onerilen_kategoriler": oneriler
        }

    # Islem ve kosul basliklari adlasmis eylem tasir. Ikisinin
    # ayrimi bicimden degil, kaynaktaki rolden anlasilir.

    if kategori == "islem":

        # "odenmemesi", "yeterli olmasi" bir islemi degil,
        # gerceklesmemeyi veya bir durumu anlatir.

        if ad_eylem and re.search(
            r"m[ae]m[ae]s[ıi]$|^(?:olması|bulunması)$",
            son_kelime(bilgi)
        ):
            return sonuc(None, "islem_degil_durum")

        # Veri yapisinda islemler edilgen adlandirilir
        # ("odenmesi"); "musterinin odemesi" cogunlukla kosuldur.

        if ad_eylem and re.search(
            r"(?<![ln])m[ae]s[ıi]$", son_kelime(bilgi)
        ):
            return sonuc(None, "etken_eylem_kosul_olabilir")

        if ad_eylem:
            return sonuc(True, "uyumlu")

        if kip:
            return sonuc(False, "kategori_suphesi")

        return sonuc(None, "eylem_adi_degil")

    if kategori == "kosul":

        if ad_eylem or "kosul" in ipuclari and not kip:
            return sonuc(True, "uyumlu")

        if kip:
            return sonuc(False, "kategori_suphesi")

        return sonuc(None, "kosul_bicimi_yok")

    if kategori == "sonuc":

        if ad_eylem:
            return sonuc(None, "yuklem_yok")

        if kip:
            return sonuc(None, "baska_baslik_isareti")

        return sonuc(True, "uyumlu")

    if kategori == "sure":

        if "sure" in ipuclari:
            return sonuc(True, "uyumlu")

        if re.search(KESIN_TUTAR_DESENI, norm):
            return sonuc(False, "kategori_suphesi")

        return sonuc(None, "zaman_ifadesi_yok")

    if kategori == "tutar_oran":

        if "tutar_oran" in ipuclari:
            return sonuc(True, "uyumlu")

        if "sure" in ipuclari:
            return sonuc(False, "kategori_suphesi")

        return sonuc(None, "tutar_ifadesi_yok")

    # Hak, yukumluluk ve kisitlama: yuklemdeki acik isaret
    # basligin tersini gosteriyorsa kesin celiski vardir.

    if ad_eylem:
        return sonuc(None, "yuklem_yok")

    if kip == kategori:
        return sonuc(True, "uyumlu")

    if kip and kategori not in ipuclari:
        return sonuc(False, "kategori_suphesi")

    if kip and kategori != "kisitlama_yasak":
        return sonuc(None, "baska_baslik_isareti")

    if kategori in ipuclari:
        return sonuc(True, "uyumlu")

    return sonuc(None, "yetersiz_ipucu")


# ---------------------------------------------------------------
# V2.4: Kritik bilginin kaynaktaki kaniti.
# ---------------------------------------------------------------

UYUMLU = "UYUMLU"
BELIRSIZ = "BELIRSIZ"
HATALI = "HATALI"

# Gecici gelistirme esikleri. Train kumesinde incelendi,
# bagimsiz veride kalibre edilmedi.

GUCLU_CUMLE_ESIGI = 0.60
GUCLU_METIN_ESIGI = 0.75
ZAYIF_METIN_ESIGI = 0.50

# Hukum tasiyan kaynak cumlesinin en az bu kadari kritik
# bilgilerde gecmiyorsa eksiklik suphesi olusur.

KAPSAMA_ESIGI = 0.50

# Cekimde kisa kalan veya es anlamlisi sadelestirmede sik
# kullanilan kelimeler ortak koke indirilir.

KOKLER = (
    (r"(?:bankamız|bizim|bizi|bize|bizce|biz|tarafımız)\w*", "banka"),
    (r"(?:siz|tarafınız)\w*", "müşteri"),
    (r"(?:ihbar|bildir|haber)\w*|bilgilendir\w*", "bildir"),
    (r"(?:fesih|fesh|sonlandır|sona)\w*", "feshet"),
    (r"(?:işletil|işletme\w|uygulan|uygula|tahakkuk)\w*", "uygula"),
    (r"(?:akded|akdet|imzala)\w*", "imzala"),
    (r"(?:cay|vazgeç)\w*", "cay"),
    (r"(?:temerrü|gecik)\w*", "gecik"),
    (r"(?:tadil|değiş)\w*", "değiş"),
    (r"(?:art[ıt]r|arttır|artış)\w*", "artır"),
    (r"(?:temdit|yenile)\w*", "yenile"),
    (r"(?:ilet|gönder|ulaştır)\w*", "ilet"),
    (r"(?:teslim|ver(?:il|me|ir|ecek|ebil|en|di))\w*", "ver"),
    (r"(?:ivedi|derhal|hemen|gecikmeden)\w*", "derhal"),
    (r"öde(?!v)\w*", "öde"),
    (r"(?:iste|tale[pb])\w*", "iste"),
    (r"işle(?:r|y|til|tme)\w*", "uygula"),
    (r"tahsil\w*", "al"),
    (r"ait\w*", "ait"),
    (r"uy(?:mal|maz|mak|maya|ar|ac)\w*", "uy"),
    (r"tanı(?!m)\w*", "tanı"),
    (r"kurul(?:m|d|a|u)\w*", "kur"),
    (r"gel(?:ir|ec|me|di|en|iyor)\w*", "gel"),
    (r"geç(?:er(?!l)|me|ec|ti|en|em|il)\w*", "geç"),
    (r"kal(?:ır|ma|ac|an|dı|ab)\w*", "kal"),
    (r"düş(?:er|me|ec|tü|en|ül)\w*", "düş"),
    (r"çek(?:il|me|er|ec|en|eb|ti|im)\w*", "çek"),
    (r"sun(?:ul|ma|ar|ac|an|ab|du)\w*", "sun"),
    (r"doğ(?:ma|ar|ac|an|du|ur)\w*", "doğ"),
    (r"seç(?:il|me|er|ec|en|eb|ti|im)\w*", "seç"),
    (r"aç(?:ıl|ma|ar|ac|an|ab|tı|ıyor)\w*", "aç"),
    (r"kapa\w*", "kapa"),
    (r"al(?:ın|ma|ır|ac|ab|an|dı)\w*", "al"),
    (r"(?:ed|et)(?:[eiıtm]\w*|)", "et"),
    (r"(?:yap|gerçekleş)\w*", "yap"),
    (r"ol(?:[mudasn]\w*|)", "ol"),
    (r"bulun\w*", "bulun"),
    (r"er(?:me|er|di|ec)\w*", "er")
)


ONEMSIZ = set(
    "ve veya ile için bir bu şu o da de ki gibi göre her tüm olan olarak "
    "ilgili söz konusu işbu ise en daha çok kendi tarafından üzerinden "
    "halinde hâlinde durumunda takdirde dahil içinde içerisinde kadar "
    "sonra önce itibaren üzere ya yahut ayrıca ancak hem ne ilişkin dair "
    "belirtilen yer vb sair bağlı kapsamında zorundadır gerekir "
    "gerekmektedir değildir vardır yoktur".split()
)

SERTLIK = str.maketrans("çptkğ", "cbdgg")

YARDIMCI_KOKLER = {
    k.translate(SERTLIK) for k in ("et", "yap", "ol", "bulun", "er")
}

YARDIMCI_KELIME = re.compile(r"(?:yok|var|değil)\w*")

KOSUL_ISARETI = re.compile(
    r"hal(?:inde|lerde|lerinde|de)|hâlinde|durum(?:unda|larda|larında|da)|"
    r"takdirde|koşuluyla|şartıyla|kaydıyla|kaydı|sürece|ise"
)

GENIS_KOSUL_ISARETI = re.compile(
    r"üzerine|sonucunda|nedeniyle|sebebiyle|dolayı|için|suretiyle|"
    r"ardından|sonra|önce|müteakip|itibaren|kadar|şart\w*|koşul\w*|"
    r"gerek\w*|zorunlu\w*|yeterli\w*|anda|beri"
)

KOSUL_EKI = re.compile(
    r"\w+(?:[aeıiuü]r|z|d[ıiuü]|t[ıiuü]|m[ıiuü]ş|yor|var|yok|değil|"
    r"acak|ecek)y?s[ae](?:n[ıi]z|k|lar|ler|n)?|varsa|yoksa|"
    r"\w+[dt][ıiuü]ğ\w*[nz]d[ae]|\w+[ıiuü]nc[ae]|\w+[dt][ıiuü]kç[ae]"
)

GENIS_KOSUL_EKI = re.compile(
    r"\w+m[ae]d[ae]n|\w+[ae]r[ae]k|\w+m[ae]ks[ıi]z[ıi]n"
)

OLUMSUZ = re.compile(
    r"\w+m[ae](?:z\w*|m[ae]\w*|y[ae]c\w*|y[ae]n\w*|yıp|yip|m[ıi]ş\w*|"
    r"d[ıi]ğ\w*|d[ıi]|d[ıi]r|ks[ıi]z[ıi]n|d[ıi]kç[ae]|yor\w*)|"
    r"değil\w*|yok(?:tur|sa|luğu\w*)?|\w*m[ıiuü]yor\w*"
)

# "odemeden once" adlasmis eylemdir; bunlar disindaki
# -madan/-meden olumsuzluk bildirir.

OLUMSUZ_ZARF = re.compile(r"(?!öde)\w+m[ae]d[ae]n")


@lru_cache(maxsize=16384)
def kok_bul(kelime):

    kelime = kelime.split("'")[0]

    # "faizdir" -> "faiz"; "edilmistir" gibi eylemlere dokunulmaz.

    kelime = re.sub(
        r"(?<=\w{3})(?<!m[ıiuü]ş)(?<!l[ıi])(?<!c[ae]k)"
        r"(?:d[ıiuü]r|t[ıiuü]r)$",
        "", kelime
    ) or kelime

    for desen, kok in KOKLER:
        if re.fullmatch(desen, kelime):
            return kok.translate(SERTLIK)

    return kelime[:5].translate(SERTLIK)


@lru_cache(maxsize=65536)
def kok_esit(a, b):

    if a == b:
        return True

    kisa, uzun = sorted((a, b), key=len)

    return len(kisa) >= 4 and uzun.startswith(kisa)


def kelime_listesi(metin):
    return re.findall(r"[^\W\d]+(?:'[^\W\d]+)?", metin)


def kisi_ekleri(kelimeler):
    """"borcunuzu" musteriyi, "talep ederiz" bankayi gosterir."""

    kisiler = set()

    for kelime in kelimeler:

        if re.search(r"\w{2}(?:[ıiuü]?n[ıiuü]z)(?:[ıiuüadlnt]\w*)?$",
                     kelime):
            kisiler.add(kok_bul("müşteri"))

        if re.search(r"\w{2}(?:[ıiuüae]r[ıiuü]z|[ae]c[ae]ğ[ıi]z|"
                     r"[ıiuü]m[ıiuü]z(?:[ıiuüadlnt]\w*)?)$", kelime):
            kisiler.add(kok_bul("banka"))

    return kisiler


@lru_cache(maxsize=512)
def kaynagi_hazirla(kaynak):
    """Kaynagi cumlelere, kelimelere ve sayilara ayirir."""

    hazir = hazirla(kaynak)

    govde = normalize_metin(
        hazir["govde"].replace("\ue000", "")
    )

    cumleler = []

    for cumle in re.split(
        r"(?<!\d)[.!?;]|[.!?;](?!\d)|[\n•●]", govde
    ):

        kelimeler = kelime_listesi(cumle)

        if kelimeler:
            cumleler.append({
                "metin": cumle.strip(),
                "kelimeler": kelimeler,
                "kokler": [kok_bul(k) for k in kelimeler],
                "kisiler": kisi_ekleri(kelimeler)
            })

    return {
        "cumleler": cumleler,
        "ogeler": [o["oge"] for o in hazir["ogeler"]]
    }


def icerik_kokleri(kelimeler):

    return {
        kok_bul(k) for k in kelimeler
        if k not in ONEMSIZ and len(k) > 2
    } - YARDIMCI_KOKLER


def ortusme(aranan, kokler):

    if not aranan:
        return 0.0

    return sum(
        any(kok_esit(a, k) for k in kokler) for a in aranan
    ) / len(aranan)


def olumsuz_mu(kelime):

    return bool(
        OLUMSUZ.fullmatch(kelime) or OLUMSUZ_ZARF.fullmatch(kelime)
    )


def bas_eylem(kelimeler):
    """Bilginin ana eylemi: (kok, olumsuz, yardimcili).

    "tahsil edilmesi" icin kok "tahsil", "odenmesi" icin "ode".
    """

    kelimeler = [
        k for k in kelimeler
        if k not in ("halinde", "durumunda", "takdirde",
                     "zorundadır", "gerekir", "gerekmektedir", "vb")
    ]

    if not kelimeler:
        return None, False, False

    olumsuz = olumsuz_mu(kelimeler[-1])

    for kelime in reversed(kelimeler[-4:]):

        kok = kok_bul(kelime)

        if kok not in YARDIMCI_KOKLER and kelime not in ONEMSIZ:
            return kok, olumsuz, kelime != kelimeler[-1]

    return None, olumsuz, False


def eylemin_tarafi(kelimeler, bas, son):
    """Kaynakta eylemi yapan taraf acikca belliyse doner."""

    kelime = kelimeler[son]

    if re.search(
        r"(?:[ıiuü]r|[ae]r|[ae]c[ae]ğ)[ıiuü]z$", kelime
    ):
        return "banka"

    if re.search(r"(?:s[ıiuü]n[ıiuü]z|m[ae]n[ıi]z)$", kelime):
        return "müşteri"

    onceki = kelimeler[max(0, bas - 4):bas]

    for i, k in enumerate(onceki):

        if re.fullmatch(r"(?:tarafınızca|müşteri'?c?e?)", k) and (
            k != "müşteri" or "tarafından" in onceki[i + 1:i + 2]
        ):
            return "müşteri"

        if re.fullmatch(
            r"(?:tarafımızca|bankamızca|bankaca|banka'ca)", k
        ) or (
            re.fullmatch(r"bankamız|banka|bizim", k)
            and onceki[i + 1:i + 2]
            and onceki[i + 1].startswith("tarafı")
        ):
            return "banka"

    return None


def eylem_yerleri(cumle, kok, yardimcili, aranan):
    """Ana eylemin cumledeki her gecisi icin rol, kutup ve taraf.

    yardimcili: bilgide eylem "tahsil edilmesi" gibi ad ve
    yardimci eylemden olusuyor.
    """

    kelimeler = cumle["kelimeler"]
    yerler = []

    for i, aday in enumerate(cumle["kokler"]):

        if not kok_esit(aday, kok):
            continue

        # "tahsil" gibi adlarda cekimi ve olumsuzlugu yardimci
        # eylem tasir: "tahsil edilmez", "mil yoksa".

        son = i
        yardimci = False

        for j in range(i + 1, min(i + 5, len(kelimeler))):
            if (
                cumle["kokler"][j] in YARDIMCI_KOKLER
                or YARDIMCI_KELIME.fullmatch(kelimeler[j])
            ):
                son = j
                yardimci = True
                break

        # Sonraki uzak yardimci eylem, kendi basina eylem olan
        # kelimeye ait degildir.

        if yardimci and son > i + 2 and not yardimcili:
            son, yardimci = i, False

        kelime = kelimeler[son]
        sonraki = kelimeler[son + 1:son + 26]

        adlasmis = bool(re.search(
            r"(?:m[ae](?:s|n|m|k|l)\w*|[ıiuü]m\w*|[ıiuü]ş\w*|i|ı)$",
            kelime
        ))

        kosul = bool(KOSUL_EKI.fullmatch(kelime))
        genis = kosul or bool(GENIS_KOSUL_EKI.fullmatch(kelime))

        # "yapilmasi, odenmesi veya ... halinde" siralamasinda
        # isaret daha uzakta olabilir.

        pencere = sonraki if adlasmis else sonraki[:2]

        for k in pencere:

            if KOSUL_ISARETI.fullmatch(k) or (
                adlasmis and KOSUL_EKI.fullmatch(k)
            ):
                kosul = genis = True
                break

            if GENIS_KOSUL_ISARETI.fullmatch(k):
                genis = True

            if re.search(r"(?:[ıiuüae]r|maz|mez|t[ıi]r|d[ıi]r)$", k):
                break

        yerler.append({
            "yakinlik": ortusme(
                aranan, cumle["kokler"][max(0, i - 8):son + 3]
            ),
            "kosul": kosul,
            "genis_kosul": genis,
            "olumsuz": (
                None if yardimcili and not yardimci
                else olumsuz_mu(kelime)
            ),
            "taraf": eylemin_tarafi(kelimeler, i, son)
        })

    return yerler


def cumle_ozneleri(cumleler):
    """Cumlede yalin halde gecen taraflar.

    "musteri iletisim merkezi", "banka tarafindan" gibi yapilar
    ozne sayilmaz.
    """

    ozneler = set()

    for cumle in cumleler:

        for m in re.finditer(
            r"\b(banka|bankamız|müşteri)\b(?!')(,?)\s*(\w*)",
            cumle["metin"]
        ):

            if not m.group(2) and re.match(
                r"(?:iletişim|hizmet|nezdinde|tarafın|kart|şube|ile|"
                r"ve|veya|hesap|hesab|adına|bilgi|internet|mobil)",
                m.group(3)
            ):
                continue

            ozneler.add(
                "müşteri" if m.group(1) == "müşteri" else "banka"
            )

    return ozneler


def kanit_bul(kaynak, bilgi):
    """Bilginin kaynaktaki dayanagini arar.

    kaynak: kaynagi_hazirla() ciktisi.
    """

    hazir = hazirla(bilgi)

    kelimeler = kelime_listesi(normalize_metin(
        hazir["govde"].replace("\ue000", "")
    ))

    aranan = icerik_kokleri(kelimeler)
    cumleler = kaynak["cumleler"]

    puanlar = [
        ortusme(aranan, c["kisiler"].union(c["kokler"]))
        for c in cumleler
    ]

    butun = ortusme(
        aranan,
        {k for c in cumleler for k in c["kisiler"].union(c["kokler"])}
    )

    en_iyi = max(puanlar, default=0.0)

    secilen = [
        c for c, p in zip(cumleler, puanlar)
        if p and p >= en_iyi - 0.15
    ]

    kok, olumsuz, yardimcili = bas_eylem(kelimeler)

    yerler = [
        y for c in secilen
        for y in eylem_yerleri(c, kok, yardimcili, aranan)
    ] if kok else []

    # Ayni eylem baska bir hukumde de gecebilir. Yalnizca bilginin
    # diger kelimelerine en yakin gecisler dikkate alinir.

    if yerler:
        en_yakin = max(y["yakinlik"] for y in yerler)
        yerler = [
            y for y in yerler if y["yakinlik"] >= en_yakin - 0.05
        ]

    if (
        en_iyi >= GUCLU_CUMLE_ESIGI
        and butun >= GUCLU_METIN_ESIGI
    ):
        guc = "guclu"

    elif butun >= ZAYIF_METIN_ESIGI:
        guc = "zayif"

    else:
        guc = "yok"

    ogeler = [o["oge"] for o in hazir["ogeler"]]

    return {
        "guc": guc,
        "cumle_ortusmesi": round(en_iyi, 3),
        "metin_ortusmesi": round(butun, 3),
        "cumleler": [c["metin"] for c in secilen[:2]],
        "eylem": kok,
        "eylem_bulundu": bool(yerler),
        "kosul_rolu": any(y["genis_kosul"] for y in yerler),
        "kesin_kosul_rolu": any(y["kosul"] for y in yerler),
        "ana_rol": any(not y["genis_kosul"] for y in yerler),
        "kutup_uyumlu": (
            not yerler
            or any(
                y["olumsuz"] == olumsuz
                or y["olumsuz"] is None and not olumsuz
                for y in yerler
            )
        ),
        "taraflar": sorted(
            {y["taraf"] for y in yerler if y["taraf"]}
            or cumle_ozneleri(secilen)
        ),
        "sayilar": ogeler
    }


def baslik_kaniti(kategori, bilgi, kanit):
    """Basligin gerektirdigi rol kaynakta gorunuyor mu?"""

    metin = " ; ".join(kanit["cumleler"])

    if kategori == "islem":
        if kanit["ana_rol"] and kanit["kosul_rolu"]:
            return False, "eylemin_rolu_belirsiz"
        return kanit["ana_rol"], "yalnizca_kosul_olarak_geciyor"

    if kategori == "kosul":
        return (
            kanit["kosul_rolu"] and not kanit["ana_rol"]
        ), "kaynakta_kosul_rolu_yok"

    if kategori == "sonuc":
        return kanit["ana_rol"], "yalnizca_kosul_olarak_geciyor"

    desen = {
        "hak_yetki": HAK_DESENI,
        "yukumluluk": YUKUMLULUK_DESENI + r"|\b\w+[ae]c[ae][kğ]\w*",
        "kisitlama_yasak": YASAK_DESENI,
        "sure": SURE_DESENI,
        "tutar_oran": TUTAR_DESENI
    }[kategori]

    return bool(re.search(desen, metin)), "kaynakta_baslik_isareti_yok"


def bilgi_degerlendir(kaynak, kategori, bilgi):
    """Tek bir kritik bilgi icin UYUMLU / BELIRSIZ / HATALI karari.

    HATALI yalnizca kesin celiskide verilir. Kanit yetersizse
    bilgi dogru veya yanlis sayilmaz, BELIRSIZ kalir.
    """

    uyum = kategori_uyumu(kategori, bilgi)
    kanit = kanit_bul(kaynak, bilgi)

    hatalar = []
    belirsizlikler = []

    if uyum["uyumlu"] is False:
        hatalar.append(uyum["durum"])

    elif uyum["uyumlu"] is None:
        belirsizlikler.append(uyum["durum"])

    kaynak_sayilar = set(kaynak["ogeler"])

    for oge in kanit["sayilar"]:

        if oge in kaynak_sayilar:
            continue

        # "iki getiri" gibi yaziyla eklenen birimsiz sayi kesin hata
        # degildir. "8.300 TL ve alti" ifadesindeki "alti" da
        # sayisal modulde 6 olarak okunabilir.

        if not oge[1] and not re.search(
            rf"(?<!\d){re.escape(oge[0])}(?!\d)", bilgi
        ):
            belirsizlikler.append("yaziyla_eklenen_sayi")
            continue

        ayni_deger = {o for o in kaynak_sayilar if o[0] == oge[0]}

        if ayni_deger and not oge[1]:
            belirsizlikler.append("sayinin_birimi_belirsiz")

        else:
            hatalar.append("kaynakta_olmayan_sayi")

    if kanit["guc"] == "yok":
        belirsizlikler.append("kaynakta_kanit_yok")

    elif kanit["guc"] == "zayif":
        belirsizlikler.append("kaynakta_zayif_kanit")

    if kategori in KATEGORILER and kanit["guc"] != "yok":

        if not kanit["eylem_bulundu"]:
            belirsizlikler.append("eylem_kaynakta_bulunamadi")

        elif not kanit["kutup_uyumlu"]:
            belirsizlikler.append("olumluluk_farki")

        # Hak veya yukumlulugun sahibi kaynaktaki eylemin acik
        # tarafindan farkliysa karar verilmez.

        sahip = re.match(r"(müşteri|banka)\b(?!')", temizle(bilgi))

        if (
            kategori in ("hak_yetki", "yukumluluk")
            and sahip
            and kanit["taraflar"]
            and sahip.group(1) not in kanit["taraflar"]
        ):
            belirsizlikler.append("taraf_farkli_olabilir")

        rol, neden = baslik_kaniti(kategori, bilgi, kanit)

        if not rol and kanit["eylem_bulundu"]:
            belirsizlikler.append(neden)

    if hatalar:
        karar = HATALI

    elif belirsizlikler:
        karar = BELIRSIZ

    else:
        karar = UYUMLU

    return {
        "karar": karar,
        "nedenler": list(dict.fromkeys(hatalar + belirsizlikler)),
        "kategori_uyumu": uyum,
        "kanit": kanit
    }


def tekrar_kontrolu(kritik):

    ayni_kategori = []
    farkli_kategori = []

    kayitlar = defaultdict(set)

    for kategori, bilgiler in kritik.items():

        gorulen = set()

        for bilgi in bilgiler:

            norm = temizle(bilgi)

            norm = re.sub(
                r"[.!?;]+$", "", norm
            ).strip()

            if norm in gorulen:

                ayni_kategori.append({
                    "kategori": kategori,
                    "bilgi": bilgi
                })

            gorulen.add(norm)

            kayitlar[norm].add(kategori)

    for bilgi, kategoriler in kayitlar.items():

        if len(kategoriler) > 1:

            farkli_kategori.append({
                "bilgi": bilgi,
                "kategoriler": sorted(kategoriler)
            })

    return {
        "ayni_kategori": ayni_kategori,
        "farkli_kategori": farkli_kategori
    }


def kaynak_sayi_kontrolu(kaynak, bilgi):

    kaynak_sayilar = {
        o["oge"] for o in hazirla(kaynak)["ogeler"]
    }

    bilgi_sayilar = {
        o["oge"] for o in hazirla(bilgi)["ogeler"]
    }

    yeni_sayilar = (
        bilgi_sayilar - kaynak_sayilar
    )

    return {
        "basarili": not yeni_sayilar,
        "yeni_sayilar": sorted(
            yeni_sayilar,
            key=str
        )
    }


EKSIK_ISARETLERI = (
    ("sure", KESIN_SURE_DESENI + r"|\bsüre(?:si|sin\w*|yle)\b|"
             r"\btarih\w*|\bvade(?:si|sin\w*|de|den)\b|\bitibaren\b"),
    ("tutar_oran", r"[%‰]\s*\d|\b(?:tl|usd|eur|ücret\w*|faiz\w*|"
                   r"oran\w*|komisyon\w*|masraf\w*|tutar\w*)\b"),
    ("kosul", KOSUL_DESENI),
    ("sonuc", SONUC_DESENI),
    ("hak_yetki", r"\b\w+[ae]bil(?:ir|ecek)\w*|\bhakk(?:ı|ına)\b"),
    ("yukumluluk", r"\b\w+m[ae]l[ıi](?:d[ıi]r|s[ıi]n[ıi]z)\b|"
                   r"\bzorunda\w*|\byükümlü(?:dür|sünüz)\b|"
                   r"\bsorumludur\b|\bgerek(?:ir|mektedir|lidir)\b|"
                   r"\btaahhüt e\w*"),
    ("kisitlama_yasak", r"\b\w+[ae]m[ae]z(?:lar|ler)?\b|"
                        r"\b\w+[ae]m[ae]y[ae]c[ae][kğ]\w*|"
                        r"\byasak\w*|\bmümkün değil\w*|"
                        r"\byalnızca\b|\bsadece\b|"
                        r"\bücret al[ıi]nma\w*|\bücretsiz\w*")
)


def eksikleri_bul(kaynak, kritik):
    """Kaynakta acikca bulunan, kritik bilgide karsiligi
    olmayan sayi ve hukumleri bulur.

    Eksiklik kesin hata degil, inceleme gerektiren suphedir.
    """

    bilgiler = [
        (k, b) for k, liste in kritik.items() for b in liste
    ]

    kokler = []
    sayilar = set()

    for _, bilgi in bilgiler:

        hazir = hazirla(bilgi)

        sayilar |= {o["oge"] for o in hazir["ogeler"]}

        kokler.append({
            kok_bul(k) for k in kelime_listesi(
                normalize_metin(hazir["govde"])
            )
        })

    butun_kokler = set().union(*kokler) if kokler else set()

    eksik_kategori = set()
    eksik_bilgi = []

    for birimler, kategori in (
        ({"gün", "iş günü", "takvim günü", "hafta", "ay", "yıl",
          "saat", "tarih", "yilsiz_tarih", "ay_adi"}, "sure"),
        ({"%", "‰", "tl", "usd", "eur", "kuruş"}, "tutar_oran")
    ):

        for oge in dict.fromkeys(kaynak["ogeler"]):

            if oge[1] in birimler and oge not in sayilar:

                eksik_bilgi.append({
                    "tur": "sayi",
                    "kategori": kategori,
                    "bilgi": " ".join(oge)
                })

    for cumle in kaynak["cumleler"]:

        # Baslik tamamen bossa ve kaynakta isareti varsa, bilgi
        # baska baslikta gecse bile suphe bildirilir.

        for kategori, desen in EKSIK_ISARETLERI:
            if not kritik.get(kategori) and re.search(
                desen, cumle["metin"]
            ):
                eksik_kategori.add(kategori)

        icerik = icerik_kokleri(cumle["kelimeler"])

        if (
            len(icerik) >= 3
            and ortusme(icerik, butun_kokler) < KAPSAMA_ESIGI
        ):
            eksik_bilgi.append({
                "tur": "hukum",
                "kategori": None,
                "bilgi": cumle["metin"][:200]
            })

    return sorted(eksik_kategori), eksik_bilgi


def kategori_kontrolu(
    kaynak,
    veri,
    nli_kullan=False
):

    yapi = yapi_kontrolu(veri)

    kritik = yapi["kritik_bilgiler"]

    kategori_supheleri = []
    belirsiz_bilgiler = []
    sayisal_supheler = []
    nli_supheleri = []
    bilgi_raporlari = []

    toplam = 0
    uyumlu = 0

    hazir_kaynak = kaynagi_hazirla(kaynak)

    eksik_kategori_supheleri, eksik_bilgi_supheleri = (
        eksikleri_bul(hazir_kaynak, kritik)
    )

    tekrarlar = tekrar_kontrolu(kritik)

    for kategori, bilgiler in kritik.items():

        for bilgi in bilgiler:

            toplam += 1

            degerlendirme = bilgi_degerlendir(
                hazir_kaynak, kategori, bilgi
            )

            uyum = degerlendirme["kategori_uyumu"]

            sayi = kaynak_sayi_kontrolu(
                kaynak, bilgi
            )

            rapor = {
                "kategori": kategori,
                "bilgi": bilgi,
                "karar": degerlendirme["karar"],
                "nedenler": degerlendirme["nedenler"],
                "kanit": degerlendirme["kanit"],
                "kategori_uyumu": uyum,
                "sayisal_kontrol": sayi
            }

            if degerlendirme["karar"] == UYUMLU:

                uyumlu += 1

            elif degerlendirme["karar"] == HATALI:

                kategori_supheleri.append({
                    "kategori": kategori,
                    "bilgi": bilgi,
                    "onerilen_kategoriler":
                        uyum["onerilen_kategoriler"],
                    "nedenler": degerlendirme["nedenler"]
                })

            else:

                belirsiz_bilgiler.append({
                    "kategori": kategori,
                    "bilgi": bilgi,
                    "neden": degerlendirme["nedenler"][0],
                    "nedenler": degerlendirme["nedenler"]
                })

            if not sayi["basarili"]:

                sayisal_supheler.append({
                    "kategori": kategori,
                    "bilgi": bilgi,
                    "yeni_sayilar":
                        sayi["yeni_sayilar"]
                })

            # NLI yalnizca ileri yonde uygulanir.
            # Tek bir kritik bilginin tum kaynak
            # metni kapsamasini beklemiyoruz.

            if nli_kullan:

                from anlamsal_kontrol import (
                    nli_tahmin
                )

                nli = nli_tahmin(
                    kaynak, bilgi
                )

                rapor["nli"] = nli

                if nli["durum"] != "tamamlandi":

                    nli_supheleri.append({
                        "kategori": kategori,
                        "bilgi": bilgi,
                        "neden": nli["durum"]
                    })

                else:

                    skorlar = nli["skorlar"]

                    if (
                        skorlar["contradiction"] >= 0.80
                        or skorlar["entailment"] < 0.80
                    ):

                        nli_supheleri.append({
                            "kategori": kategori,
                            "bilgi": bilgi,
                            "neden": "nli_inceleme",
                            "skorlar": skorlar
                        })

            # NLI suphesi UYUMLU karari belirsizlige dusurur.

            if (
                nli_kullan
                and rapor["karar"] == UYUMLU
                and nli_supheleri
                and nli_supheleri[-1]["bilgi"] == bilgi
                and nli_supheleri[-1]["kategori"] == kategori
            ):
                rapor["karar"] = BELIRSIZ
                rapor["nedenler"] = ["nli_inceleme"]
                uyumlu -= 1

            bilgi_raporlari.append(rapor)

    karar_sayilari = {
        d: sum(r["karar"] == d for r in bilgi_raporlari)
        for d in (UYUMLU, BELIRSIZ, HATALI)
    }

    if yapi["hatalar"] or karar_sayilari[HATALI]:
        karar = HATALI

    elif (
        karar_sayilari[BELIRSIZ]
        or not bilgi_raporlari
        or yapi["uyarilar"]
        or eksik_kategori_supheleri
        or eksik_bilgi_supheleri
        or tekrarlar["ayni_kategori"]
    ):
        karar = BELIRSIZ

    else:
        karar = UYUMLU

    insan_kontrolu = bool(
        yapi["hatalar"]
        or yapi["uyarilar"]
        or kategori_supheleri
        or belirsiz_bilgiler
        or sayisal_supheler
        or nli_supheleri
        or eksik_kategori_supheleri
        or eksik_bilgi_supheleri
        or tekrarlar["ayni_kategori"]
    )

    return {
        "karar": karar,
        "karar_sayilari": karar_sayilari,
        "basarili": not insan_kontrolu,
        "insan_kontrolu_gerekli": insan_kontrolu,
        "json_gecerli": yapi["basarili"],
        "hatalar": yapi["hatalar"],
        "uyarilar": yapi["uyarilar"],
        "toplam_bilgi": toplam,
        "uyumlu_bilgi": uyumlu,
        "kategori_uyum_orani": (
            uyumlu / toplam if toplam else 0.0
        ),
        "kategori_supheleri": kategori_supheleri,
        "belirsiz_bilgiler": belirsiz_bilgiler,
        "sayisal_supheler": sayisal_supheler,
        "nli_supheleri": nli_supheleri,
        "eksik_kategori_supheleri":
            eksik_kategori_supheleri,
        "eksik_bilgi_supheleri": eksik_bilgi_supheleri,
        "tekrarlar": tekrarlar,
        "kritik_bilgiler": kritik,
        "bilgi_raporlari": bilgi_raporlari,
        "nli_kullanildi": nli_kullan
    }
