import json,csv,hashlib,collections,pathlib
E3=pathlib.Path(__file__).resolve().parents[1]; E2=E3.parent/"E2_FINAL"
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
L=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
Y,T,V,T2,V2=L(E3/'yeni_kayitlar.jsonl'),L(E3/'train.jsonl'),L(E3/'val.jsonl'),L(E2/'train.jsonl'),L(E2/'val.jsonl')
assert len(Y)==200 and T==T2+Y and V==V2 and sha(E3/'val.jsonl')==sha(E2/'val.jsonl')
R=json.load(open(E3/'kalite_raporu_grup4.json',encoding='utf-8'))
iz={r['id']:r for r in csv.DictReader(open(E3/'kaynak_izlenebilirlik.csv',encoding='utf-8-sig'),delimiter=';')}
U=list(csv.DictReader(open(E3/'otomatik_uyarilar_inceleme.csv',encoding='utf-8-sig'),delimiter=';'))
assert all(u['inceleme_karari']!='INCELENMEDI' for u in U)
kr={k['id']:k for k in R['kayitlar']} if isinstance(R['kayitlar'][0],dict) and 'id' in R['kayitlar'][0] else {}
H={'G1':('Hukuki istisna ve cayma hakkı',35),'G2':('Banka/müşteri/kefil sorumlulukları',35),'G3':('Olumsuzluk, yasak ve muafiyet',30),'G4':('Koşul-sonuç',30),'G5':('Hak/yetki/zorunluluk ayrımı',30),'G6':('Ücret, faiz, iade ve ödeme',25),'G7':('Birden fazla hukuki koşul',15)}
# dagilim
eg=collections.Counter(iz[str(r['id'])]['e3_hedef_grubu'] for r in Y)
bk=collections.Counter((r['banka'],r['kategori']) for r in Y)
with open(E3/'dagilim_raporu.md','w',encoding='utf-8') as f:
    f.write("# E3 dağılım raporu\n\n## E3 hedef grupları (her kayda tek birincil grup)\n\n| Grup | Açıklama | Hedef | Gerçekleşen | Fark |\n|---|---|---:|---:|---:|\n")
    for g,(a,h) in H.items(): f.write(f"| {g} | {a} | {h} | {eg[g]} | {eg[g]-h:+d} |\n")
    f.write(f"| | Toplam | 200 | {sum(eg.values())} | |\n\n## Banka\n\n| Banka | Yeni | E2 train | E3 train |\n|---|---:|---:|---:|\n")
    for b in sorted({r['banka'] for r in T}):
        f.write(f"| {b} | {sum(r['banka']==b for r in Y)} | {sum(r['banka']==b for r in T2)} | {sum(r['banka']==b for r in T)} |\n")
    f.write("\n## Kategori\n\n| Kategori | Yeni | E3 train |\n|---|---:|---:|\n")
    for k in sorted({r['kategori'] for r in T}): f.write(f"| {k} | {sum(r['kategori']==k for r in Y)} | {sum(r['kategori']==k for r in T)} |\n")
    f.write("\n## Banka × kategori (yeni kayıtlar)\n\n| Banka | Kategori | n |\n|---|---|---:|\n")
    for (b,k),n in sorted(bk.items()): f.write(f"| {b} | {k} | {n} |\n")
    f.write("\n## Belge çeşitliliği\n\n")
    bd=collections.Counter((iz[str(r['id'])]['banka'],iz[str(r['id'])]['belge_adi']) for r in Y)
    f.write(f"Farklı belge sayısı: {len(bd)}\n\n| Banka | Belge | n |\n|---|---|---:|\n")
    for (b,d),n in sorted(bd.items(),key=lambda x:-x[1]): f.write(f"| {b} | {d} | {n} |\n")
