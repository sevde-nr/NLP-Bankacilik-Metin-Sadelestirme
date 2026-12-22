"""E3 evaluation: same pilot and validation as E2."""

import argparse
import json
import shutil
import e2_degerlendirme as e

E3 = (
    e.KOK / "05_Nihai_Sonuclar"
    / "E3_qlora_3b_20261221_171324"
    / "adapter_e3_qlora"
)

VERI3 = e.KOK / "10_Veri_Surumleri/E3_FINAL"
ESKI_CIKTI = e.CIKTI
CIKTI = e.g.CIKTI / "e3"

e.MODELLER["e3"] = E3

e.SHA["e3"] = (
    "b0992c7ee56065e9d338e3e762a8ea50"
    "fd1f7db3d9251675317bffe9d253801c"
)

e.CIKTI = CIKTI

def dogrula():
    e.dogrula()

    bilgi = json.loads(
        (E3 / "E3_BILGI.json").read_text(
            encoding="utf-8"
        )
    )

    for ad, h in bilgi["veri_sha256"].items():
        assert e.sha(VERI3 / ad) == h, ad
        print("E3", ad, "SHA OK")

    assert e.sha(VERI3 / "val.jsonl") == e.sha(
        e.VERI2 / "val.jsonl"
    )

    assert len(e.satirlar(
        VERI3 / "train.jsonl"
    )) == 530

    assert len(e.satirlar(
        VERI3 / "val.jsonl"
    )) == 50

    print("E3 TRAIN: 530")
    print("E3 VAL: 50")
    print("E2 E3 VAL: IDENTICAL")
    print("E3 DOGRULAMA: PASS")

def eski_uretimleri_al():
    CIKTI.mkdir(parents=True, exist_ok=True)

    for ad in ("mevcut", "e1", "e2"):
        yollar = list(ESKI_CIKTI.glob(
            f"uretim_pilot_{ad}_*.jsonl"
        ))

        assert len(yollar) == 1, ad

        kaynak = yollar[0]
        hedef = CIKTI / kaynak.name

        if not hedef.exists():
            shutil.copy2(kaynak, hedef)

        assert e.sha(kaynak) == e.sha(hedef)

        kayitlar = e.satirlar(hedef)
        assert len(kayitlar) == 16

        print(ad, "URETIM: 16/16 SHA OK")

        kayip = ESKI_CIKTI / f"kayip_{ad}.json"

        if kayip.exists():
            hedef_kayip = CIKTI / kayip.name

            if not hedef_kayip.exists():
                shutil.copy2(kayip, hedef_kayip)

            assert e.sha(kayip) == e.sha(
                hedef_kayip
            )

    print("ESKI URETIMLER: PASS")

def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "komut",
        choices=[
            "dogrula",
            "eski_uretimleri_al",
            "kayip",
            "uret"
        ]
    )

    a = p.parse_args()

    if a.komut == "dogrula":
        dogrula()
    elif a.komut == "eski_uretimleri_al":
        eski_uretimleri_al()
    elif a.komut == "kayip":
        e.kayip("e3")
    elif a.komut == "uret":
        e.uret("e3")

if __name__ == "__main__":
    main()
