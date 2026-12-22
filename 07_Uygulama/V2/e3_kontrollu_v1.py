import json
import time
from pathlib import Path
import gelistirme_pilotu_v25 as g
import uretim_motoru_v2 as u

ROOT = Path.cwd().parent.parent

u.v1.ADAPTER = ROOT / (
    "05_Nihai_Sonuclar/"
    "E3_qlora_3b_20261221_171324/"
    "adapter_e3_qlora"
)

OUT = Path("olcum_v25/e3/kontrollu_v1")
OUT.mkdir(parents=True, exist_ok=True)

IDS = [1, 33, 44, 89, 182, 198, 199, 200, 205]

SYSTEM = u.v1.SISTEM + """

Metni su sirayla isle:
1. Her cumlede eylemi yapan tarafi belirle.
2. Eylemin kime veya neye yonelik oldugunu belirle.
3. Kosullari, istisnalari ve kapsam sinirlarini belirle.
4. Her hukuki onermeyi ayri ve kisa bir cumleyle yaz.
5. Odeme, tahsilat ve iade yonunu degistirme.
6. Bankanin yetkisini musteriye, musterinin
   yukumlulugunu bankaya aktarma.
7. Kritik bilgileri kaynak metinden cikar.
8. Sade metin ile kritik bilgilerin celismedigini
   kontrol et.
9. Anlam kaybi riski varsa ilgili kaynak ifadesini
   koru. Kisaltmak icin bilgi silme.

Analiz adimlarini ciktiya yazma.
Yalnizca istenen JSON nesnesini yaz.
"""

val = {int(x["id"]): x for x in g.oku("val")}

assert all(i in val for i in IDS)
assert u.v1.ADAPTER.exists()

ayar = u.UretimAyari(
    ornekleme=False,
    tekrar_cezasi=1.05,
    toplu_boyut=1
)

pending = [
    i for i in IDS
    if not (OUT / f"{i}.json").exists()
]

print("TOTAL:", len(IDS), flush=True)
print("PENDING:", len(pending), flush=True)

if pending:
    motor = u.motor_yukle(
        quantization="nf4",
        hesap_tipi="fp16"
    )

    for n, rid in enumerate(pending, 1):
        print(
            f"[{n}/{len(pending)}] ID {rid}",
            flush=True
        )

        t = time.perf_counter()

        result = u.toplu_uret(
            motor,
            [val[rid]["orijinal"]],
            ayar,
            sistem=SYSTEM
        )[0]

        record = {
            "id": rid,
            "orijinal": val[rid]["orijinal"],
            "result": result,
            "seconds": time.perf_counter() - t
        }

        target = OUT / f"{rid}.json"
        temp = target.with_suffix(".tmp")

        temp.write_text(
            json.dumps(
                record,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

        temp.replace(target)

        print(
            f"ID {rid} SAVED "
            f"{record['seconds']:.1f}s",
            flush=True
        )

    del motor
    u.motor_bosalt()

lines = []

for rid in IDS:
    record = json.loads(
        (OUT / f"{rid}.json").read_text(
            encoding="utf-8"
        )
    )

    lines.extend([
        f"# ID {rid}",
        "",
        "KAYNAK:",
        record["orijinal"],
        "",
        "MODEL:",
        record["result"]["ham"],
        ""
    ])

(OUT / "kontrollu_okuma.md").write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print("TAMAMLANDI: 9/9", flush=True)
print(OUT / "kontrollu_okuma.md")
