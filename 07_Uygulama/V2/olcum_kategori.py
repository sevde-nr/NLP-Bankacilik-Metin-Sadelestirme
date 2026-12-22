"""Kategori kontrolunu surumler arasinda olcen betik.

Her kritik bilgi UYUMLU / BELIRSIZ / HATALI olarak sayilir.
Oranlar model dogrulugu DEGILDIR. Yalnizca train ve val okunur;
test.jsonl, olcum_karsilastirma icindeki engelle kapatilmistir.

  python olcum_kategori.py uret
  python olcum_kategori.py olc --surum V2.3 --moduller KLASOR --cikti DOSYA
  python olcum_kategori.py karsilastir ESKI YENI --cikti DOSYA
  python olcum_kategori.py dogrula SONUC --moduller KLASOR
"""

import argparse
import json
import random
import re
import sys

from collections import Counter, defaultdict
from pathlib import Path

import olcum_karsilastirma as ok

KLASOR = ok.V2 / "olcum_v24_kategori"
KUME = KLASOR / "yapay_kategori_ornekleri.json"
DURUMLAR = ("UYUMLU", "BELIRSIZ", "HATALI")
SIRA = {d: i for i, d in enumerate(DURUMLAR)}


def kucult(t):
    return t.replace("I", "ı").replace("İ", "i").lower()


def kelimeler(t):
    return set(re.findall(r"\w{3,}", kucult(t)))


# ---------------------------------------------------------------
# Yapay ornekler: olculen modulden bagimsizdir.
# ---------------------------------------------------------------

SAYISAL_SURE = re.compile(
    r"\d+\s*(?:iş günü|takvim günü|gün|ay|yıl|hafta|saat)\b|"
    r"\b(?:tarih|süre|vade|gün|yıl|kadar|önce|sonra|itibaren|anında|"
    r"sırasında|derhal)\w*", re.I)
PARA = re.compile(
    r"[%‰]|\d\s*(?:tl|usd)\b|\b(?:ücret|faiz|tutar|oran|komisyon|masraf|"
    r"vergi|kur|limit|bakiye|bedel|maliyet|prim|harç|bsmv|kkdf|puan|"
    r"mil|ödeme|öden|borç|borc)\w*", re.I)
EBILIR = re.compile(r"\w+[ae]bilir\w*\.?$", re.I)
MALI = re.compile(
    r"(?:\w+m[ae]l[ıi]d[ıi]r|zorundad[ıi]r|yükümlüdür)\.?$", re.I)
AMAZ = re.compile(r"\w+[ae]m[ae]z\.?$", re.I)
AD_EYLEM = re.compile(r"\w+m[ae]s[ıi]\.?$", re.I)
YUKLEM = re.compile(r"\w+(?:[ıiuüae]r|maz|mez|d[ıiuü]r)\.?$", re.I)
SINIR = re.compile(r"\b(?:yalnızca|sadece|ancak|en fazla|sınır\w*|"
                   r"dahilinde|hariç|dışında)\b", re.I)

