import json
import hashlib
import time
from pathlib import Path

import torch
import gelistirme_pilotu_v25 as g
import uretim_motoru_v2 as u

ROOT = Path(__file__).resolve().parent.parent.parent
TEST = g.VERI / "test.jsonl"
OUT = Path("olcum_v25/nihai_test_v1")

MODELS = {
    "mevcut": (
        ROOT / "05_Nihai_Sonuclar"
        / "nlp_sonuclar_tum (1)"
        / "sonuclar_3b" / "adapter_tam"
    ),
    "e3": (
        ROOT / "05_Nihai_Sonuclar"
        / "E3_qlora_3b_20261221_171324"
        / "adapter_e3_qlora"
    )
}

SHA = {
    "mevcut": "00ba1675243d6a1966b322bf54f17259269ea4dacd560e54bc9f22b200b330d6",
    "e3": "b0992c7ee56065e9d338e3e762a8ea50fd1f7db3d9251675317bffe9d253801c"
}

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024**2), b""):
            h.update(chunk)
    return h.hexdigest()

def oku(path):
    return [
        json.loads(s)
        for s in path.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if s.strip()
    ]

def yaz(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    tmp.replace(path)

assert TEST.is_file(), TEST

records = oku(TEST)
assert len(records) == 48
assert len({r["id"] for r in records}) == 48

for name, path in MODELS.items():
    assert path.is_dir(), path
    actual = sha256(path / "adapter_model.safetensors")
    assert actual == SHA[name], name
    print(name, "SHA OK", flush=True)

OUT.mkdir(parents=True, exist_ok=True)

settings = {
    "test_sha256": sha256(TEST),
    "records": 48,
    "models": SHA,
    "quantization": "nf4",
    "compute": "fp16",
    "sampling": False,
    "repetition_penalty": 1.05,
    "batch": 4,
    "fewshot": 0,
    "candidates_per_record": 1,
    "system_sha256": hashlib.sha256(
        u.v1.SISTEM.encode("utf-8")
    ).hexdigest(),
    "scope": "historically exposed test set"
}

manifest = OUT / "ayarlar.json"

if manifest.exists():
    assert json.loads(
        manifest.read_text(encoding="utf-8")
    ) == settings, "SETTINGS CHANGED"
else:
    yaz(manifest, settings)

ordered = sorted(
    records,
    key=lambda r: (len(r["orijinal"]), r["id"])
)

groups = [
    ordered[i:i+4]
    for i in range(0, len(ordered), 4)
]

ayar = u.UretimAyari(
    ornekleme=False,
    tekrar_cezasi=1.05,
    toplu_boyut=4
)

print("TEST: 48/48", flush=True)
print("TOTAL OUTPUTS: 96", flush=True)

for name, adapter in MODELS.items():
    folder = OUT / name
    folder.mkdir(exist_ok=True)

    pending = [
        (i, group)
        for i, group in enumerate(groups, 1)
        if not (folder / f"group_{i:02d}.json").exists()
    ]

    print(
        name, "PENDING GROUPS:", len(pending),
        flush=True
    )

    if pending:
        u.v1.ADAPTER = adapter

        motor = u.motor_yukle(
            quantization="nf4",
            hesap_tipi="fp16"
        )

        for no, group in pending:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()

            t = time.perf_counter()

            results = u.toplu_uret(
                motor,
                [r["orijinal"] for r in group],
                ayar
            )

            assert len(results) == len(group)

            gpu = round(
                torch.cuda.max_memory_allocated()
                / 1024**3, 3
            )

            rows = [
                {
                    "id": r["id"],
                    "grup": no,
                    **s,
                    "gpu_peak_gb": gpu
                }
                for r, s in zip(group, results)
            ]

            yaz(
                folder / f"group_{no:02d}.json",
                rows
            )

            print(
                f"{name} [{no}/12]",
                f"IDs {[r['id'] for r in group]}",
                f"{time.perf_counter()-t:.1f}s",
                f"GPU {gpu} GB",
                flush=True
            )

        del motor
        u.motor_bosalt()
        torch.cuda.empty_cache()

    all_rows = []

    for no, group in enumerate(groups, 1):
        rows = json.loads(
            (folder / f"group_{no:02d}.json")
            .read_text(encoding="utf-8")
        )

        assert [r["id"] for r in rows] == [
            r["id"] for r in group
        ]

        all_rows.extend(rows)

    assert len(all_rows) == 48
    assert len({r["id"] for r in all_rows}) == 48

    target = OUT / f"uretim_test_{name}.jsonl"
    tmp = target.with_suffix(".tmp")

    tmp.write_text(
        "".join(
            json.dumps(r, ensure_ascii=False) + "\n"
            for r in all_rows
        ),
        encoding="utf-8"
    )

    tmp.replace(target)

    print(name, "COMPLETE: 48/48", flush=True)

print("TAMAMLANDI: 96/96", flush=True)
print(OUT.resolve())
