"""Hataya ozel yeniden uretim ve yedek adaptor akisi.

Karar akisi model kutuphanesinden bagimsizdir; uretim fonksiyonu disaridan
verilir: uret(kaynak, adim) -> {"ham", "kesildi"}. Adimlar:

  E3            ilk belirlenimci cikti
  E3_ORNEK_n    bozuk uretimde: tekrar cezasi 1,0 + ornekleme, degisen tohum
  E3_IPUCU      anlam hatasinda: hatanin turu istemde aciklanir
  YEDEK         E2 adaptoru (pilotta E3'ten sonra en iyi: 5/15, JSON 16/16)

Teknik durumu KALDI olmayan ilk aday bulununca durur. Tum adaylar kaydedilir.
"""
from hibrit_v29 import KALDI, aday_degerlendir

ACIKLAMA = {
    "taraf_kip/taraf_degisti": "Eylemi yapan taraf değişmiş. Bankanın yaptığını müşteriye, müşterinin yaptığını bankaya verme.",
    "taraf_kip/iyelik_degisti": "Bir hesabın, borcun veya kartın sahibi değişmiş. Sahibi kaynaktaki gibi yaz.",
    "taraf_kip/yon_degisti": "Ödemenin veya bildirimin yönü değişmiş. Kimden kime yapıldığını kaynaktaki gibi yaz.",
    "taraf_kip/kip_degisti": "Yetki ile zorunluluk karışmış. \"-ebilir\" ile \"zorundadır\" ifadelerini birbirine çevirme.",
    "olumsuzluk/yon_degisimi": "Olumlu ifade olumsuza veya olumsuz ifade olumluya dönmüş.",
    "sayisal/sayi_kaybi": "Bir sayı, süre veya oran eksik. Hepsini aynen yaz.",
    "sayisal/yeni_sayi": "Kaynakta olmayan bir sayı eklenmiş. Yalnızca kaynaktaki sayıları yaz.",
    "hukuki/celiski": "Hukuki hüküm kaynakla çelişiyor.",
    "hukuki/taraf_eylem": "Yükümlülüğün veya hakkın sahibi değişmiş.",
    "hukuki/mantiksal_baglac": "\"ve\" ile \"veya\" karışmış.",
    "anlamsal/celiski": "Metin kaynakla çelişiyor.",
}


def ipucu(red_nedenleri):
    a = list(dict.fromkeys(ACIKLAMA[n] for n in red_nedenleri if n in ACIKLAMA))
    return ("\n\nÖnceki denemede şu hatalar yapıldı, tekrarlama:\n- "
            + "\n- ".join(a)) if a else ""


def adimlari_belirle(rapor, ornek=2):
    if any(n.startswith("uretim/") for n in rapor["red_nedenleri"]):
        yol = [{"ad": f"E3_ORNEK_{i + 1}", "adaptor": "e3", "ornekleme": True,
                "tekrar_cezasi": 1.0, "tohum": 1000 + i, "ipucu": ""}
               for i in range(ornek)]
    else:
        yol = [{"ad": "E3_IPUCU", "adaptor": "e3", "ornekleme": False,
                "tekrar_cezasi": 1.0, "tohum": None,
                "ipucu": ipucu(rapor["red_nedenleri"])}]

    return yol + [{"ad": "YEDEK", "adaptor": "e2", "ornekleme": False,
                   "tekrar_cezasi": 1.05, "tohum": None, "ipucu": ""}]


def aday_topla(kaynak, uret, ilk=None, nli_kullan=True, degerlendir=aday_degerlendir):
    ilk = ilk or uret(kaynak, {"ad": "E3", "adaptor": "e3", "ornekleme": False,
                               "tekrar_cezasi": 1.05, "tohum": None, "ipucu": ""})
    adaylar = [{**ilk, "yontem": "E3"}]
    r = degerlendir(kaynak, adaylar[0], nli_kullan)

    if r["teknik_durum"] != KALDI:
        return adaylar

    for adim in adimlari_belirle(r):
        try:
            y = {**uret(kaynak, adim), "yontem": adim["ad"]}
        except Exception as h:
            # Bir adimin hatasi akisi durdurmaz; kaydedilir.
            adaylar.append({"yontem": adim["ad"], "ham": "", "kesildi": False,
                            "hata": f"{type(h).__name__}: {h}"})
            continue

        adaylar.append(y)

        if degerlendir(kaynak, y, nli_kullan)["teknik_durum"] != KALDI:
            break

    return adaylar