# (asil baslik, yanlis baslik): bilginin yanlis baslikta oldugunu
# bicimden kesinlestiren kosul.
TASIMALAR = {
    ("sure", "tutar_oran"): lambda b: SAYISAL_SURE.search(b)
    and not PARA.search(b),
    ("tutar_oran", "sure"): lambda b: PARA.search(b)
    and not SAYISAL_SURE.search(b),
    ("hak_yetki", "yukumluluk"): lambda b: EBILIR.search(b),
    ("hak_yetki", "kisitlama_yasak"): lambda b: EBILIR.search(b)
    and not SINIR.search(b),
    ("hak_yetki", "islem"): lambda b: EBILIR.search(b),
    ("hak_yetki", "kosul"): lambda b: EBILIR.search(b),
    ("yukumluluk", "hak_yetki"): lambda b: MALI.search(b),
    ("yukumluluk", "islem"): lambda b: MALI.search(b),
    ("kisitlama_yasak", "hak_yetki"): lambda b: AMAZ.search(b),
    ("kisitlama_yasak", "yukumluluk"): lambda b: AMAZ.search(b),
    ("islem", "sonuc"): lambda b: AD_EYLEM.search(b),
    ("islem", "hak_yetki"): lambda b: AD_EYLEM.search(b),
    ("islem", "kosul"): lambda b: AD_EYLEM.search(b),
    ("kosul", "sonuc"): lambda b: AD_EYLEM.search(b),
    ("kosul", "islem"): lambda b: AD_EYLEM.search(b),
    ("kosul", "yukumluluk"): lambda b: AD_EYLEM.search(b),
    ("sonuc", "islem"): lambda b: YUKLEM.search(b),
    ("sonuc", "kosul"): lambda b: YUKLEM.search(b),
}


def ad_eylem_olumsuz(b):
    """yapilmasi <-> yapilmamasi"""
    m = re.search(r"(m[ae])(m[ae]s[ıi]\.?)$", b)
    if m:
        return b[:m.start()] + m.group(2)
    m = re.search(r"m([ae])s[ıi]\.?$", b)
    return b[:m.start()] + f"m{m.group(1)}" + b[m.start():] if m else None


YUKLEM_OLUMSUZ = [
    ("edilebilir", "edilemez"), ("edilir", "edilmez"), ("eder", "etmez"),
    ("uygulanır", "uygulanmaz"), ("sayılır", "sayılmaz"),
    ("alınır", "alınmaz"), ("yapılır", "yapılmaz"), ("alır", "almaz"),
    ("olur", "olmaz"), ("ödenir", "ödenmez"), ("erer", "ermez"),
    ("gelir", "gelmez"), ("kapatılır", "kapatılmaz"),
    ("yansıtılır", "yansıtılmaz"), ("aktarılır", "aktarılmaz"),
    ("geçerlidir", "geçerli değildir"), ("kaydedilir", "kaydedilmez"),
    ("kapanır", "kapanmaz"), ("öder", "ödemez"),
    ("yenilenir", "yenilenmez"), ("hesaplanır", "hesaplanmaz")]


def yuklem_olumsuz(b):
    for a, c in YUKLEM_OLUMSUZ:
        for x, y in ((a, c), (c, a)):
            m = re.search(rf"\b{x}(\.?)$", b)
            if m:
                return b[:m.start()] + y + m.group(1)
    return None


EYLEM_DEGISIM = [
    ("tahsil edilmesi", "iade edilmesi"), ("iade edilmesi", "tahsil edilmesi"),
    ("talep edilmesi", "iptal edilmesi"), ("feshedilmesi", "yenilenmesi"),
    ("sona erdirilmesi", "uzatılması"), ("ödenmesi", "iptal edilmesi"),
    ("uygulanması", "kaldırılması"), ("bildirilmesi", "gizlenmesi"),
    ("artırılması", "azaltılması"), ("kapatılması", "yenilenmesi"),
    ("aktarılması", "silinmesi"), ("devredilmesi", "silinmesi"),
    ("iletilmesi", "silinmesi"), ("paylaşılması", "silinmesi"),
    ("cayılması", "yararlanılması"), ("açılması", "kapatılması"),
    ("verilmesi", "geri alınması"), ("alınması", "geri verilmesi"),
    ("yapılması", "engellenmesi"), ("kullanılması", "engellenmesi")]


def eylem_degistir(b):
    for a, c in EYLEM_DEGISIM:
        m = re.search(rf"\b{a}(\.?)$", b)
        if m:
            return b[:m.start()] + c + m.group(1)
    return None


def sure_degistir(b, rng):
    f = rng.choice([ok.h_sure_degeri, ok.h_sure_birimi])
    s = f(b, rng)
    return s and s[0]


