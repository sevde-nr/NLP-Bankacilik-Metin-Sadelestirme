"""Bankacılık metni sadeleştirme + kritik bilgi çıkarımı için değerlendirme metrikleri.

- SARI (Xu vd., 2016) : sadeleştirme kalitesi (kaynak + referans + tahmin)
- Ateşman okunabilirlik : Türkçe okunabilirlik puanı (yüksek = daha kolay)
- KBKO : Kritik Bilgi Koruma Oranı (sayı, oran, tarih, URL, telefon, kanun no.
         ve 'en az/en geç/hariç...' gibi niteleyicilerin korunma oranı)
- Uydurma oranı : tahminde olup kaynakta olmayan sayısal ifadelerin oranı
- Etiket metrikleri : JSON geçerlilik, başlık (8 kategori) P/R/F1, madde bazında chrF
"""
import re, json
from collections import Counter

KATEGORILER = ["islem", "kosul", "sure", "tutar_oran", "yukumluluk",
               "hak_yetki", "kisitlama_yasak", "sonuc"]

# ----------------------------------------------------------------------------- yardımcılar
def _tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()

def _tokens(s):
    return re.findall(r"\w+|[^\w\s]", _tr_lower(s))

def _ngrams(toks, n):
    return Counter(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))

# ----------------------------------------------------------------------------- SARI
def _sari_n(s, c, r, numref=1):
    s_rep = Counter({k: v * numref for k, v in s.items()})
    c_rep = Counter({k: v * numref for k, v in c.items()})
    # KEEP
    keep = s_rep & c_rep
    keep_good = keep & r
    keep_all = s_rep & r
    p = sum(keep_good[g] / keep[g] for g in keep) / len(keep) if keep else 0.0
    rec = sum(keep_good[g] / keep_all[g] for g in keep if keep_all[g] > 0) / len(keep_all) if keep_all else 0.0
    keep_f = 2 * p * rec / (p + rec) if p + rec > 0 else 0.0
    # DELETE (yalnızca kesinlik, orijinal tanımdaki gibi)
    dele = s_rep - c_rep
    dele_good = dele - r
    del_p = sum(dele_good[g] / dele[g] for g in dele) / len(dele) if dele else 0.0
    # ADD
    add = set(c) - set(s)
    add_good = add & set(r)
    add_all = set(r) - set(s)
    ap = len(add_good) / len(add) if add else 0.0
    ar = len(add_good) / len(add_all) if add_all else 0.0
    add_f = 2 * ap * ar / (ap + ar) if ap + ar > 0 else 0.0
    return keep_f, del_p, add_f

def sari(kaynak, tahmin, referans):
    """Tek cümle SARI (0-100). Tek referans."""
    st, ct, rt = _tokens(kaynak), _tokens(tahmin), _tokens(referans)
    k = d = a = 0.0
    for n in range(1, 5):
        kk, dd, aa = _sari_n(_ngrams(st, n), _ngrams(ct, n), _ngrams(rt, n))
        k += kk; d += dd; a += aa
    return 100 * (k / 4 + d / 4 + a / 4) / 3

# ----------------------------------------------------------------------------- Ateşman
_SESLI = set("aeıioöuüâîû")

def atesman(metin):
    """Ateşman (1997): 198.825 - 40.175*(hece/kelime) - 2.610*(kelime/cümle)."""
    cumleler = [c for c in re.split(r"[.!?]+(?:\s|$)", metin) if c.strip()]
    kelimeler = re.findall(r"[^\W\d_]+", _tr_lower(metin))
    if not kelimeler or not cumleler:
        return None
    hece = sum(max(1, sum(ch in _SESLI for ch in w)) for w in kelimeler)
    return 198.825 - 40.175 * (hece / len(kelimeler)) - 2.610 * (len(kelimeler) / len(cumleler))

# ----------------------------------------------------------------------------- KBKO
_SAYI = re.compile(r"https?://\S+|www\.\S+|%\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)*\s?%?")
# Anlamı doğrudan değiştiren niteleyiciler (sınır, kapsam, istisna, sorumluluk türü)
NITELEYICILER = ["en az", "en geç", "en fazla", "azami", "asgari", "yalnızca", "sadece",
                 "hariç", "ve/veya", "gayrikabili rücu", "müteselsil"]
_ES = {"sadece": ["sadece", "yalnızca", "yalnız"], "yalnızca": ["yalnızca", "sadece", "yalnız"],
       "azami": ["azami", "en fazla"], "en fazla": ["en fazla", "azami"],
       "asgari": ["asgari", "en az", "minimum"], "re'sen": ["re'sen", "re’sen", "resen"]}

def _norm(t):
    t = re.sub(r"\s", "", t).replace("’", "'")
    if t.startswith(("www.", "http")):
        t = t.split("'")[0]          # URL'ye eklenen Türkçe ek: www.akbank.com'da -> www.akbank.com
    return t.rstrip(".,;)'")

_MADDE_NO = re.compile(r"^\s*(?:madde\s*)?\d+(?:\.\d+)*\s*[.\-]?\s*", re.I)

