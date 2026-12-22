"""Egitim loglarinin ozeti (ADIM 70). Yalnizca okur; sonucu olcum_v25'e yazar."""

import json
import math

from pathlib import Path

KOK = Path(__file__).resolve().parent.parent.parent
KAYNAK = KOK / "05_Nihai_Sonuclar" / "nlp_sonuclar_tum (1)" / "sonuclar_3b"
CIKTI = Path(__file__).resolve().parent / "olcum_v25" / "egitim_log_ozeti.json"
TRAIN = 231


def ozetle(yol):
    log = json.loads(yol.read_text(encoding="utf-8"))
    egitim = [r for r in log if "loss" in r]
    dogrulama = [r for r in log if "eval_loss" in r]
    epochlar = []

    for e in dogrulama:
        n = round(e["epoch"])
        kayip = [r["loss"] for r in egitim if n - 1 < r["epoch"] <= n]
        ort = sum(kayip) / len(kayip)
        epochlar.append({
            "epoch": n,
            "train_loss_ortalama": round(ort, 4),
            "val_loss": round(e["eval_loss"], 4),
            "fark": round(e["eval_loss"] - ort, 4)
        })

    en_iyi = min(epochlar, key=lambda x: x["val_loss"])

    return {
        "epoch": round(egitim[-1]["epoch"], 2),
        "adim": egitim[-1]["step"],
        "ilk_train_loss": egitim[0]["loss"],
        "son_train_loss": egitim[-1]["loss"],
        "epochlar": epochlar,
        "en_iyi_epoch": en_iyi["epoch"],
        "val_loss_yukseldi": any(
            b["val_loss"] > a["val_loss"]
            for a, b in zip(epochlar, epochlar[1:])
        ),
        "azami_ogrenme_orani": max(r["learning_rate"] for r in egitim)
    }


def main():
    r = {
        y.stem.replace("egitim_log_", ""): ozetle(y)
        for y in sorted(KAYNAK.glob("egitim_log_*.json"))
    }
    ac = json.loads(
        (KAYNAK / "adapter_tam" / "adapter_config.json").read_text("utf-8"))
    tam = r["tam"]
    r["adapter_tutarliligi"] = {
        "adapter": {k: ac[k] for k in (
            "r", "lora_alpha", "lora_dropout", "base_model_name_or_path")},
        "beklenen_adim_231_kayit_batch16_3_epoch":
            math.ceil(TRAIN / 16) * 3,
        "gerceklesen_adim": tam["adim"],
        "sinir": "Agirligin hangi epoch'a ait oldugu dosyalardan kanitlanamaz;"
                 " en iyi epoch ayni zamanda son epoch oldugu icin iki olasi"
                 " secim de ayni modeli verir."
    }
    r["eksik"] = "egri_50 egitim logu hicbir klasorde veya zip yedeginde yok."
    CIKTI.parent.mkdir(exist_ok=True)
    with open(CIKTI, "x", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