# benzerlik
with open(E3/'benzerlik_grup_cakisma_raporu.md','w',encoding='utf-8') as f:
    ids2={r['id'] for r in T2+V2}; g2={r['grup'] for r in T2+V2}
    f.write("# Benzerlik ve grup çakışması raporu\n\n")
    f.write(f"- Yeni kayıt ID çakışması (E2 train+val): {sum(r['id'] in ids2 for r in Y)}\n- Grup çakışması: {sum(r['grup'] in g2 for r in Y)}\n- Yeni kayıtlar içinde tekrar ID: {len(Y)-len({r['id'] for r in Y})}; tekrar orijinal: {len(Y)-len({r['orijinal'] for r in Y})}\n")
    f.write(f"- Yeni orijinal ile E2 train+val arasındaki en yüksek 3-gram Jaccard: {R['e2_max_jaccard']} (eşik 0.30)\n")
    f.write(f"- Yeni kayıtlar arası Jaccard ≥0.30 çift: {R['yeni_ic_030_ustu']} → 11419/11886 farklı banka (İş/Garanti), farklı tutar (250/150 TL) ve 11419'da ek 13 ay kuralı; gerekçeli kabul, istenirse çıkarılabilir\n")
    f.write("- Havuz aşamasında: aday kaynaklar etiketli 350 kaynakla (test kaynakları dahil, test kümesi açılmadan yalnız kaynak metinleri) Jaccard <0.30 filtresinden geçirildi; havuz içi yakın tekrarlar (≥0.40) elendi; E2'de kullanılan 100 aday dışlandı\n")
    b=R['benzerlik']; f.write(f"- Orijinal–sade benzerliği (vd.benzer): min {b['min']}, max {b['max']}, ort {b['ort']}; ≥0.80 kayıt yok (kaynağa çok yakın kayıtlar yeniden yazıldı)\n- Kritik bilginin sade cümleyi tekrar oranı: {R['kritik_tekrar']}\n")
# kalite raporu
with open(E3/'kalite_kontrol_raporu.md','w',encoding='utf-8') as f:
    us=collections.Counter(u['tur'] for u in U); uk=collections.Counter(u['inceleme_karari'] for u in U)
    f.write("# E3 kalite kontrol raporu\n\n")
    f.write(f"- Yeni kayıt: {len(Y)} (4 grup × 50); train {len(T)} = E2 {len(T2)} + {len(Y)}; val {len(V)} (E2 ile bayt-bayt aynı, SHA {sha(E3/'val.jsonl')[:16]}…)\n- E2_FINAL SHA256SUMS her çalıştırmada doğrulandı: {R['e2_final_sha_dogrulandi']}\n- Test kümesi açılmadı, kullanılmadı.\n")
    f.write(f"- Şema: 7 alan, kritik başlıkları ONCELIK listesinde, boş başlık yok (her kayıtta assert)\n- Otomatik uyarı: {len(U)} ({dict(us)}); {len(set(u['id'] for u in U))} kayıtta\n- İnceleme kararları: {dict(uk)}; incelenmemiş: 0\n- Gerçek hata bulunup düzeltilen kayıtlar (gruplar boyunca): ve/veya değişimi (11417, 12581), kesinlik/zorunluluk (10639, 10920, 11520), istisna algılama ('yurt dışında' 10582, 10854, 11418), eklenen sayı (10861), yanlış kritik başlık (11940, 11890), kaynağa çok yakın kayıtlar yeniden yazıldı (11680, 13609, 10881, 11416, 11845, 12013, 13636, 13165), alt/üst sınır ifadesi (12464), sayı tekrarı (13641), istisna ifadesi (10417)\n")
    f.write("- Yanlış alarm gerekçeleri `otomatik_uyarilar_inceleme.csv` içinde kayıt kayıt yazıldı. Sayısal uyarıların çoğu kaynaktaki paragraf/madde sıra numaralarıdır (kılavuz 3.5); otomatik kapatılan her biri bağlamıyla elle kontrol edildi.\n")
    f.write("- Kaynak ön eki: 12963 ve 13165'in havuz metninde sayfa üst bilgisi (Akbank adres/MERSİS) vardı; yalnızca bu ön ek orijinalden çıkarıldı, hüküm metni değişmedi. kaynak_sha256 ham havuz metninindir.\n")
    f.write("- Şüpheli olup ayrı tutulan kayıt: yok (şüpheli adaylar veri setine alınmadı, README'de reddedilen aday türleri listelendi).\n")
# inceleme metinleri
with open(E3/'inceleme_metinleri.md','w',encoding='utf-8') as f:
    f.write("# E3 yeni kayıtlar – inceleme metinleri (200)\n\n")
    for r in Y:
        z=iz[str(r['id'])]
        f.write(f"## {r['id']} — {r['banka']} / {r['kategori']} / grup {z['grup_no']} / {z['e3_hedef_grubu']}\n\nKaynak: {z['belge_adi']} ({z['dosya_adi']}); sayfa: {z['sayfa']}; {z['kaynak_url']}\n\n**Orijinal:** {r['orijinal']}\n\n**Sade:** {r['sade']}\n\n**Kritik:**\n")
        for k,v in r['kritik'].items():
            for x in v: f.write(f"- {k}: {x}\n")
        f.write("\n")
print(dict(eg), len(bd))
