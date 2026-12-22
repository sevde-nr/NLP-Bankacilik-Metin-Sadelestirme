import json
import time
import hashlib
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher

import gelistirme_pilotu_v25 as g

from aday_secici_v2 import aday_degerlendir
from hibrit_v26.guvenlik_v28 import hibrit_karar

BASE = Path("olcum_v25/nihai_test_v1")
OUT = Path("olcum_v28/nihai_degerlendirme")
OUT.mkdir(parents=True, exist_ok=True)

FREEZE = Path("FINAL_V28_20261221_224553")


def oku(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def jsonl(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.strip()
    ]


def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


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


manifest = oku(
    FREEZE / "SHA256_MANIFEST.json"
)

checked = 0

for item in manifest:
    relative = Path(item["Dosya"])

    if relative.suffix != ".py":
        continue

    frozen = FREEZE / relative
    active = Path(relative)

    assert frozen.exists(), frozen
    assert active.exists(), active

    expected = item["SHA256"].lower()

    assert sha(frozen) == expected, frozen
    assert sha(active) == expected, active

    checked += 1

assert checked > 0

print(
    "FROZEN CODE VERIFIED:", checked,
    flush=True
)

test_path = g.VERI / "test.jsonl"

test_rows = jsonl(test_path)

test = {
    int(r["id"]): r
    for r in test_rows
}

assert len(test_rows) == 48
assert len(test) == 48

paths = {
    "A_MEVCUT": BASE / "uretim_test_mevcut.jsonl",
    "B_E3": BASE / "uretim_test_e3.jsonl"
}

raws = {}

for name, path in paths.items():
    rows = jsonl(path)

    assert len(rows) == 48, name

    raws[name] = {
        int(r["id"]): r
        for r in rows
    }

    assert set(raws[name]) == set(test), name

signature = {
    "scope": "historically_exposed_test",
    "test_sha256": sha(test_path),
    "inputs": {
        name: sha(path)
        for name, path in paths.items()
    },
    "frozen_manifest": sha(
        FREEZE / "SHA256_MANIFEST.json"
    ),
    "evaluation_script": sha(Path(__file__)),
    "nli": True,
    "new_generation": False,
    "systems": [
        "A_MEVCUT",
        "B_E3",
        "C_HIBRIT_V28"
    ]
}

settings = OUT / "ayarlar.json"

if settings.exists():
    assert oku(settings) == signature, (
        "SETTINGS CHANGED"
    )
else:
    yaz(settings, signature)


def parse_raw(raw):

    def unique(pairs):
        result = {}

        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate key")

            result[key] = value

        return result

    try:
        obj = json.loads(
            raw,
            object_pairs_hook=unique
        )

        sade = obj["sadelestirilmis_metin"]
        kritik = obj["kritik_bilgiler"]

        if not isinstance(sade, str):
            return None

        if not sade.strip():
            return None

        if not isinstance(kritik, dict):
            return None

        return {
            "sadelestirilmis_metin": sade,
            "kritik_bilgiler": kritik
        }

    except (ValueError, TypeError, KeyError):
        return None


def baseline(source, raw):

    report = aday_degerlendir(
        source,
        raw,
        nli_kullan=True
    )

    return {
        "karar": report["karar"],
        "otomatik_onay": report.get(
            "otomatik_onay", False
        ),
        "ham_cikti": parse_raw(raw),
        "rapor": report
    }


def kayit(name, rid):

    ref = test[rid]
    source = ref["orijinal"]

    raw_name = (
        "B_E3"
        if name == "C_HIBRIT_V28"
        else name
    )

    generation = raws[raw_name][rid]
    raw = generation["ham"]

    start = time.perf_counter()

    if name == "C_HIBRIT_V28":

        result = hibrit_karar(
            source,
            raw,
            nli_kullan=True
        )

        output = (
            result.get("cikti")
            or result.get("inceleme_taslagi")
        )

        output_type = (
            "ONAYLI"
            if result.get("cikti") is not None
            else "TASLAK"
            if output is not None
            else "YOK"
        )

    else:

        result = baseline(source, raw)

        output = result["ham_cikti"]

        output_type = (
            "HAM_MODEL"
            if output is not None
            else "YOK"
        )

    elapsed = time.perf_counter() - start

    sade = (
        output["sadelestirilmis_metin"]
        if output is not None
        else None
    )

    return {
        "id": rid,
        "sistem": name,
        "banka": ref.get("banka"),
        "kategori": ref.get("kategori"),
        "orijinal": source,
        "referans_sade": ref["sade"],
        "referans_kritik": ref["kritik"],
        "ham_model": raw,
        "model_uretim_sn": generation.get(
            "sure_sn"
        ),
        "model_eos": generation.get("eos"),
        "model_kesildi": generation.get(
            "kesildi"
        ),
        "sonuc": result,
        "cikti": output,
        "cikti_tipi": output_type,
        "cikti_var": output is not None,
        "aynen_kopya": (
            sade is not None and sade == source
        ),
        "kaynak_benzerligi": (
            SequenceMatcher(
                None, source, sade,
                autojunk=False
            ).ratio()
            if sade is not None
            else None
        ),
        "dogrulama_sn": round(elapsed, 3)
    }


def ozet(records):

    return {
        "n": len(records),
        "kararlar": dict(Counter(
            r["sonuc"]["karar"]
            for r in records
        )),
        "cikti_tipleri": dict(Counter(
            r["cikti_tipi"]
            for r in records
        )),
        "otomatik_onay": sum(
            bool(r["sonuc"].get("otomatik_onay"))
            for r in records
        ),
        "cikti_var": sum(
            r["cikti_var"]
            for r in records
        ),
        "aynen_kopya": sum(
            r["aynen_kopya"]
            for r in records
        ),
        "degistirilmis_cikti": sum(
            r["cikti_var"]
            and not r["aynen_kopya"]
            for r in records
        ),
        "guvenlik_nedenleri": dict(Counter(
            r["sonuc"]["guvenlik_nedeni"]
            for r in records
            if r["sonuc"].get("guvenlik_nedeni")
        )),
        "dogrulama_sn": round(sum(
            r["dogrulama_sn"]
            for r in records
        ), 2)
    }


systems = signature["systems"]

all_results = {}
all_summary = {}

print("FINAL TEST: 48 x 3 = 144", flush=True)
print("NEW GENERATION: 0", flush=True)

for name in systems:

    folder = OUT / name
    folder.mkdir(exist_ok=True)

    records = []

    for no, rid in enumerate(sorted(test), 1):

        path = folder / f"{rid}.json"

        if path.exists():

            record = oku(path)

            assert record["id"] == rid
            assert record["sistem"] == name

            print(
                name, f"[{no}/48]",
                rid, "CACHED",
                flush=True
            )

        else:

            print(
                name, f"[{no}/48]",
                rid, "START",
                flush=True
            )

            record = kayit(name, rid)
            yaz(path, record)

            print(
                name, rid,
                record["sonuc"]["karar"],
                record["cikti_tipi"],
                record["dogrulama_sn"],
                flush=True
            )

        records.append(record)

    assert len(records) == 48

    all_results[name] = records
    all_summary[name] = ozet(records)

    yaz(folder / "sonuc.json", records)
    yaz(folder / "ozet.json", all_summary[name])

    print(
        json.dumps(
            all_summary[name],
            indent=2
        ),
        flush=True
    )

yaz(OUT / "sonuc.json", all_results)
yaz(OUT / "ozet.json", all_summary)

print(
    json.dumps(all_summary, indent=2),
    flush=True
)

print("TAMAMLANDI: 144/144", flush=True)
