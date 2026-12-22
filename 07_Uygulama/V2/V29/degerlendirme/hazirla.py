"""Kor degerlendirme dosyalari: 50 val kaydi, 3 sistem. Uretim yapmaz.
Ayni metni ureten sistemlerin metni bir kez puanlanir; anahtar bunu izler.
Cikti sunulamayan kayitlar anahtarda durur ve puanla.py'de basarisiz sayilir."""
import hashlib, json, random, secrets, sys
from pathlib import Path
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B.parent / "deneyler"))
from gpu_val_analiz import SISTEM, D, IDS
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as H
from openpyxl.worksheet.datavalidation import DataValidation

ADLAR = {"islem": "İşlem", "kosul": "Koşul", "sure": "Süre", "tutar_oran": "Tutar / oran", "yukumluluk": "Yükümlülük", "hak_yetki": "Hak / yetki", "kisitlama_yasak": "Kısıtlama / yasak", "sonuc": "Sonuç"}
SISTEMLER = ("E3_ham", "V2.8", "V2.9")
ANAHTAR = B / "ANAHTAR_PUANLAMA_BITMEDEN_ACMAYIN" / "anahtar.json"
DHY = ("D", "H", "Y")
METIN = [("Anlam (0-2)", ("0", "1", "2")), ("Taraf", DHY), ("Yetki", DHY), ("Yükümlülük", DHY), ("Koşul", DHY), ("İstisna", DHY), ("Sayısal bilgi", DHY),
         ("Sadelik (1-5)", tuple("12345")), ("Akıcılık (1-5)", tuple("12345")), ("En ağır hata", ("Yok", "Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayı", "Eksik hüküm", "Uydurma", "Anlaşılmaz dil", "Diğer")), ("Not", None)]
KRITIK = [("Doğruluk (0-2)", ("0", "1", "2")), ("Tamlık (0-2)", ("0", "1", "2")), ("Yanlış madde sayısı", None), ("Uydurma var mı", ("E", "H")), ("Not", None)]
YONERGE = [
    ("Amaç", "Her satırdaki adayı yalnızca soldaki kaynak metne göre puanlayın. Adayların hangi sistemden geldiği bilinmez."),
    ("Doldurulacak hücreler", "Önce aşağıdaki iki sarı hücreyi, sonra Metin ve Kritik sayfalarındaki sarı hücreleri doldurun. Not sütunu isteğe bağlıdır. Diğer değerlendiriciyle sonuçları karşılaştırmadan bitirin."),
    ("Anlam (0-2)", "2: Hukuki anlam tam korunmuş. 1: Küçük kayıp veya belirsizlik var, müşterinin hak ve yükümlülüğü değişmiyor. 0: Hak, yükümlülük, taraf, koşul veya sonuç değişmiş, ya da önemli bir hüküm eksik."),
    ("D / H / Y", "D: doğru korunmuş. H: hatalı veya eksik. Y: kaynakta bu tür bilgi yok ve adayda da eklenmemiş. Kaynakta yokken aday eklemişse H yazın."),
    ("Taraf", "Eylemi yapan, hakkı olan ve ödemeyi alan kişi aynı mı? 'Biz' bankadır, 'siz' müşteridir."),
    ("Yetki / Yükümlülük", "'-ebilir' yetki, 'zorundadır / yükümlüdür / -malıdır' yükümlülüktür. Biri diğerine veya kesin ifadeye dönmüşse H."),
    ("Koşul / İstisna", "Koşullar ve 'hariç, dışında, yalnızca' gibi sınırlar korunmuş mu?"),
    ("Sayısal bilgi", "Tutar, oran, süre, tarih ve bunların neye ait olduğu aynı mı? 'On dört' ile '14' eşittir."),
    ("Sadelik (1-5)", "1: kaynakla aynı zorlukta. 3: belirgin biçimde daha kolay. 5: konuyu bilmeyen müşteri bir okuyuşta anlar. Anlam hatasını burada cezalandırmayın."),
    ("Akıcılık (1-5)", "1: anlaşılmaz veya bozuk Türkçe. 3: anlaşılır, birkaç hata var. 5: hatasız."),
    ("Kritik: Doğruluk", "2: bütün maddeler doğru. 1: küçük hata var. 0: en az bir madde hak, yükümlülük, sayı veya tarafı yanlış veriyor. Kaynaktan aynen alınmış madde doğrudur."),
    ("Kritik: Tamlık", "2: önemli bilgilerin tamamı var. 1: ikincil bir bilgi eksik. 0: önemli bir koşul, süre, tutar, hak veya yükümlülük eksik."),
    ("Örnek", "Kaynak: 'Ücreti hesabınızdan tahsil edebiliriz.'  Aday: 'Ücreti hesabınızdan tahsil edebilirsiniz.'  Puan: Anlam 0, Taraf H, Yetki D, Yükümlülük Y, Koşul Y, İstisna Y, Sayısal Y, Sadelik 2, Akıcılık 5, En ağır hata Taraf."),
]
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
SARI, BAS, INCE = PatternFill("solid", fgColor="FFF9DB"), PatternFill("solid", fgColor="1F3A5F"), Side(style="thin", color="D0D5DD")

def kritik_yaz(k):
    return "\n".join(f"{ADLAR.get(b, b)}:\n" + "\n".join(f"  - {m}" for m in L) for b, L in k.items() if isinstance(L, list) and L)

