import json
import random
from pathlib import Path
import gelistirme_pilotu_v25 as g

p = Path("olcum_v25/e3/coklu_aday_v1")
r = json.loads((p / "sonuc.json").read_text(encoding="utf-8-sig"))
val = {int(x["id"]): x["orijinal"] for x in g.oku("val")}

out = []
key = {}
rng = random.Random(42)

for rid, rec in r["records"].items():
    out.append(f"\n# ID {rid}\n")
    out.append("KAYNAK:\n" + val[int(rid)])
    reports = list(rec["reports"].items())
    rng.shuffle(reports)
    key[rid] = {}

    for label, (aid, report) in zip("ABCDE", reports):
        key[rid][label] = aid
        out.append(f"\n## ADAY {label}\n")
        out.append("SADE:\n" + str(report.get("sadelestirilmis_metin", "")))
        out.append("KRITIK:\n" + json.dumps(
            report.get("kritik_bilgiler", {}),
            ensure_ascii=False, indent=2
        ))

(p / "kor_okuma.md").write_text("\n".join(out), encoding="utf-8")
(p / "kor_anahtar.json").write_text(
    json.dumps(key, indent=2), encoding="utf-8"
)

print("TAMAMLANDI: 9 kayit, 45 aday")
print(p / "kor_okuma.md")