def tutar_degistir(b, rng):
    s = ok.h_oran_degeri(b, rng) or ok.h_tutar_degeri(b, rng)
    return s and s[0]


def taraf_degistir(b):
    m = re.match(r"(Müşteri|Banka)(?=[ ,])", b)
    return m and ("Banka" if m[1] == "Müşteri" else "Müşteri") + b[m.end():]


ESDEGER = {
    "buyuk_harf": lambda k, b, r: b.replace("i", "İ").replace(
        "ı", "I").upper(),
    "nokta": lambda k, b, r: b.rstrip(".") + ".",
    "kosul_halinde": lambda k, b, r: b.rstrip(".") + " halinde"
    if k == "kosul" and AD_EYLEM.search(b) else None,
    "yazili_sayi": lambda k, b, r: (
        lambda s: s and s[0])(ok.e_yazili_sure(b, r)),
    "maktadir": lambda k, b, r: re.sub(
        r"edilir(\.?)$", r"edilmektedir\1", b)
    if b.rstrip(".").endswith("edilir") else None,
    "zorundadir": lambda k, b, r: re.sub(
        r"ödemelidir(\.?)$", r"ödemek zorundadır\1", b)
    if b.rstrip(".").endswith("ödemelidir") else None,
    "gerceklestirme": lambda k, b, r: re.sub(
        r"\byapılması(\.?)$", r"gerçekleştirilmesi\1", b)
    if re.search(r"\byapılması\.?$", b) else None,
}


def uret():
    veri = [(b, r) for b in ok.BOLMELER for r in ok.veri_oku(b)]
    cikti = []

    def ekle(b, r, sinif, tur, kat, sira, yeni_kat, yeni):
        cikti.append({
            "ornek_id": r["id"], "bolme": b, "sinif": sinif, "tur": tur,
            "kategori": kat, "sira": sira, "yeni_kategori": yeni_kat,
            "once": r["kritik"][kat][sira], "sonra": yeni})

    for b, r in veri:
        kr = r["kritik"]

        def sec(tur, kat, f):
            """Uygun bilgilerden sabit tohumla birini secer."""
            rng = random.Random(f"{ok.SEED}-{b}-{r['id']}-{tur}-{kat}")
            uygun = [(i, y) for i, x in enumerate(kr.get(kat, []))
                     for y in [f(x, rng)] if y and y != x]
            return rng.choice(uygun) if uygun else None

        for (a, c), kosul in TASIMALAR.items():
            tur = f"yanlis_kategori/{a}>{c}"
            s = sec(tur, a, lambda x, g: "+" if kosul(x) else None)
            if s:
                ekle(b, r, "hata", tur, a, s[0], c, kr[a][s[0]])

        for tur, kats, f in (
            ("yanlis_sure", ("sure", "kosul"), sure_degistir),
            ("yanlis_tutar", ("tutar_oran",), tutar_degistir),
            ("yanlis_kosul/olumsuz", ("kosul",),
             lambda x, g: ad_eylem_olumsuz(x)),
            ("yanlis_islem/olumsuz", ("islem",),
             lambda x, g: ad_eylem_olumsuz(x)),
            ("yanlis_islem/eylem", ("islem",),
             lambda x, g: eylem_degistir(x)),
            ("yanlis_sonuc/olumsuz", ("sonuc",),
             lambda x, g: yuklem_olumsuz(x)),
            ("yanlis_taraf", ("hak_yetki", "yukumluluk"),
             lambda x, g: taraf_degistir(x)),
        ):
            for kat in kats:
                s = sec(tur, kat, f)
                if s:
                    ekle(b, r, "hata", tur, kat, s[0], kat, s[1])

        # Baska sozlesmeden alinan, bu kaynakta bulunmayan bilgi.
        for kat in ("kosul", "islem", "sonuc"):
            if not kr.get(kat):
                continue
            rng = random.Random(f"{ok.SEED}-{b}-{r['id']}-yabanci-{kat}")
            kaynak = kelimeler(r["orijinal"] + " " + r["sade"])
            havuz = [x for b2, r2 in veri
                     if b2 == b and r2["kategori"] != r["kategori"]
                     for x in r2["kritik"].get(kat, [])
                     if len(kelimeler(x)) >= 3 and
                     len(kelimeler(x) & kaynak) / len(kelimeler(x)) < .5]
            if havuz:
                i = rng.randrange(len(kr[kat]))
                ekle(b, r, "hata", f"yanlis_{kat}/yabanci", kat, i, kat,
                     rng.choice(havuz))

        for kat, liste in kr.items():
            rng = random.Random(f"{ok.SEED}-{b}-{r['id']}-eksik-{kat}")
            uygun = []
            for i, x in enumerate(liste):
                diger = [kelimeler(y) for k2, l2 in kr.items()
                         for j, y in enumerate(l2) if (k2, j) != (kat, i)]
                w = kelimeler(x)
                if all(len(w & d) / max(len(w | d), 1) < .4 for d in diger):
                    uygun.append(i)
            if uygun:
                ekle(b, r, "hata", f"eksik_bilgi/{kat}", kat,
                     rng.choice(uygun), None, None)

            for ad, f in ESDEGER.items():
                s = sec("esdeger-" + ad, kat, lambda x, g: f(kat, x, g))
                if s:
                    ekle(b, r, "esdeger", ad, kat, s[0], kat, s[1])

    ok.json_yaz(KUME, {
        "aciklama": "Yapay kritik bilgi degisiklikleri. Gercek veri degildir.",
        "seed": ok.SEED,
        "veri_sha256": {b: ok.sha256(ok.VERI / f"{b}.jsonl")
                        for b in ok.BOLMELER},
        "dagilim": dict(sorted(Counter(
            f"{x['sinif']}/{x['tur']}" for x in cikti).items())),
        "ornekler": cikti})
    print("Uretilen:", len(cikti))


