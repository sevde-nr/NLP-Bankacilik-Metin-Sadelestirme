"""E1 Colab defterini (3B QLoRA, veri v1) uretir. Egitim baslatmaz.

Istem ve sohbet bicimi V1 motorundan (bankacilik_motoru.py) okunur; elle
kopyalanmaz. Defter Drive'a yalnizca train.jsonl ve val.jsonl bekler.
"""
import ast
import hashlib
import json

from pathlib import Path

BASE = Path(__file__).resolve().parent
V1 = BASE.parent / "bankacilik_motoru.py"
VERI = BASE.parent.parent / "01_Orijinal_Proje" / "nlp_proje_v2" / "nlp_proje"
CIKTI = BASE / "colab" / "E1_qlora_3b.ipynb"
REVIZYON = "aa8e72537993ba99e69dfaafa59ed015b17504d1"


def v1_kaynak():
    kaynak = V1.read_text(encoding="utf-8").lstrip("\ufeff")
    agac = ast.parse(kaynak)
    parcalar = []
    for d in agac.body:
        if (isinstance(d, ast.Assign) and getattr(d.targets[0], "id", None) == "SISTEM") or (
                isinstance(d, ast.FunctionDef) and d.name in ("hedef", "mesajlar")):
            parcalar.append(ast.get_source_segment(kaynak, d))
    ns = {"json": json}
    exec("\n\n".join(parcalar), ns)
    return "\n\n\n".join(parcalar), hashlib.sha256(ns["SISTEM"].encode()).hexdigest()


def sha(ad):
    return hashlib.sha256((VERI / ad).read_bytes()).hexdigest()


def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")}


def kod(s):
    return {"cell_type": "code", "metadata": {}, "execution_count": None,
            "outputs": [], "source": s.strip("\n")}


