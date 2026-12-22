"""E4/DPO karari icin: hatanin yogunlastigi yapilar ve egitim verisindeki karsiliklari."""
import json, re, statistics as st
import ortak as o
from bozma import bozmalar
from sayi_normalizasyonu import tr_lower
from taraf_kip_v29 import kayitlari_cikar, taraf_kip_kontrolu
Z = json.loads((o.V29 / "degerlendirme/YAPAY_ZEKA_ON_OKUMA/yapay_zeka_on_okuma.json").read_text(encoding="utf-8")); H = set(map(int, Z["E3_agir_hatali_kayitlar"]))
D = {r["id"]: r for r in o.oku("val")}; T = o.satirlar(o.KOK / "10_Veri_Surumleri/E3_FINAL/train.jsonl")
BIZ = re.compile(r"\b(?:biz(?:im|e|den)?|bankamız\w*|tarafımız\w*|\w+(?:abiliriz|ebiliriz|acağız|eceğiz|mekteyiz|maktayız)|\w+[dt][ıiuü]ğ[ıiuü]m[ıiuü]z\w*|\w+(?:lar|ler)ımız\w*|hakkımız\w*|alacağımız\w*)\b")
OZ = {"biz_anlatimi": lambda s: bool(BIZ.search(tr_lower(s).replace("’", "").replace("'", ""))),
      "uzun_80+_kelime": lambda s: len(s.split()) >= 80, "yetki_ebilir": lambda s: bool(re.search(r"[ae]bil", tr_lower(s)))}
C = {"uyari": "Hata etiketleri yapay zeka on okumasidir.", "val_agir_hata": {}, "train": {}}
for a, f in OZ.items():
    v = [i for i in D if i != 98 and f(D[i]["orijinal"])]; y = [i for i in D if i != 98 and i not in v]
    C["val_agir_hata"][a] = {"var": [sum(i in H for i in v), len(v)], "yok": [sum(i in H for i in y), len(y)]}
    C["train"][a] = [sum(f(r["orijinal"]) for r in T), len(T)]
b = [r for r in T if OZ["biz_anlatimi"](r["orijinal"])]
C["train"]["biz_kaynakta_referansta_kalan"] = [sum(OZ["biz_anlatimi"](r["sade"]) for r in b), len(b)]
C["train"]["referansta_taraf_uyumsuz"] = [sum(taraf_kip_kontrolu(r["orijinal"], r["sade"])["durum"] == "UYUMSUZ" for r in T), len(T)]
C["dpo_yapay_zit_cift"] = {"en_az_bir_bozma_uretilebilen_train": sum(bool(bozmalar(r["sade"])) for r in T), "toplam_bozma": sum(len(bozmalar(r["sade"])) for r in T)}
o.yaz("e4_dpo_bulgular.json", C); print(json.dumps(C, ensure_ascii=False, indent=1))
