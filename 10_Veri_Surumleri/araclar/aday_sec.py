"""Eski calisma alanindan (salt okunur) yeni kayit adaylarini secer. Test dosyasi okunmaz;
sizinti kontrolu eski klasordeki etiketleme havuzu (350 kaynak metin) ve v1 train/val ile yapilir."""
import csv, json, re, sys
from collections import Counter
from ortak import *
csv.field_size_limit(10**8)
ESKI = Path(sys.argv[1])
havuz = list(csv.DictReader(open(ESKI / "ana_havuz_kalite_siniflandirma.csv", encoding="utf-8-sig")))
etiketli = [x["orijinal_metin"] for x in csv.DictReader(open(ESKI / "final_etiketleme_havuzu.csv", encoding="utf-8-sig"))]
etiketli += [r["orijinal"] for b in ("train", "val") for r in g.oku(b)]
def ng(t): w = tr_lower(t).split(); return {tuple(w[i:i+3]) for i in range(len(w)-2)}
E = [ng(t) for t in etiketli]
def jmax(t):
    a = ng(t); return max((len(a & b) / len(a | b) for b in E if a | b), default=0)
P = {
 "taraf": lambda t: len(set(re.findall(r"banka|müşteri|kart hamili|kefil|tüketici|borçlu|\bsiz|hesap sahibi", t))) >= 3 and len(re.findall(r"tahsil|bildir|öde|iade|talep|kapat|blok", t)) >= 2,
 "hak_yetki_yukumluluk": lambda t: bool(re.search(r"yetkili|yetkisi|hakkı|[ae]bilir", t)) and bool(re.search(r"zorunda|yükümlü|mecbur|gerek|m[ae]l[ıi]d[ıi]r|m[ae]l[ıi]s[ıi]n", t)),
 "olumsuzluk_istisna": lambda t: len(NEG.findall(t)) >= 2 or bool(re.search(r"istisna|saklı|hariç|dışında", t)),
 "kosul_yonu": lambda t: len(re.findall(r"halinde|takdirde|durumunda|sürece|şartıyla|kaydıyla|m[ae]dikç[ae]|m[ae]d[ıi]kç[ae]|[ae]rs[ae]\b|m[ae]zs[ae]", t)) >= 2,
 "iade_kapsam": lambda t: bool(re.search(r"iade|geri öde", t)) and bool(re.search(r"ücret|masraf|bedel|vergi|faiz", t)) and bool(re.search(r"hariç|dışında|kapsam|dahil", t)),
 "ihbar_bildirim_tahsilat": lambda t: len(re.findall(r"ihbar|bildir|tebli|tahsil|borç kayd|mahsup|takas", t)) >= 2,
 "sayisal_kip": lambda t: bool(re.search(r"\d", t)) and bool(re.search(r"en az|en geç|en fazla|azami|asgari|aşmamak|%", t)),
}
BANKA = {"akbank": "Akbank", "garanti": "Garanti BBVA", "isbankasi": "İş Bankası"}
aday = []
for x in havuz:
    if x["kalite_sinifi"] != "A_TEMIZ": continue
    t = x["metin"].strip(); n = len(t.split())
    if not 35 <= n <= 130 or "?" in t[:80]: continue
    if not (t[0].isupper() or t[0].isdigit() or t[0] in "●•-") or not t.endswith("."): continue   # parca metin
    if re.search(r"[A-ZÇĞİÖŞÜ\-]{2,}(?:\s+[A-ZÇĞİÖŞÜ\-]{2,}){2,}", t) or re.search(r"İmza|Kurum İçi|Kişisel Veri İçermez", t): continue
    if t.rstrip(".").split()[-1][:1].isupper() and len(t.split(".")[-2].split()) < 6: continue
    tl = tr_lower(t); k = [p for p, f in P.items() if f(tl)]
    if len(k) < 2: continue
    aday.append((x, k))
print("on suzgec:", len(aday))
aday = [(x, k, jmax(x["metin"])) for x, k in aday]
aday = [a for a in aday if a[2] < 0.30]
print("benzerlik < 0.30:", len(aday))
ONCEKI = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set()
HEDEF = int(sys.argv[3]) if len(sys.argv) > 3 else 5
aday = [a for a in aday if a[0]["genel_aday_id"] not in ONCEKI]
secim, belge, ban = [], Counter(), Counter()
def yakin(x): return any(len(ng(x["metin"]) & ng(s[0]["metin"])) / max(1, len(ng(x["metin"]) | ng(s[0]["metin"]))) >= 0.4 for s in secim)
for p in P:   # her oncelik icin 5 aday; cok kategorili adaylar once
    adaylar = sorted([a for a in aday if p in a[1]], key=lambda a: (-len(a[1]), a[2], a[0]["genel_aday_id"]))
    say = 0
    for x, k, j in adaylar:
        if say == HEDEF: break
        if yakin(x): continue
        if any(s[0]["genel_aday_id"] == x["genel_aday_id"] for s in secim): continue
        if belge[x["belge_adi"]] >= 2: continue
        if x["banka"] == "isbankasi" and ban["isbankasi"] >= len(P) * 5 // 4: continue
        if x["banka"] == "isbankasi" and say >= 1: continue   # oncelik basina en fazla 1 Is Bankasi
        secim.append((x, k, j, p)); belge[x["belge_adi"]] += 1; ban[x["banka"]] += 1; say += 1
for kat in ("Taşıt Kredisi", "Tüketici Kredisi"):
    eksik = 2 - sum(1 for q in secim if q[0]["kategori"] == kat)
    for x, k, j in sorted([a for a in aday if a[0]["kategori"] == kat], key=lambda a: (-len(a[1]), a[2])):
        if eksik <= 0: break
        if any(q[0]["genel_aday_id"] == x["genel_aday_id"] for q in secim) or yakin(x): continue
        secim.append((x, k, j, "kategori_dengesi")); eksik -= 1
print("secilen:", len(secim), dict(ban), Counter(s[0]["kategori"] for s in secim))
cik = CIKTI / "yeni_kayit_oneri" / (sys.argv[4] if len(sys.argv) > 4 else "aday_kisa_liste.csv")
with open(cik, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["sira", "oncelik", "tum_oncelikler", "genel_aday_id", "banka", "kategori", "belge_adi", "kaynak_url", "kelime", "etiketli_max_jaccard", "metin"])
    for i, (x, k, j, p) in enumerate(secim, 1):
        w.writerow([i, p, ",".join(k), x["genel_aday_id"], BANKA[x["banka"]], x["kategori"], x["belge_adi"], x["kaynak_url"], len(x["metin"].split()), round(j, 3), x["metin"].strip()])
print(cik)