def kritik_ogeler(metin):
    """Kaynakta korunması gereken sayısal ifadeler + niteleyiciler.
    Metnin başındaki madde numarası (örn. '4.1.5.', 'Madde 15-') kritik bilgi sayılmaz."""
    metin = _MADDE_NO.sub("", metin, count=1)
    sayilar = {_norm(m) for m in _SAYI.findall(metin)}
    sayilar = {s for s in sayilar if s}
    low = _tr_lower(metin).replace("’", "'")
    nit = {n for n in NITELEYICILER if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", low)}
    return sayilar, nit

def kbko(kaynak, tahmin):
    """Kritik Bilgi Koruma Oranı (0-1) ve eksik öğe listesi."""
    sayilar, nit = kritik_ogeler(kaynak)
    t = _tr_lower(tahmin).replace("’", "'")
    t_ns = re.sub(r"\s", "", tahmin).replace("’", "'")
    eksik = [s for s in sayilar if s not in t_ns]
    eksik += [n for n in nit if not any(e in t for e in _ES.get(n, [n]))]
    toplam = len(sayilar) + len(nit)
    return (1.0 if toplam == 0 else 1 - len(eksik) / toplam), eksik

def uydurma_orani(kaynak, tahmin):
    """Tahminde geçip kaynakta olmayan sayısal ifadelerin oranı (0 = hiç uydurma yok)."""
    k = re.sub(r"\s", "", kaynak).replace("’", "'")
    t = {_norm(m) for m in _SAYI.findall(tahmin)} - {""}
    if not t:
        return 0.0, []
    uyd = [x for x in t if x not in k]
    return len(uyd) / len(t), uyd

# ----------------------------------------------------------------------------- etiket metrikleri
def _chrf(a, b, n=6, beta=2):
    a, b = _tr_lower(a), _tr_lower(b)
    ps, rs = [], []
    for k in range(1, n + 1):
        ca, cb = _ngrams(list(a), k), _ngrams(list(b), k)
        if not ca or not cb:
            continue
        ov = sum((ca & cb).values())
        ps.append(ov / sum(ca.values())); rs.append(ov / sum(cb.values()))
    if not ps:
        return 0.0
    p, r = sum(ps) / len(ps), sum(rs) / len(rs)
    return 0.0 if p + r == 0 else (1 + beta ** 2) * p * r / (beta ** 2 * p + r)

def etiket_skorlari(tahminler, altinlar):
    """tahminler/altinlar: dict listesi (tahmin None olabilir = geçersiz JSON).
    Döndürür: json_gecerlilik, baslik P/R/F1 (mikro), baslik bazında F1, madde chrF."""
    tp = fp = fn = 0
    per = {k: [0, 0, 0] for k in KATEGORILER}
    chrf_list = []
    gecerli = 0
    for t, g in zip(tahminler, altinlar):
        if isinstance(t, dict):
            gecerli += 1
        t = t if isinstance(t, dict) else {}
        tk = {k for k in t if k in KATEGORILER and t[k]}
        gk = {k for k in g if g[k]}
        for k in KATEGORILER:
            a, b = k in tk, k in gk
            per[k][0] += a and b; per[k][1] += a and not b; per[k][2] += b and not a
        tp += len(tk & gk); fp += len(tk - gk); fn += len(gk - tk)
        # madde eşleştirme: her altın madde için en benzer tahmin maddesi (aynı başlıkta)
        for k in gk:
            for gm in g[k]:
                cands = [x for x in t.get(k, []) if isinstance(x, str)]
                chrf_list.append(max((_chrf(c, gm) for c in cands), default=0.0))
    P = tp / (tp + fp) if tp + fp else 0.0
    R = tp / (tp + fn) if tp + fn else 0.0
    F = 2 * P * R / (P + R) if P + R else 0.0
    baslik_f1 = {}
    for k, (a, b, c) in per.items():
        p = a / (a + b) if a + b else 0.0; r = a / (a + c) if a + c else 0.0
        baslik_f1[k] = round(2 * p * r / (p + r), 3) if p + r else 0.0
    return {"json_gecerlilik": gecerli / len(altinlar), "baslik_P": P, "baslik_R": R,
            "baslik_F1": F, "baslik_F1_detay": baslik_f1,
            "madde_chrF": sum(chrf_list) / len(chrf_list) if chrf_list else 0.0}

# ----------------------------------------------------------------------------- çıktı ayrıştırma
def cikti_ayristir(text):
    """Model çıktısından {'sadelestirilmis_metin':..., 'kritik_bilgiler':{...}} JSON'unu çıkarır."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0:
        return None, None
    try:
        obj = json.loads(t[i:j + 1])
    except json.JSONDecodeError:
        return None, None
    sade = obj.get("sadelestirilmis_metin")
    kritik = obj.get("kritik_bilgiler")
    return (sade if isinstance(sade, str) else None,
            kritik if isinstance(kritik, dict) else None)

# ----------------------------------------------------------------------------- toplu rapor
def toplu_degerlendir(kayitlar, tahmin_sade, tahmin_kritik):
    """kayitlar: test.jsonl satırları; tahmin_*: aynı sırada listeler."""
    n = len(kayitlar)
    sari_l, kb_l, uy_l, at_o, at_g, at_t = [], [], [], [], [], []
    for r, ts in zip(kayitlar, tahmin_sade):
        ts = ts or ""
        sari_l.append(sari(r["orijinal"], ts, r["sade"]))
        kb_l.append(kbko(r["orijinal"], ts)[0])
        uy_l.append(uydurma_orani(r["orijinal"], ts)[0])
        at_o.append(atesman(r["orijinal"])); at_g.append(atesman(r["sade"]))
        at_t.append(atesman(ts) if ts else None)
    ort = lambda xs: sum(x for x in xs if x is not None) / max(1, len([x for x in xs if x is not None]))
    sonuc = {"n": n, "SARI": ort(sari_l), "KBKO": ort(kb_l),
             "KBKO_tam_korunan_oran": sum(x == 1.0 for x in kb_l) / n,
             "uydurma_orani": ort(uy_l),
             "Atesman_orijinal": ort(at_o), "Atesman_altin_sade": ort(at_g), "Atesman_tahmin": ort(at_t)}
    sonuc.update(etiket_skorlari(tahmin_kritik, [r["kritik"] for r in kayitlar]))
    return sonuc, {"SARI": sari_l, "KBKO": kb_l, "uydurma": uy_l}
