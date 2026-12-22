"""V2 aday uretim motoru.

V1 motorundan (bankacilik_motoru.py) farklari:
- SDPA attention ve acikca acilan KV cache
- Surec basina tek model yuklemesi
- Toplu uretim; CUDA OOM durumunda daha kucuk toplu boyuta inme
- Uretim ayarlarinin acikca verilebilmesi (or. tekrar cezasi)
- Her aday icin token sayisi, EOS durumu ve sure kaydi

Sistem istemi, sohbet sablonu, temel model ve adaptor V1 ile aynidir.
"""

import sys
import time
import threading

from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# V1 ithalati HF_HOME ve cevrimdisi ortam degiskenlerini de ayarlar.
import bankacilik_motoru as v1

import torch


# Train/val hedeflerinde JSON uzunlugu kaynagin en fazla 3,83 kati.
# 5 kat ve 512 taban guvenlik payidir; V1 tavani (1400) korunur.
TOKEN_TABANI = 512
TOKEN_KATI = 5


@dataclass(frozen=True)
class UretimAyari:
    """None birakilan alanlarda modelin generation_config degeri gecerlidir.

    Qwen2.5-3B-Instruct varsayilani repetition_penalty=1.05 degeridir ve ceza
    istem tokenlarina da uygulanir; yani kaynak kelimelerin aynen
    kopyalanmasini zorlastirir. 1.0 bu cezayi kapatir.
    """

    ornekleme: bool = False
    sicaklik: float = 0.7
    top_p: float = 0.95
    top_k: int | None = None
    tekrar_cezasi: float | None = None
    toplu_boyut: int = 1
    maks_yeni_token: int | None = None
    tohum: int | None = None


@dataclass
class Motor:
    model: object
    tok: object
    ayar: dict


_kilit = threading.Lock()
_motor = None


def _quantization(yontem, hesap_tipi):
    if yontem == "nf4":
        return v1.BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=hesap_tipi
        )

    if yontem == "int8":
        return v1.BitsAndBytesConfig(load_in_8bit=True)

    raise ValueError(f"Bilinmeyen quantization: {yontem}")


def motor_yukle(attention="sdpa", quantization="nf4", hesap_tipi="fp16"):
    """Modeli ilk cagrida yukler, sonraki cagrilarda ayni nesneyi dondurur.

    Farkli ayarla ikinci yukleme 6 GB bellegi tasirabilecegi icin hatadir;
    once motor_bosalt() cagrilmalidir.
    """

    global _motor

    ayar = {
        "attention": attention,
        "quantization": quantization,
        "hesap_tipi": hesap_tipi
    }

    with _kilit:
        if _motor is not None:
            if _motor.ayar != ayar:
                raise RuntimeError(
                    "Model baska ayarla yuklu. Once motor_bosalt() cagirin."
                )
            return _motor

        tipler = {"fp16": torch.float16, "bf16": torch.bfloat16}

        if hesap_tipi not in tipler:
            raise ValueError(f"Bilinmeyen hesap tipi: {hesap_tipi}")

        tip = tipler[hesap_tipi]

        tok = v1.AutoTokenizer.from_pretrained(
            v1.MODEL_ADI, local_files_only=True
        )

        if tok.pad_token is None:
            tok.pad_token = tok.eos_token

        temel = v1.AutoModelForCausalLM.from_pretrained(
            v1.MODEL_ADI,
            quantization_config=_quantization(quantization, tip),
            device_map={"": 0},
            dtype=tip,
            low_cpu_mem_usage=True,
            local_files_only=True,
            use_kernels=False,
            attn_implementation=attention
        )

        model = v1.PeftModel.from_pretrained(
            temel,
            str(v1.ADAPTER),
            is_trainable=False,
            local_files_only=True
        ).eval()

        _motor = Motor(model, tok, ayar)
        return _motor


def motor_bosalt():
    global _motor

    with _kilit:
        _motor = None

    import gc
    gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def motora_cevir(model):
    """None: ortak motor. Motor: aynen. Diger: V1 yukle() ile gelen model."""

    if model is None:
        return motor_yukle()

    if isinstance(model, Motor):
        return model

    return Motor(model, v1.tok, {"attention": "disaridan"})


def eos_kimlikleri(motor):
    eos = motor.model.generation_config.eos_token_id

    if eos is None:
        eos = motor.tok.eos_token_id

    return {eos} if isinstance(eos, int) else set(eos)


