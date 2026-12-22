import os
import json
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
os.environ["HF_HOME"] = str(ROOT / "hf_cache")
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel
from metrikler import cikti_ayristir, kbko, uydurma_orani
MAKS_YENI_TOKEN = 1400
MODEL_ADI = "Qwen/Qwen2.5-3B-Instruct"
ADAPTER = ROOT / "05_Nihai_Sonuclar" / "nlp_sonuclar_tum (1)" / "sonuclar_3b" / "adapter_tam"

def yukle():
    global tok
    tok = AutoTokenizer.from_pretrained(MODEL_ADI, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
    base = AutoModelForCausalLM.from_pretrained(MODEL_ADI, quantization_config=q, device_map={"":0}, dtype=torch.float16, low_cpu_mem_usage=True, local_files_only=True, use_kernels=False, attn_implementation="eager")
    return PeftModel.from_pretrained(base, str(ADAPTER), is_trainable=False, local_files_only=True).eval()

SISTEM = '''Sen Türkçe bankacılık metinlerini sadeleştiren ve kritik bilgileri çıkaran bir asistansın.

Sadeleştirme kuralları:
- Anlamı birebir koru; bilgi ekleme, yorum yapma, hiçbir bilgiyi atlama.
- Sayı, oran, tutar, tarih, süre, telefon, internet adresi ve kanun/madde numaralarını AYNEN yaz.
- "en az, en geç, en fazla, azami, asgari, yalnızca, sadece, hariç, ve/veya, müteselsil" gibi niteleyicileri koru.
- Kesinlik derecesini değiştirme: "-ecektir" (kesin), "-ebilir" (ihtimal/yetki), "kabul eder/beyan eder/taahhüt eder" (beyan) birbirine dönüşmesin.
- Hak, yükümlülük ve kısıtlamanın kime ait olduğunu değiştirme.
- Uzun cümleleri böl, edilgen ve ağır hukuki ifadeleri sadeleştir; gerekli terimleri koruyup gerekirse parantez içinde açıkla.

Kritik bilgi başlıkları (yalnızca metinde bilgisi olanları kullan):
islem, kosul, sure, tutar_oran, yukumluluk, hak_yetki, kisitlama_yasak, sonuc

Çıktıyı YALNIZCA şu JSON biçiminde ver:
{"sadelestirilmis_metin": "...", "kritik_bilgiler": {"islem": ["..."], "kosul": ["..."]}}'''

def hedef(r):
    return json.dumps({'sadelestirilmis_metin': r['sade'], 'kritik_bilgiler': r['kritik']}, ensure_ascii=False)

def mesajlar(orijinal, cevap=None, ornekler=None):
    m = [{'role': 'system', 'content': SISTEM}]
    for o in (ornekler or []):
        m += [{'role': 'user', 'content': o['orijinal']}, {'role': 'assistant', 'content': hedef(o)}]
    m.append({'role': 'user', 'content': orijinal})
    if cevap is not None:
        m.append({'role': 'assistant', 'content': cevap})
    return m


@torch.no_grad()
def uret(model, kayitlar, ornekler=None, bs=8, ornekleme=False, sicaklik=0.7):
    model.eval(); tok.padding_side = 'left'
    ciktilar = []
    for i in range(0, len(kayitlar), bs):
        grup = kayitlar[i:i + bs]
        istemler = [tok.apply_chat_template(mesajlar(r['orijinal'], ornekler=ornekler),
                                            tokenize=False, add_generation_prompt=True) for r in grup]
        enc = tok(istemler, return_tensors='pt', padding=True, add_special_tokens=False).to(model.device)
        kw = dict(max_new_tokens=MAKS_YENI_TOKEN, pad_token_id=tok.pad_token_id)
        kw.update(dict(do_sample=True, temperature=sicaklik, top_p=0.95) if ornekleme else dict(do_sample=False))
        g = model.generate(**enc, **kw)
        ciktilar += tok.batch_decode(g[:, enc['input_ids'].shape[1]:], skip_special_tokens=True)
    return ciktilar


def guvenlik_puani(r, ham):
    s, k = cikti_ayristir(ham)
    if s is None or k is None:
        return -1.0
    return kbko(r['orijinal'], s)[0] - uydurma_orani(r['orijinal'], s)[0]

def anlam_korumali(model, kayitlar, ilk_ciktilar, deneme=4):
    son, rapor = list(ilk_ciktilar), []
    for i, (r, c) in enumerate(zip(kayitlar, ilk_ciktilar)):
        p0 = guvenlik_puani(r, c)
        if p0 == 1.0:
            continue
        adaylar = uret(model, [r] * deneme, ornekleme=True, bs=1) + [c]
        en_iyi = max(adaylar, key=lambda x: guvenlik_puani(r, x))
        p1 = guvenlik_puani(r, en_iyi); son[i] = en_iyi
        s, _ = cikti_ayristir(en_iyi)
        rapor.append({'id': r['id'], 'ilk_puan': round(p0, 3), 'son_puan': round(p1, 3),
                      'insan_kontrolu_gerekli': p1 < 1.0,
                      'kalan_eksik': kbko(r['orijinal'], s or '')[1],
                      'kalan_uydurma': uydurma_orani(r['orijinal'], s or '')[1]})
    return son, rapor


def sadelestir(model, metin, deneme=4):
    r = {"orijinal": metin, "id": 0}
    ilk = uret(model, [r], bs=1)[0]
    sonuc, rapor = anlam_korumali(model, [r], [ilk], deneme=deneme)
    s, k = cikti_ayristir(sonuc[0])
    return {"sadelestirilmis_metin": s, "kritik_bilgiler": k, "KBKO": kbko(metin, s or "")[0], "eksik": kbko(metin, s or "")[1], "uydurma": uydurma_orani(metin, s or "")[1], "insan_kontrolu_gerekli": guvenlik_puani(r, sonuc[0]) < 1.0, "yeniden_uretim_raporu": rapor, "ham": sonuc[0]}

if __name__ == "__main__":
    torch.manual_seed(42)
    model = yukle()
    print("MODEL YUKLENDI")
    metin = "Tüketici, kredi sözleşmesinin akdedildiği tarihten itibaren 14 gün içerisinde herhangi bir gerekçe göstermeksizin ve cezai şart ödemeksizin sözleşmeden cayma hakkına sahiptir."
    t = time.time()
    print(json.dumps(sadelestir(model, metin), ensure_ascii=False, indent=2))
    print("Sure:", round(time.time()-t, 2), "sn")
    print("GPU maksimum GB:", round(torch.cuda.max_memory_allocated()/1024**3, 2))
