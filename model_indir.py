"""Temel modeli ve NLI modelini sabit surumleriyle indirir (yaklasik 6 GB, bir kez).

  python model_indir.py
HF_HOME tanimliysa oraya, degilse depo kokundeki hf_cache klasorune indirir.
"""
import os
from pathlib import Path

HF = Path(os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parent / "hf_cache")))
from huggingface_hub import snapshot_download

MODELLER = {"Qwen/Qwen2.5-3B-Instruct": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
            "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli": "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c"}

for ad, surum in MODELLER.items():
    yol = snapshot_download(ad, revision=surum, allow_patterns=["*.json", "*.txt", "*.model", "*.safetensors", "LICENSE", "README.md"])
    # Kod modeli "main" adiyla cevrimdisi yukler; bu ad sabit surume baglanir.
    ref = HF / "hub" / ("models--" + ad.replace("/", "--")) / "refs/main"
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text(surum)
    print("hazir:", yol)
