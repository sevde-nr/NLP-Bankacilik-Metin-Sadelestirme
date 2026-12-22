"""NIHAI MOTOR (sabitlendi, 2026-12-22).

V2.9 akisi; taraf normalizasyonu KAPALI, E2 yedegi KAPALI. Kol A onceden yazilan
esigi gecemedigi icin secilmedi (yapay_zeka_degerlendirme/kol_a/karar.json).
Cikti her zaman insan kontrolu isteyen taslaktir; otomatik onay yoktur.
"""
import hashlib, sys
from pathlib import Path
B = Path(__file__).resolve().parent
sys.path.append(str(B.parent / "V29/deneyler"))
from types import MappingProxyType
import motor_v210 as m

AD = "Nihai motor 1.0 (V2.10.0; normalizasyon ve E2 kapalı)"
AYAR = MappingProxyType({"normalizasyon": False, "yedek": False})
ADAPTOR = "05_Nihai_Sonuclar/E3_qlora_3b_20261221_171324/adapter_e3_qlora"
ADAPTOR_SHA = "b0992c7ee56065e9d338e3e762a8ea50fd1f7db3d9251675317bffe9d253801c"


def _yalniz_e3(ad):
    if ad != "e3":
        raise ValueError("Nihai motorda yalniz E3 adaptoru vardir.")


def yukle():
    """Yalniz E3 adaptorunu yukler ve uretim fonksiyonunu dondurur (GPU)."""
    import ortak as o, uretim_motoru_v2 as u
    from gpu_val_v29 import uret_fonksiyonu
    p = o.KOK / ADAPTOR
    if hashlib.sha256((p / "adapter_model.safetensors").read_bytes()).hexdigest() != ADAPTOR_SHA:
        raise RuntimeError("E3 adaptoru beklenen dosya degil.")
    u.v1.ADAPTER = p
    motor = u.motor_yukle(quantization="nf4", hesap_tipi="fp16")
    motor.model.eval()
    ayar = u.UretimAyari()
    return uret_fonksiyonu(motor.model, motor.tok, lambda k, s: u.istem_kur(motor.tok, k, None, s),
                           lambda n: u.token_siniri(n, ayar), u.eos_kimlikleri(motor), u.v1.SISTEM, _yalniz_e3)


def sadelestir(kaynak, uret, nli_kullan=True):
    return {**m.sadelestir(kaynak, uret, nli_kullan=nli_kullan, **AYAR), "motor": AD}
