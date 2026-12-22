"""Bozuk uretim algilama: dongu, kesilme, yabanci yazi, asiri uzunluk.

Esikler train referanslarinda yanlis alarm vermeyecek bicimde secildi.
TekrarDurdur, uretim sirasinda donguye giren satiri erken bitirir.
"""
import json
import re

from sayi_normalizasyonu import tr_lower

ART_ARDA = 3          # ayni kelime grubunun art arda tekrari
UZUNLUK = (0.25, 1.9)  # sade / kaynak karakter orani
YABANCI = re.compile(
    "[\u0370-\u03ff\u0400-\u04ff\u0590-\u06ff\u0e00-\u0e7f"
    "\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")


def art_arda_tekrar(ogeler, en_uzun=12):
    """Art arda en cok kac kez ayni n'li grup geliyor? (kez, grup)"""
    en = (1, ())
    n = len(ogeler)

    for boy in range(1, min(en_uzun, n // 2) + 1):
        i = 0
        while i + 2 * boy <= n:
            kez, grup = 1, ogeler[i:i + boy]
            while ogeler[i + kez * boy:i + (kez + 1) * boy] == grup:
                kez += 1
            if kez > en[0]:
                en = (kez, tuple(grup))
            i += max(1, (kez - 1) * boy)

    return en


def ayristir(ham):
    """(sade, kritik) veya None"""
    def tek(ciftler):
        d = {}
        for a, b in ciftler:
            if a in d:
                raise ValueError("Yinelenen anahtar")
            d[a] = b
        return d

    try:
        o = json.loads(ham.strip(), object_pairs_hook=tek)
        s, k = o["sadelestirilmis_metin"], o["kritik_bilgiler"]
    except (ValueError, TypeError, KeyError, AttributeError):
        return None

    if isinstance(s, str) and s.strip() and isinstance(k, dict):
        return s, k

    return None


def bozukluklar(kaynak, ham, kesildi=False):
    sorun = []

    if kesildi:
        sorun.append("kesildi")

    cift = ayristir(ham if isinstance(ham, str) else "")
    metin = cift[0] if cift else (ham if isinstance(ham, str) else "")

    if cift is None:
        sorun.append("gecersiz_json")

    kelime = re.findall(r"\w+", tr_lower(metin))
    kez, grup = art_arda_tekrar(kelime)
    kaynak_kez, _ = art_arda_tekrar(re.findall(r"\w+", tr_lower(kaynak)))

    if kez >= ART_ARDA and kez > kaynak_kez:
        sorun.append("dongu")

    if YABANCI.search(metin) and not YABANCI.search(kaynak):
        sorun.append("yabanci_yazi")

    if cift:
        oran = len(metin) / max(1, len(kaynak))
        if not UZUNLUK[0] <= oran <= UZUNLUK[1]:
            sorun.append("uzunluk_disi")

    return sorun


def tekrar_durdurucu(istem_uzunlugu, en_az_kez=6, en_uzun=24, adim=16):
    """transformers StoppingCriteria: donguye giren satiri bitirir."""
    import torch
    from transformers import StoppingCriteria

    class TekrarDurdur(StoppingCriteria):
        def __init__(self):
            self.durdu = None

        def __call__(self, input_ids, scores, **kw):
            n = input_ids.shape[1] - istem_uzunlugu
            if self.durdu is None:
                self.durdu = torch.zeros(
                    input_ids.shape[0], dtype=torch.bool, device=input_ids.device)

            if n > 0 and n % adim == 0:
                for i, satir in enumerate(input_ids[:, istem_uzunlugu:].tolist()):
                    if self.durdu[i] or len(set(satir[-4:])) == 1 and n < 32:
                        continue
                    for b in range(1, min(en_uzun, n // en_az_kez) + 1):
                        son = satir[-b:]
                        if all(satir[-(k + 1) * b: -k * b] == son
                               for k in range(1, en_az_kez)):
                            self.durdu[i] = True
                            break

            return self.durdu

    return TekrarDurdur()
