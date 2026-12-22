import sys, random
import ortak as o
from hibrit_v26.kritik_cikar import kritik_cikar, KURALLAR
from kategori_kontrolu import KATEGORILER
def olc(ad, f):
    R=o.oku(ad); s={}
    for k in KATEGORILER:
        tp=fp=fn=0
        for r in R:
            a=bool(f(r['orijinal'])['kritik_bilgiler'].get(k)); b=bool(r['kritik'].get(k)); tp+=a and b; fp+=a and not b; fn+=b and not a
        p=tp/max(1,tp+fp); q=tp/max(1,tp+fn); s[k]=(round(p,2),round(q,2),round(2*p*q/max(1e-9,p+q),2),tp+fn)
    return s
if __name__=='__main__':
    for ad in ('train','val'): print(ad, olc(ad, kritik_cikar))
    R=o.oku('train'); random.seed(3)
    for k in ('hak_yetki','tutar_oran','yukumluluk','kosul','sure','kisitlama_yasak'):
        print('==',k)
        for tip in ('KACAN','FAZLA'):
            c=[r for r in R if bool(r['kritik'].get(k))==(tip=='KACAN') and bool(kritik_cikar(r['orijinal'])['kritik_bilgiler'].get(k))!=(tip=='KACAN')]
            for r in random.sample(c,min(7,len(c))): print(tip, (r['kritik'][k] if tip=='KACAN' else [x[:130] for x in kritik_cikar(r['orijinal'])['kritik_bilgiler'][k]])[:1])
