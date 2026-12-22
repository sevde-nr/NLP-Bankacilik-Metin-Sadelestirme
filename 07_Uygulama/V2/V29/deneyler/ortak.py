"""Deneylerin ortak yollari. test.jsonl bilerek tanimlanmadi."""
import json, os, sys
from pathlib import Path
V29 = Path(__file__).resolve().parent.parent
V2 = V29.parent
KOK = Path(os.environ.get("NLP_KOK", V2.parent.parent))
VERI = KOK / "01_Orijinal_Proje/nlp_proje_v2/nlp_proje"
for p in (V2, V29):
    sys.path.insert(0, str(p))
E3 = V2 / "olcum_v25/e3"
MODELLER = ("mevcut", "e1", "e2", "e3")

def satirlar(p):
    return [json.loads(s) for s in Path(p).read_text(encoding="utf-8-sig").splitlines() if s.strip()]

def oku(ad):
    if ad not in ("train", "val"):
        raise ValueError("Gelistirmede yalnizca train ve val kullanilir.")
    return satirlar(VERI / f"{ad}.jsonl")

def pilot():
    """{model: {id: ham}}"""
    return {m: {int(r["id"]): r for r in satirlar(E3 / f"uretim_pilot_{m}_nf4_fp16_ceza-1.05_istem-egitim_fs0_bs4.jsonl")} for m in MODELLER}

def kararlar():
    return json.loads((E3 / "e3_karsilastirma.json").read_text(encoding="utf-8-sig"))["kayit_kararlari"]

def yaz(ad, veri):
    p = V29 / "sonuclar" / ad
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    return p
