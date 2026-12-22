"""Mevcut kontrollerin (sayisal/hukuki/olumsuzluk) yuksek onemli uyarilarini kayit bazinda yazdirir; yeni kontrol degildir. Kullanim: python uyari_detay.py [id ...]"""
import json,sys
from ortak import *
from hukuki_kontrol import hukuki_kontrol
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from sayi_normalizasyonu import sayisal_kontrol
t2=json.load(open("yeni_kayit_taslak_2.json",encoding="utf-8"))
ids={10000+int(g) for g in t2}
sec=set(map(int,sys.argv[1:])) if len(sys.argv)>1 else ids
for r in oku_jsonl(CIKTI/"yeni_kayit_oneri"/"yeni_kayitlar.jsonl"):
    if r["id"] not in sec: continue
    o,s=r["orijinal"],r["sade"]; out=[]
    for u in sayisal_kontrol(o,s)["uyarilar"]:
        if u["onem"]=="yuksek": out.append("SAY:"+json.dumps({k:v for k,v in u.items() if k!="onem"},ensure_ascii=False)[:220])
    h=hukuki_kontrol(o,s)
    if not h["basarili"]:
        for k,v in h.items():
            if k!="basarili" and v not in (None,[],{},True,False,0): out.append("HUK:"+k+"="+json.dumps(v,ensure_ascii=False,default=str)[:300])
    for u in olumsuzluk_kontrolu(o,s)["uyarilar"]:
        if u["onem"]=="yuksek": out.append("NEG:"+json.dumps(u,ensure_ascii=False)[:220])
    if out: print(r["id"], *out, sep="\n  ")