# ---------------------------------------------------------------
# Olcum
# ---------------------------------------------------------------

def bilgi_durumlari(sonuc):
    """Eski ve yeni surumun ciktisini ortak uc duruma cevirir.

    Eski surum uc durum vermez: kategori uyumu True/None/False
    sirasiyla UYUMLU/BELIRSIZ/HATALI, kaynakta olmayan sayi HATALI.
    """
    durumlar = {}
    sayac = Counter()
    for b in sonuc["bilgi_raporlari"]:
        if "karar" in b:
            d, n = b["karar"], b["nedenler"]
        else:
            u = b["kategori_uyumu"]
            d = {True: "UYUMLU", None: "BELIRSIZ",
                 False: "HATALI"}[u["uyumlu"]]
            n = [u["durum"]]
            if not b["sayisal_kontrol"]["basarili"]:
                d = "HATALI"
                n.append("kaynakta_olmayan_sayi")
        durumlar[b["kategori"], sayac[b["kategori"]]] = (d, n)
        sayac[b["kategori"]] += 1
    return durumlar


def eksikler(sonuc):
    e = {("kategori", k) for k in sonuc["eksik_kategori_supheleri"]}
    e |= {("bilgi", str(x.get("bilgi"))) for x in
          sonuc.get("eksik_bilgi_supheleri", [])}
    return e


