"""E3 pilot evaluation with atomic checkpoints."""

import json
import time
import hashlib
import inspect
import textwrap
from pathlib import Path
from argparse import Namespace

import gelistirme_pilotu_v25 as g
import e3_degerlendirme as e3

CIKTI = e3.CIKTI
ESKI = e3.ESKI_CIKTI

CIKTI.mkdir(parents=True, exist_ok=True)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def atomik_yaz(p, veri):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(
        json.dumps(veri, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    tmp.replace(p)

def main():
    yollar = list(CIKTI.glob("uretim_pilot_e3_*.jsonl"))
    assert len(yollar) == 1
    yol = yollar[0]

    sat = [
        json.loads(s)
        for s in yol.read_text(
            encoding="utf-8"
        ).splitlines()
        if s.strip()
    ]

    assert len(sat) == 16
    assert len({s["id"] for s in sat}) == 16

    eski_rapor = ESKI / "degerlendirme_pilot.json"
    assert eski_rapor.exists()

    eski = json.loads(
        eski_rapor.read_text(encoding="utf-8")
    )

    ortak = {}

    for ad in ("mevcut", "e1", "e2"):
        keys = [
            k for k in eski
            if f"pilot_{ad}_" in k
        ]
        assert len(keys) == 1, ad

        key = keys[0]
        veri = eski[key]

        assert veri["n"] == 16
        assert veri["nli"] is True

        p = CIKTI / (key + ".jsonl")
        kaynak = ESKI / p.name

        assert p.exists()
        assert kaynak.exists()
        assert sha(p) == sha(kaynak)

        eski_sat = [
            json.loads(s)
            for s in p.read_text(
                encoding="utf-8"
            ).splitlines()
            if s.strip()
        ]

        assert {s["id"] for s in eski_sat} == {
            s["id"] for s in sat
        }

        ortak[key] = veri
        print(ad, "ESKI METRIKLER: OK")

    from aday_secici_v2 import aday_degerlendir
    import anlamsal_kontrol as ak
    from metrikler import (
        cikti_ayristir,
        toplu_degerlendir
    )
    from collections import Counter
    import statistics

    kaynak_kod = textwrap.dedent(
        inspect.getsource(g.degerlendir)
    )

    baslangic = kaynak_kod.index(
        "            t = time.perf_counter()"
    )

    bitis = kaynak_kod.index(
        "\n        gruplar = {}",
        baslangic
    )

    kayit_kodu = textwrap.dedent(
        kaynak_kod[baslangic:bitis]
    )

    kayit_exec = compile(
        kayit_kodu,
        "<original_record_evaluation>",
        "exec"
    )

    toplam_bas = kaynak_kod.index(
        "        gruplar = {}"
    )

    toplam_bit = kaynak_kod.index(
        "\n        print(yol.stem",
        toplam_bas
    )

    toplam_exec = compile(
        textwrap.dedent(
            kaynak_kod[toplam_bas:toplam_bit]
        ),
        "<original_aggregate_evaluation>",
        "exec"
    )

    fingerprint = {
        "uretim_sha256": sha(yol),
        "degerlendirme_sha256": hashlib.sha256(
            kaynak_kod.encode("utf-8")
        ).hexdigest(),
        "nli": True
    }

    ara = CIKTI / "e3_degerlendirme_ara.json"

    if ara.exists():
        durum = json.loads(
            ara.read_text(encoding="utf-8")
        )
        assert durum["fingerprint"] == fingerprint
    else:
        durum = {
            "fingerprint": fingerprint,
            "kayitlar": {}
        }

    val = {
        r["id"]: r
        for r in g.oku("val")
    }

    sozluk = g.sozluk_kur()

    kay = [val[s["id"]] for s in sat]

    ayrik = [
        cikti_ayristir(s["ham"])
        for s in sat
    ]

    a = Namespace(kume="pilot", nli=True)

    ortam = dict(vars(g))

    ortam.update({
        "aday_degerlendir": aday_degerlendir,
        "cikti_ayristir": cikti_ayristir,
        "toplu_degerlendir": toplu_degerlendir,
        "Counter": Counter,
        "statistics": statistics,
        "time": time
    })

    tamam = durum["kayitlar"]

    assert set(tamam) <= {
        str(s["id"]) for s in sat
    }

    print(
        "ONCEDEN TAMAMLANAN:",
        len(tamam), "/", len(sat),
        flush=True
    )

    if len(tamam) < len(sat):
        print("NLI MODEL LOADING", flush=True)
        ak.modeli_yukle()
        ak._nli_hesapla.cache_clear()

    for r, s, (sade, kritik) in zip(
        kay, sat, ayrik
    ):
        key = str(r["id"])

        if key in tamam:
            continue

        print(
            f"START {len(tamam)+1}/{len(sat)}"
            f" | ID {key}",
            flush=True
        )

        detay = []

        yerel = {
            "r": r,
            "s": s,
            "sade": sade,
            "kritik": kritik,
            "sozluk": sozluk,
            "detay": detay,
            "a": a
        }

        exec(kayit_exec, ortam, yerel)

        assert len(detay) == 1
        assert detay[0]["id"] == r["id"]

        tamam[key] = detay[0]

        atomik_yaz(ara, durum)

        gecen = sum(
            d["dogrulama_sn"]
            for d in tamam.values()
        )

        n = len(tamam)
        kalan = gecen / n * (len(sat) - n)

        print(
            f"DONE {n}/{len(sat)}"
            f" | %{100*n/len(sat):.1f}"
            f" | ID {key}"
            f" | {detay[0]['karar']}"
            f" | {detay[0]['dogrulama_sn']:.1f} sn"
            f" | toplam {gecen/60:.1f} dk"
            f" | kalan ~{kalan/60:.1f} dk",
            flush=True
        )

    detay = [
        tamam[str(s["id"])]
        for s in sat
    ]

    ozet = {}

    yerel = {
        "sat": sat,
        "kay": kay,
        "ayrik": ayrik,
        "detay": detay,
        "yol": yol,
        "a": a,
        "ozet": ozet
    }

    exec(toplam_exec, ortam, yerel)

    assert ozet[yol.stem]["n"] == 16

    ortak.update(ozet)

    assert len(ortak) == 4

    hedef = CIKTI / "degerlendirme_pilot.json"

    atomik_yaz(hedef, ortak)

    print("\n=== E3 SONUCLARI ===")

    print(json.dumps(
        {
            k: v
            for k, v in ozet[yol.stem].items()
            if k != "detay"
        },
        ensure_ascii=False,
        indent=2
    ))

    print("RAPOR:", hedef)
    print("E3 DEGERLENDIRME: PASS")

if __name__ == "__main__":
    main()
