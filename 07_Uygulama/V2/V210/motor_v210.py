"""V2.10 motoru: V2.9 + (istege bagli) taraf normalizasyonu, E2 yedegi kapali.

V2.9 modulleri degistirilmeden kullanilir. Normalize metin YALNIZCA model
girdisidir; denetim, kritik bilgi ve rapor orijinal kaynakla yapilir.
Cikti her zaman insan kontrolu isteyen taslaktir; otomatik onay yoktur.
"""
import sys
from pathlib import Path
_V29 = Path(__file__).resolve().parent.parent / "V29"
for _p in (_V29.parent, _V29):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from hibrit_v29 import KALDI, aday_degerlendir, hibrit_karar
from taraf_normalize_v210 import normalize
from yeniden_uretim_v29 import adimlari_belirle

VERSION = "2.10.0"
ILK = {"ad": "E3", "adaptor": "e3", "ornekleme": False, "tekrar_cezasi": 1.05, "tohum": None, "ipucu": ""}


def aday_topla(kaynak, girdi, uret, yedek=False, nli_kullan=True):
    """uret(model_girdisi, adim) -> {"ham", "kesildi", ...}"""
    ilk = {**uret(girdi, ILK), "yontem": "E3"}
    adaylar, r = [ilk], aday_degerlendir(kaynak, ilk, nli_kullan)

    if r["teknik_durum"] != KALDI:
        return adaylar

    for adim in adimlari_belirle(r):
        if adim["ad"] == "YEDEK" and not yedek:
            continue
        try:
            y = {**uret(girdi, adim), "yontem": adim["ad"]}
        except Exception as h:
            adaylar.append({"yontem": adim["ad"], "ham": "", "kesildi": False, "hata": f"{type(h).__name__}: {h}"})
            continue
        adaylar.append(y)
        if aday_degerlendir(kaynak, y, nli_kullan)["teknik_durum"] != KALDI:
            break

    return adaylar


def sadelestir(kaynak, uret, normalizasyon, yedek=False, nli_kullan=True):
    if not isinstance(kaynak, str) or not kaynak.strip():
        raise ValueError("Kaynak bos veya gecersiz.")
    n = normalize(kaynak) if normalizasyon else {"metin": kaynak, "durum": "KAPALI", "neden": None, "degisiklikler": []}
    adaylar = aday_topla(kaynak, n["metin"], uret, yedek, nli_kullan)
    return {**hibrit_karar(kaynak, adaylar, nli_kullan), "motor_surumu": VERSION,
            "ayar": {"normalizasyon": bool(normalizasyon), "yedek": bool(yedek)},
            "model_girdisi": n["metin"], "normalizasyon": {k: n[k] for k in ("durum", "neden")}, "adaylar": adaylar}
