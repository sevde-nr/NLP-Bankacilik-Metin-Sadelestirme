"""Veri v2 araclari icin ortak islevler. Test kumesi okunmaz."""
import csv, hashlib, itertools, json, sys
from pathlib import Path
KOK = Path(__file__).resolve().parents[2]
V2K = KOK / "07_Uygulama" / "V2"
sys.path.insert(0, str(V2K)); sys.path.insert(0, str(V2K.parent))
import gelistirme_pilotu_v25 as g          # oku(): yalnizca train/val
import veri_denetimi as vd
import veri_denetimi_bicim as vb
VERI1 = g.VERI
CIKTI = KOK / "10_Veri_Surumleri"
ONCELIK = ["kisitlama_yasak", "yukumluluk", "hak_yetki", "tutar_oran", "sure", "kosul", "sonuc", "islem"]
ALANLAR = ["id", "banka", "kategori", "grup", "orijinal", "sade", "kritik"]

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def v1_sha(): return {b: sha(VERI1 / f"{b}.jsonl") for b in ("train", "val")}
def yaz_jsonl(p, kayitlar):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kayitlar), encoding="utf-8")
def oku_jsonl(p): return [json.loads(s) for s in Path(p).read_text(encoding="utf-8").splitlines() if s.strip()]

import re
from sayi_normalizasyonu import tr_lower
NEG = re.compile(r"\b(\w{2,}?)(?:m[ae]z|m[ae]m[ıi]ş|m[ae]m[ae]|m[ae]d[ıi]|m[ae]y[ae]n|m[ae]y[ae]c[ae]k|m[ae]d[ae]n|m[ae]ks[ıi]z[ıi]n)\w*|\b(\w{3,}s[ıiuü]z)\b|\b(değil|yok|hariç|dışında|olmadıkça|aksi|haricinde)\w*")
def neg(t):
    """Olumsuzluk/istisna imzasi: olumsuz kelimelerin ilk 4 harfi ve istisna isaretleri."""
    return frozenset((m.group(1) or m.group(2) or m.group(3))[:4] for m in NEG.finditer(tr_lower(t)))

def d3_tekrar_temizle(kritik):
    """Guvenli tekrar temizligi (kilavuz 4.1-4.2): bir bilgi, daha ozgul baslikta
    kokleri kendisini tamamen kapsayan bir bilgi varsa silinir. Metin tasinmaz,
    yeniden yazilmaz; 'islem' konu basligi olarak dokunulmaz. Kapsanmayan tekrar
    silinmez, inceleme listesine yazilir."""
    ogeler = [(b, i, x, vb.kok(x)) for b in kritik for i, x in enumerate(kritik[b])]
    sil = set()
    for (b1, i1, x1, k1), (b2, i2, x2, k2) in itertools.permutations(ogeler, 2):
        if b1 == "islem" or not k1 or (b1, i1) in sil or (b2, i2) in sil:
            continue
        p1, p2 = ONCELIK.index(b1), ONCELIK.index(b2)
        if b2 == "kosul" and b1 != "kosul":   # kosul tam hukum tasiyorsa yanlis etiketlidir; elle incelenir
            continue
        if neg(x1) != neg(x2):   # olumsuzluk imzasi farkliysa silinmez (kokler olumsuzlugu ayiklar)
            continue
        if k1 <= k2 and (p2 < p1 or (b1 == b2 and (k1 < k2 or i2 < i1))):
            sil.add((b1, i1))
    yeni = {b: [x for i, x in enumerate(l) if (b, i) not in sil] for b, l in kritik.items()}
    return {b: l for b, l in yeni.items() if l}, sorted(sil)

def tekrar_say(kayitlar):
    s = [vb.satir(r) for r in kayitlar]
    return sum(x["tekrar_bilgi"] for x in s), sum(x["bilgi"] for x in s)

def uyari(o, s):
    from hukuki_kontrol import hukuki_kontrol
    from olumsuzluk_kontrolu import olumsuzluk_kontrolu
    from sayi_normalizasyonu import sayisal_kontrol
    return {"sayisal_yuksek": sum(u["onem"] == "yuksek" for u in sayisal_kontrol(o, s)["uyarilar"]),
            "hukuki_sorun": not hukuki_kontrol(o, s)["basarili"],
            "olumsuzluk_yuksek": sum(u["onem"] == "yuksek" for u in olumsuzluk_kontrolu(o, s)["uyarilar"])}
