"""V2.9 metrikleri. V1 metrikler.py degistirilmedi; eski sonuclar onunla kalir.

KBKO (V1) sorunlari ve duzeltme:
  - alt dizi eslesmesi ("5 gun" -> "15 gun" korunmus sayiliyordu)
        -> birimli tam oge eslesmesi (sayi_normalizasyonu)
  - yaziyla sayilar olculmuyordu -> normalize edilir
  - olculecek ogesi olmayan kayit 1,0 aliyordu -> None; ortalamaya girmez
  - kayit ortalamasi yaninda mikro ortalama (toplam korunan / toplam oge)

SARI sorunu: V1 cumle duzeyi, silme icin yalniz kesinlik kullaniyor; tek
dogru silme silme puanini 1 yapiyor. Burada n-gram sayimlari tum kume
uzerinde toplanir ve silme de F1 ile puanlanir (EASSE'nin corpus SARI
tanimi izlenerek yazildi; EASSE paketiyle capraz dogrulama yapilmadi).
"""
import re

from collections import Counter

from sayi_normalizasyonu import sayisal_kontrol, tr_lower

NITELEYICI = {
    "en az": r"en az|asgari|minimum",
    "en fazla": r"en fazla|azami|maksimum|en çok",
    "en geç": r"en geç",
    "yalnızca": r"yalnızca|sadece|yalnız",
    "hariç": r"hariç|dışında|haricinde",
    "müteselsil": r"müteselsil\w*",
    "gayrikabili rücu": r"gayri\s?kabili\s?rücu|geri dönülemez\w*",
}


def _nit(metin):
    m = tr_lower(metin)
    return {k for k, d in NITELEYICI.items()
            if re.search(rf"(?<!\w)(?:{d})(?!\w)", m)}


def kbko_ogeleri(kaynak, tahmin):
    """(toplam, korunan, eksik, uydurma)"""
    s = sayisal_kontrol(kaynak, tahmin)
    kn, tn = _nit(kaynak), _nit(tahmin)
    eksik = [tuple(x) for x in s["eksik"]] + sorted(kn - tn)
    toplam = len(s["kaynak_sayilar"]) + len(kn)
    return toplam, toplam - len(eksik), eksik, [tuple(x) for x in s["yeni"]]


def kbko(kaynak, tahmin):
    t, k, eksik, _ = kbko_ogeleri(kaynak, tahmin)
    return (k / t if t else None), eksik


def _tok(s):
    return re.findall(r"\w+|[^\w\s]", tr_lower(s))


def _ng(t, n):
    return Counter(tuple(t[i:i + n]) for i in range(len(t) - n + 1))


def _f1(dogru, tahmin, altin):
    p = dogru / tahmin if tahmin else 0.0
    r = dogru / altin if altin else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def sari_derlem(kaynaklar, tahminler, referanslar):
    """Derlem duzeyi SARI ve islem bilesenleri (0-100)."""
    top = {n: Counter() for n in range(1, 5)}

    for s, c, r in zip(kaynaklar, tahminler, referanslar):
        s, c, r = _tok(s), _tok(c or ""), _tok(r)

        for n, t in top.items():
            S, C, R = _ng(s, n), _ng(c, n), _ng(r, n)
            ekle, ekle_altin = set(C) - set(S), set(R) - set(S)
            t["ad"] += len(ekle & ekle_altin); t["at"] += len(ekle); t["aa"] += len(ekle_altin)
            t["kd"] += sum((S & C & R).values()); t["kt"] += sum((S & C).values()); t["ka"] += sum((S & R).values())
            sil, sil_altin = S - C, S - R
            t["dd"] += sum((sil & sil_altin).values()); t["dt"] += sum(sil.values()); t["da"] += sum(sil_altin.values())

    b = {ad: 25 * sum(_f1(t[k + "d"], t[k + "t"], t[k + "a"]) for t in top.values())
         for ad, k in (("ekleme", "a"), ("koruma", "k"), ("silme", "d"))}
    return {"SARI": sum(b.values()) / 3, **b}


def toplu(kaynaklar, tahminler, referanslar):
    """Eksik ciktida (None) kapsam duser; metrikler tum kume uzerindendir."""
    og = [kbko_ogeleri(k, t or "") for k, t in zip(kaynaklar, tahminler)]
    olculen = [(t, d) for t, d, _, _ in og if t]
    var = [(k, t) for k, t in zip(kaynaklar, tahminler) if t]
    s = sari_derlem(kaynaklar, tahminler, referanslar)

    return {
        "n": len(kaynaklar), "cikti_orani": len(var) / len(kaynaklar),
        **s,
        "KBKO_mikro": sum(d for _, d in olculen) / max(1, sum(t for t, _ in olculen)),
        "KBKO_makro": sum(d / t for t, d in olculen) / max(1, len(olculen)),
        "KBKO_olculen_kayit": len(olculen), "KBKO_oge": sum(t for t, _ in olculen),
        "uydurma_sayi": sum(len(u) for *_, u in og),
        "aynen_kopya": sum(k.strip() == t.strip() for k, t in var),
    }
