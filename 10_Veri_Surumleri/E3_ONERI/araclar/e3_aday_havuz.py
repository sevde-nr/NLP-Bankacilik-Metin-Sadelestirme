"""E3 aday havuzu (salt okunur kaynak: eski klasor ana_havuz_kalite_siniflandirma.csv).
Suzgecler E2 aday_sec.py ile ayni (A_TEMIZ, 35-130 kelime, parca/baslik/imza elemesi). Fark: E3 hata gruplarina gore
etiketleme; sizinti/benzerlik denetimi E2_FINAL train+val ve eski etiketleme havuzuna (350 kaynak, test kaynaklari dahil;
test.jsonl acilmaz) karsi yapilir. E2'de kullanilan 100 aday haric. Cikti elle inceleme icindir; secim elle yapilir."""
import csv, json, re, sys
from collections import Counter
from pathlib import Path
B = Path(__file__).resolve().parents[2]            # 10_Veri_Surumleri
sys.path.insert(0, str(B / "araclar"))
from ortak import tr_lower, NEG, oku_jsonl
csv.field_size_limit(10**8)
ESKI = Path(sys.argv[1])
havuz = list(csv.DictReader(open(ESKI / "ana_havuz_kalite_siniflandirma.csv", encoding="utf-8-sig")))
E2T, E2V = oku_jsonl(B / "E2_FINAL" / "train.jsonl"), oku_jsonl(B / "E2_FINAL" / "val.jsonl")
etiketli = [x["orijinal_metin"] for x in csv.DictReader(open(ESKI / "final_etiketleme_havuzu.csv", encoding="utf-8-sig"))]
etiketli += [r["orijinal"] for r in E2T + E2V]
KULLANILAN = {str(r["id"] - 10000) for r in E2T if r["id"] >= 10000}
def ng(t): w = tr_lower(t).split(); return {tuple(w[i:i+3]) for i in range(len(w)-2)}
EN = [ng(t) for t in etiketli]
def jmax(t):
    a = ng(t); return max((len(a & b) / len(a | b) for b in EN if a | b), default=0)
KOSUL = r"halinde|takdirde|durumunda|sürece|şartıyla|kaydıyla|koşuluyla|m[ae]dikç[ae]|m[ae]d[ıi]kç[ae]|[ae]rs[ae]\b|m[ae]zs[ae]"
G = {  # E3 hedef gruplari (aday etiketi; nihai grup elle atanir)
 "G1_istisna_cayma": lambda t: bool(re.search(r"cayma|istisna|hariç|haricinde|dışında|saklı", t)),
 "G2_taraf_sorumluluk": lambda t: len(set(re.findall(r"banka|müşteri|kefil|borçlu|kart hamili|tüketici|hesap sahibi|\bsiz", t))) >= 2 and bool(re.search(r"sorumlu|yükümlü|ödemek|bildir|ihbar|tebli", t)),
 "G3_olumsuzluk_yasak_muafiyet": lambda t: len(NEG.findall(t)) >= 2 or bool(re.search(r"yasak|muaf|ücretsiz|alınmaz|talep edilmez", t)),
 "G4_kosul_sonuc": lambda t: len(re.findall(KOSUL, t)) >= 2,
 "G5_hak_yetki_zorunluluk": lambda t: bool(re.search(r"yetkili|yetkisi|hakkı|[ae]bilir", t)) and bool(re.search(r"zorunda|yükümlü|mecbur|gerek|m[ae]l[ıi]d[ıi]r|zorunlu", t)),
 "G6_ucret_faiz_iade_odeme": lambda t: bool(re.search(r"ücret|faiz|komisyon|masraf|iade", t)) and bool(re.search(r"tahsil|öde|iade|\d", t)),
 "G7_coklu_kosul": lambda t: len(re.findall(KOSUL, t)) >= 3,
}
BANKA = {"akbank": "Akbank", "garanti": "Garanti BBVA", "isbankasi": "İş Bankası"}
aday = []
for x in havuz:
    if x["kalite_sinifi"] != "A_TEMIZ" or x["genel_aday_id"] in KULLANILAN: continue
    t = x["metin"].strip(); n = len(t.split())
    if not 35 <= n <= 130 or "?" in t[:80]: continue
    if not (t[0].isupper() or t[0].isdigit() or t[0] in "●•-") or not t.endswith("."): continue
    if re.search(r"[A-ZÇĞİÖŞÜ\-]{2,}(?:\s+[A-ZÇĞİÖŞÜ\-]{2,}){2,}", t) or re.search(r"İmza|Kurum İçi|Kişisel Veri İçermez|…|\.\.\.\.", t): continue
    if t.rstrip(".").split()[-1][:1].isupper() and len(t.split(".")[-2].split()) < 6: continue
    k = [p for p, f in G.items() if f(tr_lower(t))]
    if not k: continue
    aday.append((x, k))
print("on suzgec:", len(aday))
aday = [(x, k, jmax(x["metin"])) for x, k in aday]
aday = [a for a in aday if a[2] < 0.30]
print("E2_FINAL+etiketli ile Jaccard < 0.30:", len(aday))
# kendi icinde yakin kopya: once cok gruplu, az temsil edilen banka/kategori
say = Counter((a[0]["banka"], a[0]["kategori"]) for a in aday)
aday.sort(key=lambda a: (-min(len(a[1]), 3), say[(a[0]["banka"], a[0]["kategori"])], a[2], int(a[0]["genel_aday_id"])))
sec, ngs = [], []
for x, k, j in aday:
    n = ng(x["metin"])
    if any(len(n & m) / max(1, len(n | m)) >= 0.4 for m in ngs): continue
    sec.append((x, k, j)); ngs.append(n)
print("yakin kopya elendikten sonra:", len(sec))
print(Counter(BANKA[s[0]["banka"]] for s in sec)); print(Counter((BANKA[s[0]["banka"]], s[0]["kategori"]) for s in sec).most_common())
print(Counter(g for s in sec for g in s[1]))
with open(B / "E3_ONERI" / "aday_havuzu_e3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["genel_aday_id", "banka", "kategori", "belge_adi", "dosya_adi", "kaynak_url", "gruplar", "kelime", "etiketli_max_jaccard", "metin"])
    for x, k, j in sec:
        w.writerow([x["genel_aday_id"], BANKA[x["banka"]], x["kategori"], x["belge_adi"], x["dosya_adi"], x["kaynak_url"], ",".join(k), len(x["metin"].split()), round(j, 3), x["metin"].strip()])
