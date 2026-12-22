
import time
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)

MODEL_ID = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"

torch.set_num_threads(4)

baslangic = time.perf_counter()

print("NLI modeli CPU uzerine yukleniyor...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_ID,
    local_files_only=True
)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_ID,
    local_files_only=True
)

model = model.to("cpu")
model.eval()

print("Model yuklendi.")
print("Cihaz:", next(model.parameters()).device)
print("Etiketler:", model.config.id2label)
print("Yukleme suresi:", round(time.perf_counter() - baslangic, 2), "sn")

testler = [
    (
        "Tüketici gerekçe göstermeden sözleşmeden cayabilir.",
        "Tüketici caymak için gerekçe göstermek zorunda değildir.",
        "entailment"
    ),
    (
        "Tüketici cezai şart ödemeden sözleşmeden cayabilir.",
        "Tüketici caymak için ceza ödemek zorundadır.",
        "contradiction"
    ),
    (
        "Müşteri sözleşmeden cayabilir.",
        "Müşteri internet üzerinden cayma başvurusu yapabilir.",
        "neutral"
    ),
    (
        "Banka müşteriden hesap işletim ücreti alamaz.",
        "Banka müşteriden hesap işletim ücreti alabilir.",
        "contradiction"
    ),
    (
        "Tüketici on dört gün içinde cayma hakkını kullanabilir.",
        "Tüketici 14 gün içinde sözleşmeden cayabilir.",
        "entailment"
    ),
    (
        "Müşteri başvuru yapmak zorunda değildir.",
        "Müşteri başvuru yapmak zorundadır.",
        "contradiction"
    )
]

dogru = 0

for i, (kaynak, tahmin, beklenen) in enumerate(testler, 1):

    t0 = time.perf_counter()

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

    skorlar = {
        str(model.config.id2label[j]).lower(): float(p)
        for j, p in enumerate(olasiliklar)
    }

    sonuc = max(skorlar, key=skorlar.get)

    basarili = sonuc == beklenen
    dogru += int(basarili)

    print("\n" + "=" * 60)
    print("TEST:", i)
    print("Kaynak:", kaynak)
    print("Tahmin:", tahmin)
    print("Beklenen:", beklenen)
    print("Model sonucu:", sonuc)

    for etiket, skor in skorlar.items():
        print(f"{etiket}: %{skor * 100:.2f}")

    print("Durum:", "BASARILI" if basarili else "BASARISIZ")
    print("Sure:", round(time.perf_counter() - t0, 2), "sn")

print("\n" + "=" * 60)
print("GENEL TEST SONUCU")
print(f"Basarili: {dogru}/{len(testler)}")
print(f"Basari orani: %{100 * dogru / len(testler):.2f}")
print("Toplam sure:", round(time.perf_counter() - baslangic, 2), "sn")