def sayfa(wb, ad, satirlar, olcut, aday_basligi):
    s = wb.create_sheet(ad); bas = ["Kod", "Kaynak metin", aday_basligi] + [o[0] for o in olcut]
    s.append(bas)
    for x in satirlar:
        s.append(x)
    n = len(satirlar) + 1
    for c, w in enumerate([9, 62, 62] + [13 if o[0] != "Not" else 34 for o in olcut], 1):
        s.column_dimensions[H(c)].width = w
    for c in s[1]:
        c.font, c.fill, c.alignment = F(bold=True, color="FFFFFF"), BAS, Alignment(wrap_text=True, vertical="center", horizontal="center")
    s.row_dimensions[1].height = 32
    for r in s.iter_rows(min_row=2, max_row=n, max_col=len(bas)):
        uz = max(sum(max(1, -(-len(p) // 60)) for p in str(c.value or "").split("\n")) for c in r[:3])
        s.row_dimensions[r[0].row].height = min(409, 13.5 * uz + 8)
        for c in r:
            c.font, c.border = F(), Border(bottom=INCE, right=INCE)
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left" if c.column in (2, 3, len(bas)) else "center")
            if c.column > 3:
                c.fill = SARI
            else:
                c.data_type = "s"
    for i, (b, d) in enumerate(olcut, 4):
        if d:
            v = DataValidation(type="list", formula1='"' + ",".join(d) + '"', allow_blank=True, showErrorMessage=True, errorTitle="Geçersiz değer", error="Listeden seçin.")
        elif b == "Yanlış madde sayısı":
            v = DataValidation(type="whole", operator="between", formula1="0", formula2="50", allow_blank=True, showErrorMessage=True, errorTitle="Geçersiz değer", error="0-50 arası tam sayı girin.")
        else:
            continue
        s.add_data_validation(v); v.add(f"{H(i)}2:{H(i)}{n}")
    s.conditional_formatting.add(f"D2:{H(len(bas) - 1)}{n}", FormulaRule(formula=["LEN(D2)>0"], fill=PatternFill("solid", bgColor="E3F4E8")))
    s.freeze_panes = "D2"; s.sheet_view.zoomScale = 90
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True; s.print_title_rows = "1:1"

def main():
    if ANAHTAR.exists():
        sys.exit("Anahtar zaten var; yeniden karistirma puanlari gecersiz kilar.")
    R, metin, kritik, eslesme, kullanilan = secrets.SystemRandom(), {}, {}, [], set()

    def kod(on):
        while True:
            k = on + "".join(R.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
            if k not in kullanilan:
                kullanilan.add(k); return k

    for i in IDS:
        for s in SISTEMLER:
            t, k = SISTEM[s][i]
            y = kritik_yaz(k) if t and k else ""
            m = metin.setdefault((i, t), kod("M")) if t else None
            c = kritik.setdefault((i, y), kod("K")) if t else None
            eslesme.append({"id": i, "sistem": s, "cikti_var": bool(t), "metin_kodu": m, "kritik_kodu": c})
    dosya = {}
    for d in (1, 2):
        wb = Workbook(); g = wb.active; g.title = "Yönerge"
        g["A1"] = "Bankacılık metni sadeleştirme: kör değerlendirme"; g["A1"].font = F(size=14, bold=True)
        g["A3"], g["A4"] = "Değerlendirici adı veya rumuzu", "Değerlendirici türü"
        for h in ("B3", "B4"):
            g[h].fill, g[h].font, g[h].border = SARI, F(), Border(INCE, INCE, INCE, INCE)
        v = DataValidation(type="list", formula1='"İnsan,Hukukçu,Yapay zekâ"', allow_blank=True, showErrorMessage=True); g.add_data_validation(v); v.add("B4")
        for r, (a, b) in enumerate(YONERGE, 6):
            g.cell(r, 1, a); g.cell(r, 2, b); g.row_dimensions[r].height = 15 * max(1, -(-len(b) // 95)) + 6
        for r in range(3, 6 + len(YONERGE)):
            g.cell(r, 1).font = F(bold=True); g.cell(r, 1).alignment = Alignment(vertical="top", wrap_text=True)
            g.cell(r, 2).alignment = Alignment(vertical="top", wrap_text=True)
            if r > 5: g.cell(r, 2).font = F()
        g.column_dimensions["A"].width, g.column_dimensions["B"].width = 30, 105
        # Kayitlar rastgele; ayni kaydin adaylari yan yana ama rastgele sirada.
        for ad, kume, olcut, b in (("Metin", metin, METIN, "Aday sade metin"), ("Kritik", kritik, KRITIK, "Aday kritik bilgiler")):
            sira = list(IDS); R.shuffle(sira); satir = []
            for i in sira:
                a = [(k, v) for (j, v), k in kume.items() if j == i]; R.shuffle(a)
                satir += [[k, D[i]["orijinal"].strip(), v] for k, v in a]
            sayfa(wb, ad, satir, olcut, b)
        p = B / f"kor_degerlendirme_degerlendirici_{d}.xlsx"; wb.save(p); dosya[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    ANAHTAR.write_text(json.dumps({"aciklama": "Puanlama bitmeden acmayin.", "kapsam": "val, 50 kayit; gelistirme verisi, bagimsiz test degil", "bos_dosya_sha256": dosya, "eslesme": eslesme}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("metin", len(metin), "kritik", len(kritik), "ciktisiz", sum(not e["cikti_var"] for e in eslesme))

if __name__ == "__main__":
    main()
