import re
from dataclasses import dataclass, asdict

VERSION = "2.7.0"

KURALLAR = (
    ("lüzum olmaksızın", "gerek olmadan"),
    ("gerek bulunmaksızın", "gerek olmadan"),
    ("herhangi bir surette", "herhangi bir şekilde"),
    ("tadil edilmesi", "değiştirilmesi"),
    ("tadil edilen", "değiştirilen"),
    ("muvafakatine", "onayına"),
    ("muvafakatinin", "onayının"),
    ("muvafakatiyle", "onayıyla"),
    ("muvafakatini", "onayını"),
    ("muvafakati", "onayı"),
    ("muvafakat", "onay"),
    ("bilcümle", "tüm"),
    ("işbu", "bu"),
    ("sehven", "yanlışlıkla"),
    ("içerisinde", "içinde"),
    ("içerisindeki", "içindeki"),
    ("itibariyle", "itibarıyla"),
    ("suretiyle", "yoluyla"),
    ("hususunda", "konusunda"),
    ("hususlarda", "konularda"),
    ("hususlar", "konular"),
    ("mevzu bahis", "söz konusu"),
    ("mezkûr", "söz konusu"),
    ("müteakip", "sonrasında"),
    ("evvelinde", "öncesinde"),
    ("müteakiben", "ardından"),
    ("bilahare", "daha sonra"),
    ("azami", "en fazla"),
    ("asgari olarak", "en az"),
    ("mümkün bulunmaması", "mümkün olmaması"),
    ("yazılı olarak bildirimde bulunmak",
     "yazılı bildirim yapmak"),
)

KORUNAN_TERIMLER = (
    "rehin", "mahsup", "takas", "müteselsil",
    "akdi faiz", "temerrüt", "tebliğ", "rücu",
    "kefalet", "haciz", "hapis hakkı", "re'sen",
    "cayma hakkı", "istisna", "asgari ödeme",
    "müşterek", "muaccel", "teminat",
)

TR_ASCII = str.maketrans(
    "çğıöşüÇĞİÖŞÜI",
    "cgiosuCGIOSUI"
)

def normalize(metin):
    return metin.translate(TR_ASCII).lower()

def tr_upper(metin):
    return metin.translate(
        str.maketrans({"i": "İ", "ı": "I"})
    ).upper()

def harf_bicimi(eski, yeni):
    if eski.isupper():
        return tr_upper(yeni)
    if eski[:1].isupper():
        return tr_upper(yeni[:1]) + yeni[1:]
    return yeni

@dataclass
class Degisiklik:
    kaynak: str
    yeni: str
    kural: str

def sayilar(metin):
    return re.findall(
        r"\d+(?:[.,:/-]\d+)*",
        metin
    )

KORUNAN_ALAN = re.compile(
    r'https?://[^\s]+'
    r'|www\.\s*[^\s]+'
    r'|[\w.+-]+@[\w.-]+\.\w+'
    r'|"[^"\n]*"'
    r'|“[^”\n]*”'
    r'|‘[^’\n]*’'
    r'|\([^()]*\)',
    re.IGNORECASE
)

def korunan_araliklar(metin):
    return [
        (m.start(), m.end())
        for m in KORUNAN_ALAN.finditer(metin)
    ]

def geri_don(metin, neden):
    return {
        "metin": metin,
        "degisiklikler": [],
        "geri_donus": True,
        "neden": neden
    }

def sade_kural(metin):
    if not isinstance(metin, str):
        raise TypeError("Metin str olmali")

    sonuc = metin
    degisiklikler = []

    for eski, yeni in KURALLAR:
        normal = normalize(sonuc)

        pattern = re.compile(
            r"(?<!\w)"
            + re.escape(normalize(eski))
            + r"(?!\w)"
        )

        korunan = korunan_araliklar(sonuc)
        parcalar = []
        son = 0

        for match in pattern.finditer(normal):
            a, b = match.span()

            if any(
                a < y and b > x
                for x, y in korunan
            ):
                continue

            once = sonuc[a:b]
            sonra = harf_bicimi(once, yeni)

            if once == sonra:
                continue

            parcalar.append(sonuc[son:a])
            parcalar.append(sonra)
            son = b

            degisiklikler.append(
                Degisiklik(
                    kaynak=once,
                    yeni=sonra,
                    kural="sozluk_v27"
                )
            )

        parcalar.append(sonuc[son:])
        sonuc = "".join(parcalar)

    if sayilar(metin) != sayilar(sonuc):
        return geri_don(
            metin, "sayisal_bilgi_degisti"
        )

    for terim in KORUNAN_TERIMLER:
        t = normalize(terim)

        if (
            normalize(metin).count(t)
            != normalize(sonuc).count(t)
        ):
            return geri_don(
                metin, "hukuki_terim_degisti"
            )

    if (
        KORUNAN_ALAN.findall(metin)
        != KORUNAN_ALAN.findall(sonuc)
    ):
        return geri_don(
            metin, "korunan_alan_degisti"
        )

    return {
        "metin": sonuc,
        "degisiklikler": [
            asdict(d) for d in degisiklikler
        ],
        "geri_donus": False,
        "neden": None
    }
