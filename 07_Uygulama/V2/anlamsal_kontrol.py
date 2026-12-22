
import time
import torch

from functools import lru_cache
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)

from sayi_normalizasyonu import normalize_metin


MODEL_ID = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
MODEL_REVISION = "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c"

MAX_LENGTH = 512

# Gecici gelistirme esikleri.
# Dogrulama verileriyle daha sonra ayarlanacak.
CELISKI_ESIGI = 0.80
DESTEK_ESIGI = 0.80


@lru_cache(maxsize=1)
def modeli_yukle():

    torch.set_num_threads(4)

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        local_files_only=True
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        local_files_only=True
    ).to("cpu")

    model.eval()

    etiketler = {
        str(v).lower()
        for v in model.config.id2label.values()
    }

    if etiketler != {
        "entailment", "neutral", "contradiction"
    }:
        raise ValueError("Beklenmeyen NLI etiketleri.")

    return tokenizer, model


def nli_tahmin(kaynak, tahmin):

    if not kaynak.strip() or not tahmin.strip():
        return {
            "durum": "bos_metin",
            "skorlar": None
        }

    sonuc = _nli_hesapla(kaynak, tahmin)

    # Onbellekteki sozluk disariya verilmez; cagiran taraf
    # sonucu degistirse bile sonraki cagrilar etkilenmez.
    return {
        **sonuc,
        "skorlar": (
            dict(sonuc["skorlar"])
            if sonuc["skorlar"] is not None else None
        )
    }


@lru_cache(maxsize=4096)
def _nli_hesapla(kaynak, tahmin):
    """Ayni metin cifti ayni surecte yalnizca bir kez hesaplanir."""

    tokenizer, model = modeli_yukle()

    girdiler = tokenizer(
        kaynak,
        tahmin,
        return_tensors="pt",
        truncation=False,
        verbose=False
    )

    token_sayisi = girdiler["input_ids"].shape[-1]

    # Uzun metinler sessizce kesilmez.
    if token_sayisi > MAX_LENGTH:
        return {
            "durum": "uzun_metin",
            "token_sayisi": token_sayisi,
            "skorlar": None
        }

    with torch.inference_mode():

        logits = model(**girdiler).logits

        # Sayisal hassasiyet icin FP32 softmax.
        olasiliklar = torch.softmax(
            logits.float(),
            dim=-1
        )[0]

    skorlar = {
        str(model.config.id2label[i]).lower(): float(p)
        for i, p in enumerate(olasiliklar)
    }

    return {
        "durum": "tamamlandi",
        "token_sayisi": token_sayisi,
        "etiket": max(skorlar, key=skorlar.get),
        "skorlar": skorlar
    }


def cift_yonlu_kontrol(kaynak, tahmin):

    ileri = nli_tahmin(kaynak, tahmin)
    geri = nli_tahmin(tahmin, kaynak)

    return {
        "ileri": ileri,
        "geri": geri
    }


def anlamsal_kontrol(
    kaynak,
    tahmin,
    celiski_esigi=CELISKI_ESIGI,
    destek_esigi=DESTEK_ESIGI
):

    baslangic = time.perf_counter()

    if not 0 <= celiski_esigi <= 1:
        raise ValueError("Gecersiz celiski esigi.")

    if not 0 <= destek_esigi <= 1:
        raise ValueError("Gecersiz destek esigi.")

    # Orijinal metinlerin cift yonlu kontrolu.
    orijinal = cift_yonlu_kontrol(
        kaynak,
        tahmin
    )

    # Sayi normalizasyonu.
    kaynak_norm = normalize_metin(kaynak)
    tahmin_norm = normalize_metin(tahmin)

    # Metinler degismediyse gereksiz tahmin yapma.
    if kaynak_norm == kaynak and tahmin_norm == tahmin:
        normalize = orijinal
    else:
        normalize = cift_yonlu_kontrol(
            kaynak_norm,
            tahmin_norm
        )

    kontroller = [
        orijinal["ileri"],
        orijinal["geri"],
        normalize["ileri"],
        normalize["geri"]
    ]

    tamamlandi = all(
        k["durum"] == "tamamlandi"
        for k in kontroller
    )

    # Bos veya uzun metinlerde guvenli cikis.
    if not tamamlandi:
        return {
            "basarili": False,
            "durum": "inceleme_gerekli",
            "nedenler": [
                "Bos veya uzun metin nedeniyle "
                "tam anlamsal kontrol yapilamadi."
            ],
            "insan_kontrolu_gerekli": True,
            "orijinal": orijinal,
            "normalize": normalize,
            "sure": round(
                time.perf_counter() - baslangic, 3
            )
        }

    # En yuksek celiski skorunu kullan.
    celiski_skoru = max(
        k["skorlar"]["contradiction"]
        for k in kontroller
    )

    # Ileri yon: tahmin kaynak tarafindan destekleniyor mu?
    ileri_destek = min(
        orijinal["ileri"]["skorlar"]["entailment"],
        normalize["ileri"]["skorlar"]["entailment"]
    )

    # Geri yon: kaynak bilgileri korunmus mu?
    geri_destek = min(
        orijinal["geri"]["skorlar"]["entailment"],
        normalize["geri"]["skorlar"]["entailment"]
    )

    nedenler = []

    celiski_var = celiski_skoru >= celiski_esigi

    destek_yetersiz = ileri_destek < destek_esigi

    bilgi_kaybi_riski = geri_destek < destek_esigi

    if celiski_var:
        nedenler.append(
            "Yuksek anlamsal celiski skoru."
        )

    if destek_yetersiz:
        nedenler.append(
            "Kaynak metin tahmini yeterince "
            "desteklemiyor olabilir."
        )

    if bilgi_kaybi_riski:
        nedenler.append(
            "Tahminde bilgi kaybi olabilir."
        )

    # Nihai anlamsal kontrol durumu.
    if celiski_var:
        durum = "celiski_suphesi"

    elif destek_yetersiz or bilgi_kaybi_riski:
        durum = "belirsiz"

    else:
        durum = "anlamsal_uyum"

    return {
        "basarili": durum == "anlamsal_uyum",
        "durum": durum,
        "celiski_skoru": celiski_skoru,
        "ileri_destek": ileri_destek,
        "geri_destek": geri_destek,
        "celiski_var": celiski_var,
        "bilgi_kaybi_riski": bilgi_kaybi_riski,
        "destek_yetersiz": destek_yetersiz,
        "insan_kontrolu_gerekli": (
            durum != "anlamsal_uyum"
        ),
        "nedenler": nedenler,
        "orijinal": orijinal,
        "normalize": normalize,
        "esikler": {
            "celiski": celiski_esigi,
            "destek": destek_esigi
        },
        "sure": round(
            time.perf_counter() - baslangic, 3
        )
    }
