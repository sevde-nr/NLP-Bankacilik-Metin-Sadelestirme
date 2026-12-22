"""Referans sade metne tek ve bilinen bir taraf/kip hatasi ekler."""
import re
BUYUK = lambda s: s[:1].upper() + s[1:]
CIFT = {"banka": "müşteri", "bankanın": "müşterinin", "bankaya": "müşteriye", "bankadan": "müşteriden", "bankayı": "müşteriyi"}
CIFT.update({v: k for k, v in list(CIFT.items())})

def _ilk(desen, yeni, m):
    y, n = re.subn(desen, yeni, m, count=1, flags=re.I)
    return y if n and y != m else None

def bozmalar(m):
    b = {}
    # Bankanin/musterinin yaptigi is digerine verilir (cumledeki ilk yalin/ilgi taraf).
    b["taraf_takas"] = _ilk(r"\b(banka|müşteri|bankanın|müşterinin)\b(?!\s+(?:şube|iletişim|hesab|kart))", lambda x: CIFT[x[0].lower()], m)
    b["kisi_siz_banka"] = _ilk(r"([^.;:]*?)(\w+[ae]bilir)siniz\b", lambda x: " Banka " + x[1].strip() + " " + x[2], m)
    b["kisi_banka_siz"] = _ilk(r"\bbanka\b(?!\s+(?:şube|iletişim|hesab|kart))([^.;:]*?\w+[ae]bilir)\b(?!siniz)", lambda x: x[1].strip() + "siniz", m)
    b["iyelik"] = _ilk(r"\b(hesab|kart|borc|kredi)[ıiu]n[ıiu]z", lambda x: "bankanın " + {"hesab": "hesabı", "kart": "kartı", "borc": "borcu", "kredi": "kredisi"}[x[1].lower()] + "n", m)
    b["yon_size"] = _ilk(r"\bsize\b", "bankaya", m)
    b["yon_sizden"] = _ilk(r"\bsizden\b", "bankadan", m)
    b["yon_banka"] = _ilk(r"\bbankaya\b", "size", m)
    b["yetki_zorunlu"] = _ilk(r"(\w+?)([ae])b[iı]lir(siniz)?\b", lambda x: re.sub(r"y$", "", x[1]) + ("meli" if x[2] == "e" else "malı") + (("siniz" if x[2] == "e" else "sınız") if x[3] else ("dir" if x[2] == "e" else "dır")), m)
    b["zorunlu_yetki"] = _ilk(r"\b(yükümlü|zorunda|mükellef)(dür|dır|tir)\b", "yetkilidir", m)
    b["yetki_kesin"] = _ilk(r"([ae])b[iı]lir\b", lambda x: "er" if x[1] == "e" else "ar", m)
    return {k: v for k, v in b.items() if v}