def token_siniri(kaynak_token, ayar):
    if ayar.maks_yeni_token is not None:
        return ayar.maks_yeni_token

    return min(
        v1.MAKS_YENI_TOKEN,
        max(TOKEN_TABANI, TOKEN_KATI * kaynak_token)
    )


def eos_kes(tokenlar, eos):
    """(EOS dahil uretilen token sayisi, EOS ile bitti mi)"""

    for i, t in enumerate(tokenlar):
        if t in eos:
            return i + 1, True

    return len(tokenlar), False


def istem_kur(tok, metin, ornekler=None, sistem=None):
    mesajlar = v1.mesajlar(metin, ornekler=ornekler)

    if sistem is not None:
        mesajlar[0] = {"role": "system", "content": sistem}

    return tok.apply_chat_template(
        mesajlar, tokenize=False, add_generation_prompt=True
    )


def _es_zamanla():
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def _grup_uret(motor, istemler, ust_sinir, ayar):
    tok = motor.tok
    tok.padding_side = "left"

    enc = tok(
        istemler,
        return_tensors="pt",
        padding=True,
        add_special_tokens=False
    ).to(motor.model.device)

    kw = {
        "max_new_tokens": ust_sinir,
        "pad_token_id": tok.pad_token_id,
        "use_cache": True,
        "do_sample": ayar.ornekleme
    }

    if ayar.ornekleme:
        kw["temperature"] = ayar.sicaklik
        kw["top_p"] = ayar.top_p

        if ayar.top_k is not None:
            kw["top_k"] = ayar.top_k

    if ayar.tekrar_cezasi is not None:
        kw["repetition_penalty"] = float(ayar.tekrar_cezasi)

    _es_zamanla()
    t = time.perf_counter()

    with torch.inference_mode():
        g = motor.model.generate(**enc, **kw)

    _es_zamanla()
    sure = time.perf_counter() - t

    yeni = g[:, enc["input_ids"].shape[1]:]
    metinler = tok.batch_decode(yeni, skip_special_tokens=True)
    eos = eos_kimlikleri(motor)

    kayitlar = []

    for metin, satir in zip(metinler, yeni.tolist()):
        adet, bitti = eos_kes(satir, eos)
        kayitlar.append({
            "ham": metin,
            "token_sayisi": adet,
            "eos": bitti,
            "kesildi": not bitti,
            "token_siniri": ust_sinir
        })

    toplam = sum(k["token_sayisi"] for k in kayitlar)

    for k in kayitlar:
        k["grup_boyutu"] = len(istemler)
        k["grup_suresi_sn"] = round(sure, 3)
        k["sure_sn"] = round(sure / len(istemler), 3)
        k["grup_token_sn"] = round(toplam / sure, 3) if sure else None

    return kayitlar


def toplu_uret(motor, metinler, ayar=UretimAyari(), ornekler=None, sistem=None):
    """Her metin icin bir aday uretir; girdi sirasini korur.

    CUDA OOM durumunda toplu boyut yariya iner ve ayni grup yeniden
    denenir. Boyut 1 iken OOM olursa hata yukari iletilir.
    """

    if ayar.toplu_boyut < 1:
        raise ValueError("Toplu boyut en az 1 olmali.")

    if ayar.tohum is not None:
        torch.manual_seed(ayar.tohum)

    istemler = [
        istem_kur(motor.tok, m, ornekler, sistem) for m in metinler
    ]

    sinirlar = [
        token_siniri(
            len(motor.tok(m, add_special_tokens=False)["input_ids"]),
            ayar
        )
        for m in metinler
    ]

    boyut = ayar.toplu_boyut
    sonuc = []
    i = 0

    while i < len(istemler):
        oom = False

        try:
            grup = _grup_uret(
                motor,
                istemler[i:i + boyut],
                max(sinirlar[i:i + boyut]),
                ayar
            )
        except torch.cuda.OutOfMemoryError:
            if boyut == 1:
                raise
            oom = True

        # Bellek, hata nesnesi serbest kaldiktan sonra bosaltilir.
        if oom:
            torch.cuda.empty_cache()
            boyut = max(1, boyut // 2)
            continue

        sonuc += grup
        i += len(grup)

    return sonuc


def aday_uret(motor, metin, adet, ayar, ornekler=None, sistem=None):
    """Ayni metin icin adet kadar ornekleme adayi."""

    return toplu_uret(
        motor,
        [metin] * adet,
        replace(ayar, ornekleme=True),
        ornekler,
        sistem
    )
