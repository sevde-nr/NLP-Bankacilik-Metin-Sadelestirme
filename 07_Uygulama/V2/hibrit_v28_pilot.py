import json
import time
import hashlib
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher

import gelistirme_pilotu_v25 as g
from hibrit_v26.guvenlik_v28 import hibrit_karar

BASE = Path("olcum_v25/e3")
OUT = BASE / "hibrit_v28_pilot"
OUT.mkdir(parents=True, exist_ok=True)

files = list(BASE.glob("uretim_pilot_e3_*.jsonl"))
assert len(files) == 1, files

raws = [
    json.loads(s)
    for s in files[0].read_text(
        encoding="utf-8-sig"
    ).splitlines()
    if s.strip()
]

raws = [r for r in raws if int(r["id"]) != 303]

val = {
    int(r["id"]): r
    for r in g.oku("val")
}

assert len(raws) == 15
assert len({int(r["id"]) for r in raws}) == 15
assert all(int(r["id"]) in val for r in raws)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

signature = {
    "input": sha(files[0]),
    "validation_data": sha(g.VERI / "val.jsonl"),
    "nli": True,
    "scope": "development_pilot",
    "modules": {
        p.name: sha(p)
        for p in sorted(Path("hibrit_v26").glob("*.py"))
    }
}

def yaz(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )
    tmp.replace(path)

manifest = OUT / "ayarlar.json"

if manifest.exists():
    assert json.loads(
        manifest.read_text(encoding="utf-8")
    ) == signature, "SETTINGS CHANGED"
else:
    yaz(manifest, signature)

print("PILOT: 15", flush=True)
print("NEW GENERATION: 0", flush=True)

results = []

for no, row in enumerate(raws, 1):
    rid = int(row["id"])
    source = val[rid]["orijinal"]
    path = OUT / f"{rid}.json"

    if path.exists():
        record = json.loads(
            path.read_text(encoding="utf-8")
        )
        assert record["id"] == rid
        results.append(record)
        print(f"[{no}/15] ID {rid} CACHED", flush=True)
        continue

    print(f"[{no}/15] ID {rid} START", flush=True)

    t = time.perf_counter()

    result = hibrit_karar(
        source,
        row["ham"],
        nli_kullan=True
    )

    seconds = time.perf_counter() - t

    output = (
        result.get("cikti")
        or result.get("inceleme_taslagi")
    )

    sade = (
        output.get("sadelestirilmis_metin", "")
        if output else ""
    )

    similarity = (
        SequenceMatcher(
            None, source, sade, autojunk=False
        ).ratio()
        if output else None
    )

    record = {
        "id": rid,
        "orijinal": source,
        "e3_ham": row["ham"],
        "sonuc": result,
        "seconds": round(seconds, 3),
        "kaynak_benzerligi": similarity,
        "aynen_kopya": sade == source,
        "cikti_var": output is not None
    }

    yaz(path, record)
    results.append(record)

    print(
        f"ID {rid}",
        result["karar"],
        result["yontem"],
        f"{seconds:.1f}s",
        flush=True
    )

summary = {
    "n": len(results),
    "kararlar": dict(Counter(
        r["sonuc"]["karar"] for r in results
    )),
    "yontemler": dict(Counter(
        r["sonuc"]["yontem"] for r in results
    )),
    "aynen_kopya": sum(
        r["aynen_kopya"] for r in results
    ),
    "cikti_var": sum(
        r["cikti_var"] for r in results
    ),
    "yuksek_benzerlik": sum(
        r["kaynak_benzerligi"] is not None
        and r["kaynak_benzerligi"] >= 0.95
        for r in results
    ),
    "sozluk_degisiklikleri": sum(
        len(r["sonuc"]["izlenebilirlik"]["degisiklikler"])
        for r in results
    ),
    "dogrulama_sn": round(
        sum(r["seconds"] for r in results), 2
    )
}

yaz(OUT / "ozet.json", summary)
yaz(OUT / "sonuc.json", results)

lines = []

for r in results:
    result = r["sonuc"]

    output = (
        result.get("cikti")
        or result.get("inceleme_taslagi")
    )

    lines.extend([
        f"# ID {r['id']}",
        "",
        "KAYNAK:",
        r["orijinal"],
        "",
        "E3:",
        r["e3_ham"],
        "",
        "V28:",
        json.dumps(
            output,
            ensure_ascii=False,
            indent=2
        ),
        "",
        "KARAR: " + result["karar"],
        "YONTEM: " + result["yontem"],
        "BENZERLIK: " + str(r["kaynak_benzerligi"]),
        ""
    ])

(OUT / "hibrit_okuma.md").write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print(json.dumps(summary, indent=2), flush=True)
print("TAMAMLANDI: 15/15", flush=True)