def olcum_yap(surum, klasor):
    m = ok.modulleri_yukle(klasor)
    kk = m["kategori_kontrolu"].kategori_kontrolu

    def calistir(r, kritik):
        return kk(r["orijinal"], {"sadelestirilmis_metin": r["sade"],
                                  "kritik_bilgiler": kritik})

    veriler, temel, ornekler, ozet = {}, {}, [], {}
    for bolme in ok.BOLMELER:
        bilgi, kayit, neden = defaultdict(Counter), Counter(), Counter()
        for r in ok.veri_oku(bolme):
            s = calistir(r, r["kritik"])
            d, e = bilgi_durumlari(s), eksikler(s)
            veriler[bolme, r["id"]], temel[bolme, r["id"]] = r, (d, e)
            for (kat, _), (x, n) in d.items():
                bilgi[kat][x] += 1
                bilgi["toplam"][x] += 1
                if x != "UYUMLU":
                    neden.update(f"{x}/{y}" for y in set(n))
            en_kotu = max((x for x, _ in d.values()), key=SIRA.get,
                          default="BELIRSIZ")
            if e and en_kotu == "UYUMLU":
                en_kotu = "BELIRSIZ"
            kayit[en_kotu] += 1
            kayit["eksik_suphesi_olan"] += bool(e)
            kayit["uyarisiz_gecen"] += s["basarili"]
            ornekler.append({
                "id": r["id"], "bolme": bolme, "karar": en_kotu,
                "eksik": sorted(map(list, e)),
                "bilgiler": [{
                    "kategori": kat, "bilgi": r["kritik"][kat][i],
                    "karar": x, "nedenler": n}
                    for (kat, i), (x, n) in d.items()]})
        ozet[bolme] = {
            "ornek": sum(kayit[d] for d in DURUMLAR),
            "kayit": dict(kayit),
            "bilgi": {k: dict(v) for k, v in bilgi.items()},
            "nedenler": dict(neden.most_common())}

    tablo, yapay = defaultdict(Counter), []
    kume = json.loads(KUME.read_text(encoding="utf-8"))["ornekler"]
    for i, o in enumerate(kume):
        r = veriler[o["bolme"], o["ornek_id"]]
        d0, e0 = temel[o["bolme"], o["ornek_id"]]
        once = d0[o["kategori"], o["sira"]][0]
        kritik = {k: list(v) for k, v in r["kritik"].items()}
        ad = f"{o['sinif']}/{o['tur']}"
        if o["yeni_kategori"] is None:
            del kritik[o["kategori"]][o["sira"]]
            kritik = {k: v for k, v in kritik.items() if v}
            yeni_uyari = bool(eksikler(calistir(r, kritik)) - e0)
            tablo[ad]["toplam"] += 1
            tablo[ad]["yeni_eksik_uyarisi"] += yeni_uyari
            yapay.append({"no": i, "yeni_eksik_uyarisi": yeni_uyari})
            continue
        if o["yeni_kategori"] == o["kategori"]:
            kritik[o["kategori"]][o["sira"]] = o["sonra"]
            yer = (o["kategori"], o["sira"])
        else:
            del kritik[o["kategori"]][o["sira"]]
            kritik.setdefault(o["yeni_kategori"], []).append(o["sonra"])
            yer = (o["yeni_kategori"], len(kritik[o["yeni_kategori"]]) - 1)
        sonra = bilgi_durumlari(calistir(r, kritik))[yer][0]
        tablo[ad]["toplam"] += 1
        tablo[ad][sonra] += 1
        # Hatasiz hali UYUMLU iken kararin kotulesmesi: hata gercekten
        # fark edildi. Hatasiz hali de belirsizse ayirt edilemez.
        tablo[ad]["once_uyumlu"] += once == "UYUMLU"
        tablo[ad]["ayirt_edilen"] += SIRA[sonra] > SIRA[once]
        yapay.append({"no": i, "once": once, "sonra": sonra})
    return {
        "surum": surum, "not": "Oranlar model dogrulugu degildir.",
        "modul_sha256": {a: ok.sha256(x.__file__) for a, x in m.items()},
        "veri_sha256": {b: ok.sha256(ok.VERI / f"{b}.jsonl")
                        for b in ok.BOLMELER},
        "yapay_sha256": ok.sha256(KUME),
        "betik_sha256": ok.sha256(__file__),
        "ozet": ozet,
        "yapay_ozet": {k: dict(v) for k, v in sorted(tablo.items())},
        "ornekler": ornekler, "yapay_sonuclar": yapay}


