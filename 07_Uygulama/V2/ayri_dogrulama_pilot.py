import json
from pathlib import Path

from hibrit_v26.ayri_dogrulama import ayri_degerlendir
from hibrit_v26.hibrit_motor import hibrit_adaylar

base = Path("olcum_v25/e3/hibrit_v26_pilot")
out = Path("olcum_v25/e3/ayri_dogrulama_v27")
out.mkdir(parents=True, exist_ok=True)

ids = [182, 205, 157, 279]
results = []
cache = {}

for rid in ids:
    old = json.loads(
        (base / f"{rid}.json").read_text(
            encoding="utf-8-sig"
        )
    )

    source = old["orijinal"]

    candidates = hibrit_adaylar(
        source, old["e3_ham"]
    )["adaylar"]

    rule = next(
        a for a in candidates
        if a["yontem"] == "KURAL"
    )

    print(f"ID {rid} START", flush=True)

    r = ayri_degerlendir(
        source,
        rule["ham"],
        nli_kullan=True,
        metin_onbellek=cache
    )

    print(
        f"ID {rid}",
        "METIN:", r["metin_karari"],
        "KRITIK:", r["kritik_karari"],
        "GENEL:", r["karar"],
        flush=True
    )

    print("RED:", r["red_nedenleri"], flush=True)
    print("UYARI:", r["uyarilar"], flush=True)

    record = {
        "id": rid,
        "orijinal": source,
        "sonuc": r
    }

    results.append(record)

    (out / f"{rid}.json").write_text(
        json.dumps(
            record,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

(out / "sonuc.json").write_text(
    json.dumps(
        results,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print("TAMAMLANDI: 4/4")