def hucreler():
    v1_kod, sistem_sha = v1_kaynak()
    return [
md(f"""
# E1: Qwen2.5-3B-Instruct, QLoRA, veri v1 (ücretsiz Colab T4)

**Amaç:** Mevcut veriyle QLoRA eğitimi. Temel model 4 bit (NF4) yüklenir; yerel çıkarım da NF4 kullandığı için eğitim ve kullanım aynı biçimde olur.
Yerel ölçüm: mevcut LoRA adaptörü NF4'te val loss 0,573, eğitim logunda 0,527.

**Değişmeyenler (orijinal eğitimle aynı):** sistem istemi, sohbet şablonu, etiket maskesi, LoRA r=16 / alpha=32 / dropout 0,05 / 7 hedef katman,
lr 2e-4, 3 epoch, etkin batch 16, cosine, warmup 0,05, seed 42, maksimum uzunluk 2048, en iyi epoch val loss ile.

**Değişenler:** temel model NF4 + çift quantization + FP16 hesap (T4 BF16 desteklemez), kütüphaneler yerel ortamla aynı sürümlerde.
Tam liste: `E1_TEKNIK_FARKLAR.md`.

**Güvenlik kontrolleri:** yalnızca LoRA A/B parametreleri eğitilir (model ve optimizer düzeyinde doğrulanır); eğitim öncesi
kayıp NaN/Inf ise eğitim başlatılmaz; kayıp veya gradyan NaN/Inf olursa eğitim durur ve sonuç üretilmez; eksik veya bozuk
checkpoint (FP16'da `scaler.pt` dahil) atlanır ve `EKSIK_` önekiyle ayrılır (silinmez); kuru çalışmada doğrulama loss'u
eğitimden önce ve sonra ölçülür.

**Kurallar:**
- Drive'a yalnızca `train.jsonl` ve `val.jsonl` yüklenir. **Test kümesi yüklenmez ve kullanılmaz.**
- Önce `KURU_CALISMA = True` ile 3 adımlık deneme ve iki doğrulama ölçümü yapılır (yaklaşık 15-20 dk). Sorun yoksa `False` yapılıp asıl eğitim başlatılır.
- Oturum koparsa defter baştan çalıştırılır; eğitim Drive'daki son checkpoint'ten devam eder.

**Drive düzeni:** `MyDrive/NLP_E1/veri/` (girdi), `MyDrive/NLP_E1/ckpt/` (checkpoint), `MyDrive/NLP_E1/sonuc/` (adaptör ve loglar).
Toplam yaklaşık 2 GB alan gerekir.
"""),
kod("""
# 1. GPU ve Drive
import subprocess
print(subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'],
                     capture_output=True, text=True).stdout)
from google.colab import drive
drive.mount('/content/drive')
"""),
kod("""
# 2. Kütüphaneler: yerel ortamla aynı sürümler. Kurulumdan sonra çalışma zamanını
# yeniden başlatmak gerekmez; bu hücre hiçbir kütüphaneyi içe aktarmadan önce çalışır.
!pip -q install "transformers==5.27.1" "peft==0.18.0" "accelerate==1.16.0" "bitsandbytes==0.51.0"
"""),
kod(f"""
# 3. Ayarlar
import hashlib, json, os, random, shutil, time, glob
from pathlib import Path

KURU_CALISMA = True            # True: 3 adımlık deneme. Asıl eğitim için False yap.

KOK = Path('/content/drive/MyDrive/NLP_E1')
VERI = KOK / 'veri'
CKPT = KOK / ('ckpt_kuru' if KURU_CALISMA else 'ckpt')
SONUC = KOK / ('sonuc_kuru' if KURU_CALISMA else 'sonuc')
for p in (VERI, CKPT, SONUC):
    p.mkdir(parents=True, exist_ok=True)

MODEL_ADI = 'Qwen/Qwen2.5-3B-Instruct'
REVIZYON = '{REVIZYON}'   # yerel hf_cache ile aynı ağırlıklar
MAKS_UZUNLUK = 2048
EPOCH = 3
LR = 2e-4
LORA_R = 16
SEED = 42
ETKIN_BATCH = 16

# v1 veri dosyalarının SHA-256 değerleri (yerelde hesaplandı)
BEKLENEN_SHA = {{'train.jsonl': '{sha("train.jsonl")}',
                'val.jsonl': '{sha("val.jsonl")}'}}

assert not list(VERI.glob('*test*')), 'Test dosyası bu klasöre konmamalı.'
for ad, h in BEKLENEN_SHA.items():
    gercek = hashlib.sha256((VERI / ad).read_bytes()).hexdigest()
    assert gercek == h, f'{{ad}} beklenen dosya değil: {{gercek}}'

def oku(ad):
    with open(VERI / ad, encoding='utf-8') as f:
        return [json.loads(s) for s in f if s.strip()]

train, val = oku('train.jsonl'), oku('val.jsonl')
assert (len(train), len(val)) == (231, 50)
print('veri doğrulandı:', len(train), len(val))
"""),
kod(f"""
# 4. Sistem istemi ve sohbet biçimi: yerel V1 motorundan otomatik kopyalandı.
{v1_kod}


assert hashlib.sha256(SISTEM.encode()).hexdigest() == '{sistem_sha}', 'Sistem istemi yerel motordan farklı.'
"""),
kod("""
# 5. Tokenizer ve eğitim örnekleri (orijinal defterdeki SFTVeri ile aynı maske)
import numpy as np, torch
from transformers import AutoTokenizer

random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
tok = AutoTokenizer.from_pretrained(MODEL_ADI, revision=REVIZYON)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

def ornek(r):
    istem = tok.apply_chat_template(mesajlar(r['orijinal']), tokenize=False, add_generation_prompt=True)
    tam = tok.apply_chat_template(mesajlar(r['orijinal'], hedef(r)), tokenize=False)
    assert tam.startswith(istem), 'Sohbet şablonu beklenenden farklı'
    i_ids = tok(istem, add_special_tokens=False)['input_ids']
    c_ids = tok(tam[len(istem):], add_special_tokens=False)['input_ids']
    ids = i_ids + c_ids
    assert len(ids) <= MAKS_UZUNLUK, f"{r['id']}: {len(ids)} token, kesilirdi"
    return {'input_ids': ids, 'labels': [-100] * len(i_ids) + c_ids}

class Veri(torch.utils.data.Dataset):
    def __init__(self, kayitlar):
        self.o = [ornek(r) for r in kayitlar]
    def __len__(self):
        return len(self.o)
    def __getitem__(self, i):
        return self.o[i]

def topla(b):
    m = max(len(x['input_ids']) for x in b)
    return {
        'input_ids': torch.tensor([x['input_ids'] + [tok.pad_token_id] * (m - len(x['input_ids'])) for x in b]),
        'labels': torch.tensor([x['labels'] + [-100] * (m - len(x['labels'])) for x in b]),
        'attention_mask': torch.tensor([[1] * len(x['input_ids']) + [0] * (m - len(x['input_ids'])) for x in b])}

tr_veri, va_veri = Veri(train), Veri(val)
uz = [len(x['input_ids']) for x in tr_veri.o + va_veri.o]
print('en uzun:', max(uz), 'token | ortalama:', int(np.mean(uz)))
"""),
kod("""
# 6. Model: NF4 temel + LoRA (QLoRA)
# prepare_model_for_kbit_training KULLANILMAZ: 4 bit olmayan katmanları (gömme, norm) FP32'ye çevirir.
# Orijinal eğitim ve yerel çıkarım bu katmanları 16 bit kullanır; aynı kalmaları için orijinal defterin yöntemi uygulanır.
from transformers import AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model

q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                       bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
temel = AutoModelForCausalLM.from_pretrained(
    MODEL_ADI, revision=REVIZYON, quantization_config=q, dtype=torch.float16,
    device_map={'': 0}, attn_implementation='sdpa')
temel.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
temel.enable_input_require_grads()
model = get_peft_model(temel, LoraConfig(
    r=LORA_R, lora_alpha=2 * LORA_R, lora_dropout=0.05, task_type='CAUSAL_LM',
    target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj']))
model.print_trainable_parameters()
egitilen = {p.dtype for p in model.parameters() if p.requires_grad}
donuk_16 = {p.dtype for n, p in model.named_parameters() if not p.requires_grad and 'embed' in n}
print('eğitilen parametre tipi:', egitilen, '| gömme tipi:', donuk_16)
assert egitilen == {torch.float32}, 'LoRA ağırlıkları FP32 olmalı (FP16 eğitimde gradyan ölçekleme için)'
# Yalnızca LoRA A/B matrisleri eğitilir; 4 bit temel, gömme, norm ve lm_head donuk kalmalı.
egitilen_adlar = [n for n, p in model.named_parameters() if p.requires_grad]
lora_disi = [n for n in egitilen_adlar if '.lora_A.' not in n and '.lora_B.' not in n]
assert not lora_disi, f'LoRA dışı eğitilen parametre: {lora_disi[:5]}'
beklenen_tensor = temel.config.num_hidden_layers * 7 * 2   # katman x 7 hedef x (A, B)
assert len(egitilen_adlar) == beklenen_tensor, f'{len(egitilen_adlar)} LoRA tensörü, {beklenen_tensor} bekleniyordu'
for n, p in model.named_parameters():
    if '.lora_A.' in n:
        assert p.shape[0] == LORA_R, f'{n}: {tuple(p.shape)}'
    elif '.lora_B.' in n:
        assert p.shape[1] == LORA_R, f'{n}: {tuple(p.shape)}'
print('eğitilen: yalnızca LoRA |', len(egitilen_adlar), 'tensör |',
      f'{sum(p.numel() for p in model.parameters() if p.requires_grad):,}', 'parametre')
print('GPU bellek:', round(torch.cuda.memory_allocated() / 2**30, 2), 'GB')
"""),
kod("""
# 7. Eğitim ayarları, epoch sonu adaptör kaydı ve kaldığı yerden devam
import math
from transformers import Trainer, TrainingArguments, TrainerCallback

DURUM = {'durdu': None}

class SayiKoruma(TrainerCallback):
    # Kayıp veya doğrulama kaybı NaN/Inf olursa eğitimi hemen durdurur ve o adımda kayıt almaz.
    # FP16'da gradyan ölçekleyici taşan adımı atlar; tek bir NaN/Inf gradyan normu bu yüzden normaldir.
    # Art arda 3 adımda gradyan normu NaN/Inf ise eğitim durdurulur.
    def __init__(self):
        self.ardisik = 0
    def _dur(self, control, neden):
        DURUM['durdu'] = neden
        control.should_training_stop = True
        control.should_save = False
        print('EĞİTİM DURDURULDU:', neden)
    def on_log(self, args, state, control, logs=None, **kw):
        logs = logs or {}
        for a in ('loss', 'eval_loss'):
            if a in logs and not math.isfinite(float(logs[a])):
                return self._dur(control, f'adım {state.global_step}: {a}={logs[a]}')
        if 'grad_norm' in logs:
            self.ardisik = 0 if math.isfinite(float(logs['grad_norm'])) else self.ardisik + 1
            if self.ardisik >= 3:
                self._dur(control, f'adım {state.global_step}: 3 ardışık NaN/Inf gradyan normu')

class LoraOptimizerKontrol(TrainerCallback):
    # Eğitim başlamadan optimizer'daki parametrelerin tam olarak LoRA parametreleri olduğunu doğrular.
    # transformers 5.27.1: optimizer ve devam durumu on_train_begin'den önce hazırlanır.
    def on_train_begin(self, args, state, control, optimizer=None, **kw):
        assert optimizer is not None, 'optimizer oluşturulmamış'
        opt = {id(p) for g in optimizer.param_groups for p in g['params']}
        lora = {id(p) for n, p in model.named_parameters() if '.lora_A.' in n or '.lora_B.' in n}
        assert opt == lora, f'optimizer {len(opt)} / LoRA {len(lora)} tensör: kümeler farklı'
        print('optimizer kontrolü: yalnızca', len(opt), 'LoRA tensörü')

class EpochKaydi(TrainerCallback):
    \"\"\"Her değerlendirmede o anki adaptörü ve val loss'u Drive'a yazar.
    Checkpoint'ler en fazla 2 tane tutulur; en iyi epoch buradan seçilir.\"\"\"
    def on_evaluate(self, args, state, control, metrics=None, model=None, **kw):
        if KURU_CALISMA or DURUM['durdu'] or metrics is None or 'eval_loss' not in metrics:
            return
        if not math.isfinite(metrics['eval_loss']):
            return
        e = round(state.epoch)
        hedef_k = SONUC / f'adapter_epoch{e}'
        model.save_pretrained(hedef_k)
        (hedef_k / 'eval.json').write_text(json.dumps(
            {'epoch': state.epoch, 'adim': state.global_step, 'eval_loss': metrics['eval_loss']}))
        print(f'epoch {e}: eval_loss={metrics["eval_loss"]:.4f} -> {hedef_k}')

args = TrainingArguments(
    output_dir=str(CKPT), seed=SEED, data_seed=SEED,
    num_train_epochs=EPOCH, max_steps=3 if KURU_CALISMA else -1,
    per_device_train_batch_size=1, per_device_eval_batch_size=1,
    gradient_accumulation_steps=ETKIN_BATCH, learning_rate=LR,
    lr_scheduler_type='cosine', optim='adamw_torch_fused',
    warmup_steps=0.05,   # 1'den küçük değer oran demektir (eski warmup_ratio=0.05 ile aynı hesap)
    fp16=True, bf16=False, logging_steps=1, logging_nan_inf_filter=False,
    eval_strategy='no' if KURU_CALISMA else 'epoch',
    save_strategy='steps', save_steps=1 if KURU_CALISMA else 5, save_total_limit=2,
    gradient_checkpointing=True, gradient_checkpointing_kwargs={'use_reentrant': False},
    report_to='none', remove_unused_columns=False)

trainer = Trainer(model=model, args=args, train_dataset=tr_veri, eval_dataset=va_veri,
                  data_collator=topla, callbacks=[LoraOptimizerKontrol(), SayiKoruma(), EpochKaydi()])

import struct, zipfile
GEREKLI = ('adapter_model.safetensors', 'adapter_config.json', 'optimizer.pt',
           'scheduler.pt', 'trainer_state.json', 'rng_state.pth')
if args.fp16:
    # transformers 5.27.1: FP16 + CUDA'da gradyan ölçekleyici her checkpoint'e scaler.pt olarak yazılır.
    # Devamda dosya yoksa Trainer bunu sessizce atlar ve ölçek baştan başlar; bu yüzden zorunludur.
    GEREKLI += ('scaler.pt',)

def safetensors_saglam(f):
    # Başlık okunur; dosya boyu başlıktaki son veri ofsetiyle tam eşleşmeli (yarım yazılmış dosya yakalanır).
    with open(f, 'rb') as h:
        n = struct.unpack('<Q', h.read(8))[0]
        bas = json.loads(h.read(n))
    son = max((v['data_offsets'][1] for k, v in bas.items() if k != '__metadata__'), default=0)
    return f.stat().st_size == 8 + n + son

def torch_zip_saglam(f):
    # torch.save çıktısı zip arşividir; testzip her parçanın CRC'sini denetler, nesneleri açmaz.
    with zipfile.ZipFile(f) as z:
        return z.testzip() is None

def checkpoint_tam_mi(p):
    eksik = [a for a in GEREKLI if not (p / a).is_file() or (p / a).stat().st_size == 0]
    if not eksik:
        for a in GEREKLI:
            f = p / a
            try:
                if a.endswith('.json'):
                    json.loads(f.read_text())
                    saglam = True
                elif a.endswith('.safetensors'):
                    saglam = safetensors_saglam(f)
                else:
                    saglam = torch_zip_saglam(f)
            except (OSError, ValueError, KeyError, TypeError, struct.error, zipfile.BadZipFile):
                saglam = False
            if not saglam:
                eksik.append(f'{a} bozuk')
    if not eksik:
        try:
            adim = json.loads((p / 'trainer_state.json').read_text())['global_step']
            if adim != int(p.name.split('-')[1]):
                eksik.append(f'trainer_state adımı {adim}')
        except (ValueError, KeyError) as e:
            eksik.append(f'trainer_state okunamadı: {e}')
    return eksik

son = None
for p in sorted(CKPT.glob('checkpoint-*'), key=lambda p: int(p.name.split('-')[1]), reverse=True):
    if not p.name.split('-')[1].isdigit():
        continue
    eksik = checkpoint_tam_mi(p)
    if not eksik:
        son = p
        break
    # Silinmez; ayrılır. Devam ve otomatik temizleme bu klasörü görmez.
    hedef_e = p.with_name('EKSIK_' + p.name)   # 'checkpoint-' ile başlamaz: otomatik temizlik silmez
    p.rename(hedef_e)
    print('EKSİK CHECKPOINT atlandı:', p.name, eksik, '->', hedef_e.name)
print('devam edilecek checkpoint:', son.name if son else 'yok, baştan')
"""),
kod("""
# 8. Eğitim (oturum koparsa defteri baştan çalıştırın; kaldığı yerden sürer)
# Kuru çalışmada: doğrulama loss'u eğitimden önce ve sonra ölçülür.
# Eğitimden önceki değer temel modeli ölçer (LoRA başlangıçta etkisizdir). Yerel ölçüm (NF4, FP16,
# adaptörsüz, aynı 50 kayıt) 0,8912 idi; büyük fark kurulumda bir sorun olduğunu gösterir.
YEREL_TEMEL_LOSS = 0.8912

# Eğitim öncesi kayıp kontrolü (her çalıştırmada): ilk 4 train örneğinde ileri geçiş, FP16 autocast.
# NaN/Inf ise eğitim başlatılmaz. Not: devam eden eğitimde checkpoint ağırlıkları train() içinde yüklenir;
# bu kontrol kurulumu (temel + başlangıç LoRA) ölçer, devamdaki ilk adımı SayiKoruma denetler.
def on_kayip(n=4):
    model.eval()
    kayiplar = []
    with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16):
        for i in range(min(n, len(tr_veri))):
            b = {k: v.to('cuda') for k, v in topla([tr_veri[i]]).items()}
            kayiplar.append(float(model(**b).loss))
    model.train()
    return kayiplar

on = on_kayip()
print('eğitim öncesi kayıp (4 train örneği):', [round(x, 4) for x in on])
if not all(math.isfinite(x) for x in on):
    DURUM['durdu'] = f'eğitim öncesi kayıp NaN/Inf: {on}'
    raise RuntimeError('EĞİTİM ENGELLENDİ: ' + DURUM['durdu'])

if KURU_CALISMA:
    t = time.time()
    once = trainer.evaluate()['eval_loss']
    print(f'doğrulama loss (eğitim öncesi): {once:.4f} | yerel temel: {YEREL_TEMEL_LOSS} | süre {(time.time() - t) / 60:.1f} dk')
    if not math.isfinite(once):
        DURUM['durdu'] = f'eğitim öncesi doğrulama loss {once}'
        raise RuntimeError('EĞİTİM ENGELLENDİ: ' + DURUM['durdu'])
    if abs(once - YEREL_TEMEL_LOSS) > 0.02:
        print('UYARI: yerel ölçümden 0,02 den fazla fark var; asıl eğitimden önce nedeni incelenmeli.')

t = time.time()
trainer.train(resume_from_checkpoint=str(son) if son else None)
print(f'süre: {(time.time() - t) / 60:.1f} dk | GPU tepe: {torch.cuda.max_memory_allocated() / 2**30:.2f} GB')

if KURU_CALISMA and not DURUM['durdu']:
    sonra = trainer.evaluate()['eval_loss']
    print(f'doğrulama loss (3 adım sonra): {sonra:.4f} | fark: {sonra - once:+.4f}')
    if not math.isfinite(sonra):
        DURUM['durdu'] = 'kuru çalışma sonrası doğrulama loss NaN/Inf'
"""),
kod("""
# 9. Sonuç: log, en iyi epoch ve teslim edilecek adaptör
log = [x for x in trainer.state.log_history if 'loss' in x or 'eval_loss' in x]
(SONUC / 'egitim_log_e1.json').write_text(json.dumps(log, indent=1))

if DURUM['durdu']:
    print('SONUÇ ÜRETİLMEDİ. Neden:', DURUM['durdu'])
    print('Log Drive da:', SONUC / 'egitim_log_e1.json', '| Ayarları değiştirmeden önce logu paylaşın.')
elif KURU_CALISMA:
    print('Kuru çalışma tamam. Kayıplar:', [round(x['loss'], 4) for x in log if 'loss' in x])
    print('Sorun yoksa 3. hücrede KURU_CALISMA = False yapıp defteri baştan çalıştırın.')
else:
    epochlar = sorted(((json.loads((p / 'eval.json').read_text()), p)
                       for p in SONUC.glob('adapter_epoch*')),
                      key=lambda x: x[0]['epoch'])
    assert len(epochlar) == EPOCH, f'{len(epochlar)} epoch kaydı var, {EPOCH} bekleniyordu'
    for e, p in epochlar:
        for a in ('adapter_model.safetensors', 'adapter_config.json'):
            assert (p / a).is_file() and (p / a).stat().st_size > 0, f'{p.name}/{a} eksik'
        assert math.isfinite(e['eval_loss']), f'{p.name}: eval_loss {e["eval_loss"]}'
    for e, p in epochlar:
        print(p.name, round(e['eval_loss'], 4))
    en_iyi = min(epochlar, key=lambda x: x[0]['eval_loss'])
    hedef_k = SONUC / 'adapter_e1_qlora'
    if hedef_k.exists():
        shutil.rmtree(hedef_k)
    shutil.copytree(en_iyi[1], hedef_k)
    agirlik = (hedef_k / 'adapter_model.safetensors').read_bytes()
    (hedef_k / 'E1_BILGI.json').write_text(json.dumps({
        'deney': 'E1', 'temel': MODEL_ADI, 'revizyon': REVIZYON, 'yontem': 'QLoRA NF4 double-quant fp16',
        'veri_sha256': BEKLENEN_SHA, 'en_iyi': en_iyi[0],
        'tum_epochlar': [e for e, _ in epochlar],
        'adapter_sha256': hashlib.sha256(agirlik).hexdigest()}, indent=1, ensure_ascii=False))
    shutil.make_archive(str(KOK / 'E1_sonuc'), 'zip', SONUC, 'adapter_e1_qlora')
    print('Teslim:', hedef_k, '| zip:', KOK / 'E1_sonuc.zip')
"""),
md("""
**Sonraki adım (yerelde):** `E1_sonuc.zip` ve `egitim_log_e1.json` indirilip `05_Nihai_Sonuclar` altında **yeni bir klasöre** açılır.
Mevcut `adapter_tam` değiştirilmez. Değerlendirme: aynı 15 pilot kaydında körleme okuma ve önceden sabit 11/15 ölçütü.
"""),
    ]


def main():
    nb = {"cells": hucreler(), "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                       "kernelspec": {"name": "python3", "display_name": "Python 3"}}}
    for c in nb["cells"]:
        c["source"] = c["source"].splitlines(keepends=True)
    CIKTI.parent.mkdir(exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:  # uretilen dosya; kaynak bu betiktir
        json.dump(nb, f, ensure_ascii=False, indent=1)
    print("DEFTER:", CIKTI)


if __name__ == "__main__":
    main()
