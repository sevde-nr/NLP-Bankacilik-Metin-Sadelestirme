
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)

from sayi_normalizasyonu import normalize_metin

MODEL_ID = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"

torch.set_num_threads(4)

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_ID,
    local_files_only=True
)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_ID,
    local_files_only=True
).to("cpu")

model.eval()


def nli(kaynak, tahmin):
    girdiler = tokenizer(
        kaynak,
        tahmin,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    with torch.inference_mode():
        logits = model(**girdiler).logits
        olasiliklar = torch.softmax(logits, dim=-1)[0]

    return {
        str(model.config.id2label[i]).lower(): float(p)
        for i, p in enumerate(olasiliklar)
    }


testler = [
    (
        "Tüketici on dört gün içinde cayma hakkını kullanabilir.",
        "Tüketici 14 gün içinde sözleşmeden cayabilir."
    ),
    (
        "Tüketici on dört gün içinde sözleşmeden cayabilir.",
        "Tüketici 14 gün içinde sözleşmeden cayabilir."
    ),
    (
        "Banka yüzde beş faiz uygular.",
        "Banka %5 faiz uygular."
    ),
    (
        "Müşteri bin beş yüz TL ödemelidir.",
        "Müşteri 1.500 TL ödemelidir."
    ),
    (
        "Tüketici on dört gün içinde cayabilir.",
        "Tüketici 30 gün içinde cayabilir."
    ),
    (
        "Banka yüzde beş faiz uygular.",
        "Banka %10 faiz uygular."
    )
]


def yazdir(baslik, skorlar):
    print(baslik)

    for etiket, skor in skorlar.items():
        print(f"  {etiket}: %{skor * 100:.2f}")

    print("  Sonuc:", max(skorlar, key=skorlar.get))


for i, (kaynak, tahmin) in enumerate(testler, 1):

    print("\n" + "=" * 60)
    print("TEST:", i)

    print("Orijinal kaynak:", kaynak)
    print("Orijinal tahmin:", tahmin)

    yazdir(
        "NORMALIZASYON ONCESI:",
        nli(kaynak, tahmin)
    )

    kaynak_norm = normalize_metin(kaynak)
    tahmin_norm = normalize_metin(tahmin)

    print("\nNormalize kaynak:", kaynak_norm)
    print("Normalize tahmin:", tahmin_norm)

    yazdir(
        "NORMALIZASYON SONRASI:",
        nli(kaynak_norm, tahmin_norm)
    )

print("\nTESTLER TAMAMLANDI.")
