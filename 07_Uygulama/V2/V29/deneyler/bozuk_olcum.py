import json, ortak as o
from collections import Counter
from bozuk_uretim_v29 import *
from sade_sozluk_v29 import sade_kural
H=lambda r: json.dumps({"sadelestirilmis_metin":r["sade"],"kritik_bilgiler":r["kritik"]},ensure_ascii=False)
for ad in ("train","val"):
    R=o.oku(ad); c=Counter(x for r in R for x in bozukluklar(r["orijinal"],H(r))); q=sorted(len(r["sade"])/len(r["orijinal"]) for r in R)
    print(ad,"referans yanlis alarm",dict(c),"oran",round(q[0],2),round(q[-1],2))
D={r["id"]:r for r in o.oku("val")}
for m,p in o.pilot().items(): print(m,{i:b for i,r in p.items() if (b:=bozukluklar(D[i]["orijinal"],r["ham"],r.get("kesildi",False)))})
print(Counter((d["kaynak"],d["yeni"]) for ad in ("train","val") for r in o.oku(ad) for d in sade_kural(r["orijinal"])["degisiklikler"]).most_common(60))
