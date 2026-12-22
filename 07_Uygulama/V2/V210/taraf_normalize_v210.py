"""V2.10 Deney A: ortuk banka anlatimini ("biz") ucuncu kisiye cevirir.

  "Ucreti hesabinizdan tahsil edebiliriz." -> "Banka ucreti hesabinizdan tahsil edebilir."

Yalnizca URETIM GIRDISIDIR. Dogrulama, kritik bilgi ve rapor her zaman orijinal
kaynagi kullanir. "Siz" anlatimi korunur. Baglam karari:
  - Metin musteri beyaniysa ("kabul ediyorum", "bankaniz") hic dokunulmaz.
  - Cumlede banka zaten ozneyse ozne eklenmez.
  - Cozumlenemeyen 1. cogul ek kalirsa veya guvenlik denetimi (sayi, olumsuzluk,
    kip, "siz" ekleri, taraf) bozulursa ORIJINAL metin dondurulur.
Kurallar train'deki kaliplarla yazildi.
"""
import re, sys
from collections import Counter
from pathlib import Path
_V2 = Path(__file__).resolve().parent.parent
for _p in (_V2, _V2 / "V29"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from sayi_normalizasyonu import sayisal_kontrol, tr_lower
from taraf_kip_v29 import UYUMSUZ, taraf_kip_kontrolu

VERSION = "2.10.0-deney"
U = "ıiuü"
MUSTERI_BEYANI = re.compile(r"\b(?:\w+[ıiuü]yorum|\w+(?:ed|bil)er[ıi]m|ederim|bankan[ıi]z\w*|\w+eceğim[ıi]?|\w+acağım[ıi]?|adıma|tarafıma)\b")
ORTAK = re.compile(r"\b(?:birlikte|karşılıklı|mutabık)\s+\w*[dt][ıiuü]ğ[ıiuü]m[ıiuü]z")

SOZLUK = [(r"\bbiz'?im\s+lehimize\b", "banka lehine"), (r"\bbiz'?im\s+taraf[ıi]m[ıi]z(?:dan|ca)\b", "banka tarafından")] + [
    (rf"\b{a}imiz{e}\b", a + h) for a, L in (
        ("müşteriler", (("", ""), ("in", "in"), ("e", "e"), ("i", "i"), ("den", "den"), ("de", "de"), ("ce", "ce"), ("le", "le"))),) for e, h in L] + [
    (r"\bmüşterimiz\b", "müşteri"), (r"\bmüşterimizin\b", "müşterinin"), (r"\bmüşterimize\b", "müşteriye")] + [(rf"\bbankam[ıi]z{e}\b(?!'\w)" if not e else rf"\bbankam[ıi]z'?{e}\b", h) for e, h in (
    ("", "banka"), ("[ıi]n", "bankanın"), ("a", "bankaya"), ("[ıi]", "bankayı"), ("dan", "bankadan"), ("da", "bankada"),
    ("daki", "bankadaki"), ("ca", "bankaca"), ("la", "bankayla"))] + [
    (r"\bbiz'?im\s+ile\b|\bbiz'?imle\b", "banka ile"), (r"\bbiz'?im\b", "bankanın"), (r"\bbiz'?e\b", "bankaya"), (r"\bbiz'?den\b", "bankadan"),
    (r"\bbiz'?i\b", "bankayı"), (r"\bbiz\b", "banka"),
    (r"\btaraf[ıi]m[ıi]z(?:dan|ca)\b", "banka tarafından"), (r"\btaraf[ıi]m[ıi]za\b", "bankaya"), (r"\btaraf[ıi]m[ıi]zla\b", "banka ile"),
    (r"\blehimize\b", "banka lehine"), (r"\baleyhimize\b", "banka aleyhine"), (r"\bnezdimizde\b", "banka nezdinde"), (r"\bnezdimizdeki\b", "banka nezdindeki")]
SOZLUK = [(re.compile(a, re.I), b) for a, b in SOZLUK]

# 1. cogul cekimli eylem -> 3. tekil
EYLEM = [(re.compile(a), b) for a, b in (
    (r"^(\w+[ae]b[ıi]lir)iz$", r"\1"), (r"^(\w+)eceğiz$", r"\1ecektir"), (r"^(\w+)acağız$", r"\1acaktır"),
    (r"^(\w+mekte)yiz$", r"\1dir"), (r"^(\w+makta)yız$", r"\1dır"), (r"^(\w+[ıiuü]yor)uz$", r"\1"),
    (r"^(\w+me)yiz$", r"\1z"), (r"^(\w+ma)yız$", r"\1z"), (r"^(\w+meli)yiz$", r"\1dir"), (r"^(\w+malı)yız$", r"\1dır"),
    (r"^(yetkili|değil)y?iz$", r"\1dir"), (r"^(sorumlu)yuz$", r"\1dur"), (r"^(yükümlü)yüz$", r"\1dür"),
    (r"^(\w{2,}[aeıiuü]r)[ıiuü]z$", r"\1"))]
EYLEM_DISI = {"kurumuz", "arız", "hariz"}
SIFAT = re.compile(r"^(\w+(?:[dt][ıiuü]|[ae]c[ae]))ğ([ıiuü])m[ıiuü]z(\w*)$")
ISIM = re.compile(r"^(\w*?(?:l[ae]r|hak|alaca|yetki|birliğ|merkez|ortaklığ|sorumluluğ|kanal|şube|müşteri|inisiyatif|insiyatif|kurum|politika|hizmet|site))([ıiuü]?)m([ıiuü])z(\w*)$")
ISIM2 = re.compile(r"^(hakk|alacağ|borc)([ıiuü])m([ıiuü])z(\w*)$")
KALAN = re.compile(r"\b(?!temiz|semiz|deniz|omuz|domuz)\w+(?:[ıiuü]m[ıiuü]z(?:[ıiuü]n?|[ae]|[dt][ae]n?|l[ae]|c[ae]|[dt][ae]ki\w*)?|[ae]b[ıi]liriz|[ae]c[ae]ğ[ıi]z|m[ae]kt[ae]y[ıi]z)\b")
CUMLE = re.compile(r"(?:\([^()]*\)|(?i:\b(?:örn|vb|vs|md|no|sn|bkz)\.)|(?<=\d)[.]|[.](?=\w)|[^.!?\n●•])*[.!?\n●•]*")
KOSUL_SON = re.compile(r"(?:\b(?:halinde|hâlinde|takdirde|durumunda|durumlarda|durumda|hallerde|hallerinde|kullandığınızda)(?:\s+ise)?\b|\b\w{3,}(?:[^\W\d_]s[ae]|s[ae]n[ıi]z)\b(?<!ise)(?<!yoksa))\s*,?\s*", re.I)
YUKLEM_2 = re.compile(r"\w+s[ıiuü]n[ıiuü]z$")
ARA_BIRLESIK = re.compile(r"^(?:ol|ed|et|bulun|k[ıi]l)")
TARAF_BANKA = re.compile(r"\bbanka\b(?!\s+(?:taraf|ile|nezd|leh|aleyh|kart|hesab|şube))")


def _bicim(eski, yeni):
    return yeni[:1].replace("i", "İ").upper() + yeni[1:] if eski[:1].isupper() else yeni


def _hal(s, unlu, ek):
    """Iyelik 1. cogul -> 3. kisi: sube-ler-imiz-de -> sube-ler-i-n-de"""
    son = s + unlu
    return son if not ek else son + ("n" + ek if ek[0] in "ıiuüaedtc" else "y" + ek)


def _isim(w):
    m = ISIM2.match(w) or ISIM.match(w)
    if not m:
        return None
    k, u1, u2, ek = m.groups()
    if not u1 and k[-1] in "aeıioöuü":      # musteri-miz -> musteri-si
        k, u1 = k + "s", u2
    return _hal(k, u1 or u2, ek)


def _cumle(c):
    deg = []

    def sozluk(m, yeni):
        deg.append((m.group(), yeni)); return _bicim(m.group(), yeni)

    for d, yeni in SOZLUK:
        c = d.sub(lambda m, y=yeni: sozluk(m, y), c)

    parca = re.split(r"(\w+)", c)              # tek indisler kelime
    # Cumlenin yuklemi 1. cogulsa ozne "banka" olacak; ayrica "bankanin" gerekmez.
    ozneli = any(tr_lower(w) not in EYLEM_DISI and any(d.match(tr_lower(w)) for d, _ in EYLEM) for w in parca[1::2])
    ozne_gerek, son2, i = None, None, 1

    while i < len(parca):
        w = parca[i]; k = tr_lower(w)

        if YUKLEM_2.match(k):
            son2 = i

        yeni = None
        if k not in EYLEM_DISI:
            for d, y in EYLEM:
                if d.match(k):
                    yeni = d.sub(y, k); break

        if yeni:
            deg.append((w, yeni)); parca[i] = _bicim(w, yeni)
            if ozne_gerek is None:
                ozne_gerek = (i, son2)
        else:
            s = SIFAT.match(k)
            n = None if s else _isim(k)
            if s:
                govde, u, ek = s.groups(); y = _hal(govde + "ğ", u, ek)
                deg.append((w, y)); parca[i] = y
                # "acentesi oldugumuz", "talep ettigimiz": ek birlesik eylemin onune gelir.
                j = i - 2 if ARA_BIRLESIK.match(k) and i >= 3 and parca[i - 1].strip() == "" else i
                # "teslim etmis oldugumuz", "dain-i murtehin oldugumuz"
                if j >= 3 and (ARA_BIRLESIK.match(tr_lower(parca[j])) and re.search(r"m[ıiuü]ş$", tr_lower(parca[j])) or parca[j - 2] == "i" and parca[j - 1] == " "):
                    j -= 4 if parca[j - 2] == "i" and j >= 5 else 2
                once = "".join(parca[:j])
                if not re.search(r"\bbankanın\W+(?:\w+\W+){0,2}$", tr_lower(once)):
                    parca[j] = _bicim(parca[j], "bankanın") + " " + (parca[j][:1].lower() + parca[j][1:] if j == 1 else parca[j])
            elif n:
                deg.append((w, n)); parca[i] = n
                onceki = tr_lower("".join(parca[:i]))
                if not ozneli and not re.search(r"\bbanka(?:nın)?\b(?!\s+(?:taraf|ile|leh|nezd))", onceki):
                    # Ilgi eki tamlamanin basina gelir: "temerrut faizi isteme hakki".
                    j = i
                    if re.search(r"\w+m[ae]\s+$", onceki):
                        k0 = max([m.end() for m in re.finditer(r",\s*|\b(?:için|halinde|takdirde|olarak)\s*,?\s+", onceki)] + [0])
                        j, uz = 1, 0
                        for q in range(len(parca)):
                            if uz >= k0 and q % 2:
                                j = q; break
                            uz += len(parca[q])
                    else:
                        while j >= 3 and parca[j - 1].strip() == "" and re.fullmatch(r"söz|konusu|bu|şu|tüm|her|türlü|ekonomik|yasal|diğer|direkt|anılan", tr_lower(parca[j - 2])):
                            j -= 2
                    ilk_harf = w if j == i else parca[j]
                    parca[j] = _bicim(ilk_harf, "bankanın") + " " + (n if j == i else tr_lower(ilk_harf[0]) + ilk_harf[1:] if j == 1 else ilk_harf)
        i += 2

    if ozne_gerek:
        i, j = ozne_gerek
        bas = 0
        if j:                                   # "siz" yukleminden sonraki yan cumle
            bas = j + 1
            m = re.match(r"\W*(?:ve/veya|veya|ya da|ve|ancak)?\s*", "".join(parca[bas:i]), re.I)
        onceki = tr_lower("".join(parca[bas:i]))
        if not TARAF_BANKA.search(onceki):
            t, kalan = "".join(parca[:bas]), "".join(parca[bas:])
            m = re.match(r"(?:\W*(?:\d+(?:\.\d+)*\.?[)\-]?\s+)?)(?:[^\w]*(?:ancak|ayrıca|fakat|ve/veya|veya|ve|bu durumda|ya da)\b[;,]?\s*)?", kalan, re.I)
            bas_metin, devam = kalan[:m.end()], kalan[m.end():]
            # Kosul yan cumlesi "siz"e aitse ozne kosuldan sonra gelir.
            onu = "".join(parca[bas:i])[m.end():]
            kosullar = [k for k in KOSUL_SON.finditer(onu) if onu.count("(", 0, k.end()) == onu.count(")", 0, k.end())]
            if kosullar and kosullar[-1].end() < len(onu):
                n = kosullar[-1].end()
                ek = "" if devam[:n].endswith(" ") else " "
                c = t + bas_metin + devam[:n] + ek + "banka " + devam[n:]
                deg.append(("", "banka"))
                return c, deg
            ilk = not re.search(r"\w", re.sub(r"\d", "", t + bas_metin))
            if ilk and devam[:1].isupper() and not re.match(r"\w+[A-ZÇĞİÖŞÜ]", devam) and not re.match(r"[A-ZÇĞİÖŞÜ]\w*\s+[A-ZÇĞİÖŞÜ]|(?:Sözleşme|Hesap|Kredi|Kart)\b", devam):
                devam = tr_lower(devam[0]) + devam[1:]
            c = t + bas_metin + ("Banka " if ilk else "banka ") + devam
            deg.append(("", "banka"))
            return c, deg

    return "".join(parca), deg


def _sayim(desen, m):
    return len(re.findall(desen, tr_lower(m)))


def guvenlik(orijinal, yeni):
    """Normalizasyonun hukmu degistirmedigine dair denetimler."""
    s = []
    if not sayisal_kontrol(orijinal, yeni)["basarili"]:
        s.append("sayi")
    for ad, d in (("siz_eki", r"s[ıiuü]n[ıiuü]z\b|[ıiuü]n[ıiuü]z\w*\b"), ("olumsuz", r"m[ae](?:z|y[ae]c[ae]|d[ae]n|ks[ıi]z[ıi]n)|m[ae]y[ıi]z"),
                  ("yetki", r"[ae]b[ıi]l(?:ir|ec[ae])"), ("zorunluluk", r"zorunda|yükümlü|m[ae]l[ıi](?:d|y|s)"), ("kosul", r"halinde|takdirde|durumunda|\w+s[ae]n[ıi]z"), ("istisna", r"hariç|dışında|yalnızca|sadece")):
        a, b = _sayim(d, orijinal), _sayim(d, yeni)
        if ad == "siz_eki":
            a -= _sayim(r"\b\w*bankan[ıi]z\w*", orijinal); b -= _sayim(r"\b\w*bankan[ıi]z\w*", yeni)
        if a != b:
            s.append(ad)
    if taraf_kip_kontrolu(orijinal, yeni)["durum"] == UYUMSUZ:
        s.append("taraf")
    return s


def normalize(metin):
    """{"metin", "durum", "degisiklikler", "neden"}; durum: DEGISMEDI / UYGULANDI / GERI_DONDU"""
    duz = metin.replace("\u00ad", "").replace("’", "'").replace("‘", "'")
    kucuk = tr_lower(duz)
    don = lambda durum, neden, m=metin, d=(): {"metin": m, "durum": durum, "neden": neden, "degisiklikler": list(d)}

    if not (KALAN.search(kucuk) or re.search(r"\bbiz(?:'?(?:im\w*|e|den|i))?\b|\bbankam[ıi]z|\b(?:ederiz|veririz|oluruz)\b", kucuk)
            or any(p.match(w) for w in re.findall(r"\w{5,}", kucuk) if w not in EYLEM_DISI for p, _ in EYLEM)):
        return don("DEGISMEDI", "biz_anlatimi_yok")
    if MUSTERI_BEYANI.search(kucuk):
        return don("DEGISMEDI", "musteri_beyani")
    if ORTAK.search(kucuk):
        return don("DEGISMEDI", "ortak_biz")

    cikti, deg = [], []
    for m in CUMLE.finditer(duz):
        if m.group():
            c, d = _cumle(m.group()); cikti.append(c); deg += d
    yeni = "".join(cikti)

    if yeni == duz:
        return don("DEGISMEDI", "degisiklik_yok")
    kalan = KALAN.findall(tr_lower(yeni)) + re.findall(r"\bbankam[ıi]z\w*", tr_lower(yeni))
    if kalan:
        return don("GERI_DONDU", "cozumlenemeyen_ek", d=deg)
    if re.search(r"\bbanka(?:nın)?\s+banka|\bbanka'?(?:ın|im)", tr_lower(yeni)):
        return don("GERI_DONDU", "cift_banka", d=deg)
    g = guvenlik(metin, yeni)
    if g:
        return don("GERI_DONDU", "guvenlik:" + ",".join(g), d=deg)
    return don("UYGULANDI", None, yeni, deg)
