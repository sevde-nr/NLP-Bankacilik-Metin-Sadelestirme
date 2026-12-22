"""otomatik_uyarilar.csv'deki her uyariyi elle verilen inceleme kararlariyla eslestirir (gruplar/uyari_inceleme.json).
Kural: her uyari ya kayda ozel karar ya da acikca tanimlanmis genel gerekce ile kapanir; eslesmeyen uyari 'INCELENMEDI' kalir."""
import csv, json, re
from pathlib import Path
E3 = Path(__file__).resolve().parents[1]
inc = json.load(open(E3 / "gruplar" / "uyari_inceleme.json", encoding="utf-8"))
havuz = {x["genel_aday_id"]: x["metin"] for x in csv.DictReader(open(E3 / "aday_havuzu_e3.csv", encoding="utf-8-sig"), delimiter=";")}
out, acik = [], 0
for u in csv.DictReader(open(E3 / "otomatik_uyarilar.csv", encoding="utf-8-sig"), delimiter=";"):
    karar = gerekce = None
    k = inc.get(f"{u['id']}|{u['tur']}") if u["tur"] != "sayisal" else None
    if k: karar, gerekce = k
    elif u["tur"] == "sayisal" and inc.get(f"{u['id']}|sayisal|{json.loads(u['ayrinti'])['oge'][0]}"):
        karar, gerekce = inc[f"{u['id']}|sayisal|{json.loads(u['ayrinti'])['oge'][0]}"]
    elif u["tur"] == "sayisal":
        d = json.loads(u["ayrinti"]); oge = d["oge"][0]; kaynak = havuz[str(int(u["id"]) - 10000)]
        # paragraf/madde sira numarasi: kaynakta numara olarak gecip bir kurala ait olmayan baslik (kilavuz 3.5)
        if re.search(r"(?:^|\s|[A-ZÇĞİÖŞÜ]\.)" + re.escape(oge) + r"(?:\.|-|\s)", kaynak) and d["tur"] in ("sayi_kaybi", "gecersiz_kaynak", "gecersiz_tahmin", "hukuki_atif_kaybi"):
            k2 = inc.get(f"{u['id']}|sayisal|{oge}")
            if k2: karar, gerekce = k2
            elif re.search(r"(?:^|\.\s|\s)(?:[A-Z]\.)?" + re.escape(oge) + r"[.\-]?\s", kaynak) and not re.search(re.escape(oge) + r"\.? ?(?:no\.lu|nci|ncı|maddes|madde)", kaynak):
                karar, gerekce = "yanlis_alarm", f"'{oge}' kaynakta paragraf/madde sira numarasi; kilavuz 3.5 geregi sade metne yazilmaz (atif degil)"
    if not karar: karar, gerekce = "INCELENMEDI", ""; acik += 1
    out.append({**u, "inceleme_karari": karar, "gerekce": gerekce})
with open(E3 / "otomatik_uyarilar_inceleme.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]) if out else ["id"], delimiter=";"); w.writeheader(); w.writerows(out)
print("uyari:", len(out), "| incelenmemis:", acik)
for o in out:
    if o["inceleme_karari"] == "INCELENMEDI": print(" ", o["id"], o["tur"], o["ayrinti"][:150])
