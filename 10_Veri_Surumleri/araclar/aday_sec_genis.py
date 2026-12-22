"""Ikinci tur aday secimi. aday_sec.py'nin suzgecleri aynen calistirilir (dosya degistirilmez); ardindan:
Is Bankasi haric (karar bekliyor), ilk 32 kayit haric, ilk 32 kaynakla ve kendi aralarinda 3-gram Jaccard>=0.4 olanlar haric,
belge basina toplam (ilk 32 dahil) en fazla 5; en az 1 oncelik yapisi (2+ olanlar once, az temsil edilen kategoriler one alinir). Cikti elle inceleme icin sirali listedir; secim elle yapilir."""
import sys
from pathlib import Path
_s = (Path(__file__).parent / "aday_sec.py").read_text(encoding="utf-8")
_s = _s[:_s.index("ONCEKI =")].replace("if len(k) < 2: continue", "if len(k) < 1: continue")   # en az 1 oncelik yapisi
exec(_s)
import json
from collections import Counter
taslak = json.load(open(Path(__file__).parent / "yeni_kayit_taslak.json", encoding="utf-8"))
kh = {x["genel_aday_id"]: x for x in havuz}
onceki = [kh[i] for i in taslak]
belge = Counter(x["belge_adi"] for x in onceki)
secim = []
def yakin(t): return any(len(ng(t) & ng(o["metin"])) / max(1, len(ng(t) | ng(o["metin"]))) >= 0.4 for o in onceki + [s[0] for s in secim])
for x, k, j in sorted(aday, key=lambda a: (-min(len(a[1]), 2), a[0]["kategori"] in ("Hesap ve Mevduat", "Bankacılık Hizmetleri"), a[2], a[0]["genel_aday_id"])):
    if x["banka"] == "isbankasi" or x["genel_aday_id"] in taslak or belge[x["belge_adi"]] >= 5 or yakin(x["metin"]): continue
    secim.append((x, k, j)); belge[x["belge_adi"]] += 1
print("uzun liste:", len(secim), Counter(s[0]["kategori"] for s in secim), Counter(s[0]["banka"] for s in secim))
with open(CIKTI / "yeni_kayit_oneri" / "aday_uzun_liste_3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["sira", "tum_oncelikler", "genel_aday_id", "banka", "kategori", "belge_adi", "kaynak_url", "kelime", "etiketli_max_jaccard", "metin"])
    for i, (x, k, j) in enumerate(secim, 1):
        w.writerow([i, ",".join(k), x["genel_aday_id"], BANKA[x["banka"]], x["kategori"], x["belge_adi"], x["kaynak_url"], len(x["metin"].split()), round(j, 3), x["metin"].strip()])
