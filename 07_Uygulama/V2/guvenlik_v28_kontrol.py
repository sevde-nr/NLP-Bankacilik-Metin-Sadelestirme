import json
from pathlib import Path
from copy import deepcopy
from collections import Counter
from unittest.mock import patch

from hibrit_v26.guvenlik_v28 import hibrit_karar

path = Path(
    "olcum_v25/e3/hibrit_v27_pilot/sonuc.json"
)

records = json.loads(
    path.read_text(encoding="utf-8-sig")
)

assert len(records) == 15

kararlar = Counter()
nedenler = Counter()
taslak = 0
onay = 0
kopya = 0

for row in records:

    kaynak = row["orijinal"]
    eski = row["sonuc"]

    with patch(
        "hibrit_v26.guvenlik_v28.onceki_motor",
        return_value=deepcopy(eski)
    ):
        yeni = hibrit_karar(
            kaynak,
            row["e3_ham"],
            nli_kullan=True
        )

    assert yeni["kaynak_metin"] == kaynak

    if yeni["karar"] != "ONAY":
        assert yeni["cikti"] is None
        assert not yeni["otomatik_onay"]

    if yeni["karar"] == "RED":
        assert yeni["inceleme_taslagi"] is None

    if yeni["inceleme_taslagi"] is not None:
        assert yeni["yontem"] == "KURAL"
        assert (
            yeni["inceleme_taslagi"]
            ["sadelestirilmis_metin"] != kaynak
        )
        taslak += 1

    if yeni["guvenlik_nedeni"] == "kaynak_aynen_korundu":
        assert yeni["inceleme_taslagi"] is None
        assert yeni["sadelestirme_basarisi"] is False
        kopya += 1

    if yeni["otomatik_onay"]:
        onay += 1

    kararlar[yeni["karar"]] += 1
    nedenler[yeni["guvenlik_nedeni"]] += 1

    print(
        "ID", row["id"],
        eski["yontem"], "->", yeni["yontem"],
        yeni["karar"],
        yeni["guvenlik_nedeni"]
    )

print(json.dumps({
    "n": len(records),
    "kararlar": dict(kararlar),
    "nedenler": dict(nedenler),
    "inceleme_taslagi": taslak,
    "otomatik_onay": onay,
    "kaynak_kopyasi": kopya
}, indent=2))

print("GUVENLIK DAVRANIS TESTI: 15/15 PASS")