def yazdir(s):
    for b in ok.BOLMELER:
        o = s["ozet"][b]
        print(f"\n[{s['surum']}] {b}: {o['ornek']} kayit", o["kayit"])
        for k, v in o["bilgi"].items():
            print(f"  {k:16}" + "".join(
                f"{d}={v.get(d, 0):<5}" for d in DURUMLAR))
    print(f"\n{'yapay tur':44}{'n':>4}{'UYUMLU':>8}{'BELIRSIZ':>9}"
          f"{'HATALI':>7}{'ayirt':>7}")
    for k, v in s["yapay_ozet"].items():
        if "yeni_eksik_uyarisi" in v:
            print(f"{k:44}{v['toplam']:4}   yeni uyari "
                  f"{v['yeni_eksik_uyarisi']}")
        else:
            print(f"{k:44}{v['toplam']:4}" + "".join(
                f"{v.get(d, 0):8}" for d in DURUMLAR)
                + f"{v['ayirt_edilen']:7}")


def karsilastir(eski, yeni, cikti):
    e, y = (json.loads(Path(p).read_text(encoding="utf-8"))
            for p in (eski, yeni))
    for a in ("veri_sha256", "yapay_sha256"):
        if e[a] != y[a]:
            raise RuntimeError(f"Olcum kosullari farkli: {a}")
    kume = json.loads(KUME.read_text(encoding="utf-8"))["ornekler"]
    kacan = {}
    for ad, a, b in (("yeni_kacan", e, y), ("artik_kacmayan", y, e)):
        kacan[ad] = [
            {**kume[q["no"]], "no": q["no"]}
            for p, q in zip(a["yapay_sonuclar"], b["yapay_sonuclar"])
            if "sonra" in p and kume[p["no"]]["sinif"] == "hata"
            and p["sonra"] != "UYUMLU" and q["sonra"] == "UYUMLU"]
    tablo = {k: {"eski": e["yapay_ozet"][k], "yeni": y["yapay_ozet"][k]}
             for k in e["yapay_ozet"]}
    r = {"eski": e["surum"], "yeni": y["surum"],
         "ozet_eski": e["ozet"], "ozet_yeni": y["ozet"],
         "yapay_tablo": tablo, **kacan}
    ok.json_yaz(cikti, r)
    print("Yeni kacan:", Counter(x["tur"] for x in r["yeni_kacan"]))
    print("Artik kacmayan:", Counter(x["tur"] for x in r["artik_kacmayan"]))


def main():
    p = argparse.ArgumentParser()
    a = p.add_subparsers(dest="komut", required=True)
    a.add_parser("uret")
    o = a.add_parser("olc")
    for x in ("--surum", "--moduller", "--cikti"):
        o.add_argument(x, required=True)
    k = a.add_parser("karsilastir")
    k.add_argument("eski")
    k.add_argument("yeni")
    k.add_argument("--cikti", required=True)
    d = a.add_parser("dogrula")
    d.add_argument("sonuc")
    d.add_argument("--moduller", required=True)
    x = p.parse_args()
    if x.komut == "uret":
        uret()
    elif x.komut == "olc":
        s = olcum_yap(x.surum, x.moduller)
        ok.json_yaz(x.cikti, s)
        yazdir(s)
    elif x.komut == "karsilastir":
        karsilastir(x.eski, x.yeni, x.cikti)
    else:
        kayit = json.loads(Path(x.sonuc).read_text(encoding="utf-8"))
        ayni = ok.json_esit(olcum_yap(kayit["surum"], x.moduller), kayit)
        print("Olcum yeniden uretildi:", "AYNI" if ayni else "FARKLI")
        sys.exit(0 if ayni else 1)


if __name__ == "__main__":
    main()
