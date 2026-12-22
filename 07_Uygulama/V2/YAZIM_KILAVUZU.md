# Referans yazım kılavuzu (veri v2) — TASLAK

Tarih: 2026-12-18. Durum: **2. bölüm onaylandı; diğer bölümler inceleniyor**. Örnekler yalnızca train kümesinden alınmıştır.

Amaç: Aynı tür hüküm her kayıtta aynı biçimde sadeleştirilsin; model tek ve tutarlı bir yazım öğrensin.

## 1. Değişmeyecek bilgiler (kesin kurallar)

Sade metinde aşağıdakilerin hepsi kaynakla aynı anlamda bulunur. Biri eksikse referans hatalıdır.

| Öğe | Kural | Train örneği |
|---|---|---|
| Sayı, tutar, oran, tarih, süre, telefon, internet adresi | Aynen yazılır. Yazıyla verilenler rakamla yazılabilir: "otuz gün" -> "30 gün" | 50: "444 25 25" korunmalı |
| Hukuki atıf | Metin içinde başka bir kurala yapılan atıf numarasıyla yazılır: kanun, tebliğ, Resmî Gazete, sözleşmenin başka bir maddesi veya bölümü. "İlgili kanun" yetmez. Paragraf sıra numarasıyla karıştırılmaz (bkz. 3.5) | 38: "5411 Sayılı Kanun'un 60. maddesi"; 4: "sözleşmenin 24. maddesinde" |
| Niteleyiciler | en az, en geç, en fazla, azami, asgari, yalnızca, sadece, hariç, ve/veya, müteselsil korunur | 9, 18: "müteselsilen sorumlu" |
| Bağlaçlar | "veya" ile "ve" birbirine dönüşmez; "ve/veya" kısaltılmaz | 34: "talebinin olmaması **veya** ... kullanılmaması" |
| Olumsuzluk | Olumlu/olumsuz yön korunur; "caymamış sayılır" ile "cayma hakkı kullanılmamış sayılır" eşdeğerdir | 312: "caymamış sayılırsınız" korunmuş |
| Kesinlik | "-ecektir/-ir" (kesin) ile "-ebilir" (yetki/olasılık) birbirine dönüşmez | 50: "verilecektir" -> "verilir" (doğru), "verilebilir" (yanlış) |
| İstisna ve kapsam | "-medikçe", "saklı kalmak kaydıyla", "hariç", "dışında", "aksi takdirde" ve hükmün hangi ürüne uygulandığı korunur | 23: yalnızca üç aydan uzun ertelemeli/taksitli kredilerde |
| Taraf | Hak, yükümlülük ve eylem aynı tarafta kalır | 66: bankanın sorumsuzluğu |
| Beyan | Müşterinin "kabul, beyan ve taahhüt" ettiği hususlar beyan olarak kalır | 25: "5 sayfalık formu okudum" |

## 2. Hitap (onaylandı, 2026-12-18)

- **Kural:** Kaynak müşteriye "siz" diye hitap ediyorsa sade metin de "siz" der. "Biz / Bankamız / tarafımızca" her zaman "banka" olur. Kaynak üçüncü kişi kullanıyorsa ("Müşteri ... kabul eder") sade metin de taraf adını kullanır.
- Gerekçe: Hedef okuyucu müşteridir; "siz" en anlaşılır biçimdir. id 101+ kayıtların %96'sı zaten böyle yazılmıştır.
- Etki: id 1-100 grubunda 23 kayıt (train 17, val 6) bu kurala uymuyor; anlam hatası değil, biçim farkı.

## 3. Sadeleştirme (yapılması gerekenler)

1. Uzun cümle, her cümlede tek hüküm kalacak şekilde bölünür.
2. Ağır terim gerekiyorsa korunur ve ilk geçtiği yerde parantezle açıklanır: "muaccel (hemen ödenmesi gereken)".
3. Edilgen ve dolaylı yapılar, taraf açıksa etken yapılır: "Banka'ca bildirilecektir" -> "Banka bildirir".
4. Kaynaktaki tekrar eden açıklamalar ("Bir başka deyişle ...") bir kez yazılır (train 12).
5. **Paragraf sıra numarası** sade metne yazılmaz. Bu, paragrafın başında yalnızca belgedeki yerini gösteren numara veya başlıktır: "4.1.3.", "2.9.", "Madde 4-", "3-ERKEN ÖDEME", "26.". Bir kural taşımaz; sayısal kontrol bunu kritik sayı saymaz ve `madde_no` alanında ayrıca raporlar.
   - Ayırt etme: Numara paragrafın başında duruyor ve cümlenin parçası değilse sıra numarasıdır. Cümlenin içinde başka bir hükme gönderme yapıyorsa ("işbu sözleşmenin 24. Maddesinde belirtilen", "D bölümünün 7. maddesinde") hukuki atıftır ve korunur (1. bölüm).
   - Train 4 iki türü birlikte içerir: "Madde 4-" sıra numarasıdır, yazılmaz; "24. Maddesinde belirtilen akdi faiz" atıftır, korunur.
   - Kaynağın sonundaki soru biçimindeki başlık ("... Ne Olur?") da yazılmaz.
6. Bilgi eklenmez, yorum yapılmaz. Hesap örneği, tavsiye veya sonuç çıkarımı eklenmez.
7. Hedef: kaynaktan belirgin biçimde daha kolay okunan metin. Kaynağın cümlelerini aynen kopyalayan referans yeterli sayılmaz (D5, sonraki aşama).

## 4. Kritik bilgiler

1. Her bilgi **tek başlıkta** yazılır. Birden fazla başlığa uyuyorsa en özgül başlık seçilir:
   kisitlama_yasak > yukumluluk > hak_yetki > tutar_oran > sure > kosul > sonuc > islem
2. **Tekrar temizlenirken bağlantılar korunur.** Bir hüküm koşula, tarafa, süreye veya başka bir yükümlülüğe bağlıysa bu bağlantı kalan bilgide yazılı olmalıdır. Bağlantıyı yalnızca başka bir başlıkta bırakıp hükmü çıplak bırakmak tekrar temizliği değil, bilgi kaybıdır.
   - Doğru: `hak_yetki`: "Birbirini izleyen en az iki taksit ödenmezse banka kalan borcun tamamını talep edebilir." Koşul (`kosul`: "Birbirini izleyen en az iki taksitin ödenmemesi") ayrıca yazılabilir; hüküm koşulsuz kalmadığı için bu tekrar sayılmaz.
   - Yanlış: `hak_yetki`: "Banka kalan borcun tamamını talep edebilir." (koşul ve süre yalnızca başka başlıkta).
   - Kural: Silinecek bilgi, kalan bilgiye eklenmesi gereken bir koşul, taraf, süre veya yükümlülük taşıyorsa önce o öğe kalan bilgiye taşınır, sonra tekrar silinir. Taşınamıyorsa silinmez; inceleme notu düşülür.
   - Aynı başlıkta anlamca aynı iki bilgi varsa, bağlantıları eksiksiz olan tutulur.
3. Başlık tanımları:
   - **islem:** hükmün konusu olan işlem; ad öbeği ("Kredinin erken ödenmesi").
   - **kosul:** hükmün geçerli olması için gereken durum; ad öbeği ("Taksitin vadesinde ödenmemesi").
   - **sure:** süre, tarih, başlangıç-bitiş ("30 gün içinde").
   - **tutar_oran:** tutar, oran, ücret, faiz ("%15 BSMV").
   - **yukumluluk:** bir tarafın yapmak zorunda olduğu ("-malı", "zorundadır", "gerekir").
   - **hak_yetki:** bir tarafın yapabildiği ("-ebilir", "hakkı vardır") (train 65: noter masrafı tahsili yetkidir).
   - **kisitlama_yasak:** yapılamayan veya sınırlanan ("-amaz", "yalnızca", "en fazla").
   - **sonuc:** koşul gerçekleşince doğan sonuç.
4. Kritik bilgi kısa ve kaynağa dayalıdır; sade metnin cümlesini olduğu gibi kopyalamaz.
5. Yalnızca kaynakta bilgisi olan başlıklar kullanılır. Kaynakta olmayan sayı veya taraf yazılmaz.
6. **Sade metin ile kritik bilgi arasındaki ilişki tek yönlüdür:**
   - Sade metin eksiksizdir: kaynaktaki her hüküm ve 1. bölümdeki her öğe sade metinde bulunur.
   - Kritik bilgi sade metnin seçilmiş özüdür. Sade metindeki her ayrıntıyı tekrar etmek zorunda değildir.
   - Kritik bilgide geçen her ayrıntı (sayı, atıf, niteleyici, koşul, taraf) sade metinde de bulunur ve aynı anlamdadır. Sade metinde olmayan bilgi kritik bilgiye yazılmaz.
   - Örnek: Train 38'de "5411 Sayılı Kanun'un 60. maddesi" kritik bilgide var ama sade metinde yok; düzeltilecek olan sade metindir. Bu nedenle kanun numarasını tüm başlıklara yaymak gerekmez.

## 5. Uygulama

- Kılavuz yalnızca v2 için geçerlidir; orijinal veri ve test kümesi değişmez.
- Düzeltme önerileri: `olcum_v25\veri_v2_oneriler.csv` (onay sütunu sizin içindir).
- D3 (kritik bilgi tekrarları) ve D5 (kaynağa çok yakın metinler) bu kılavuzun 3.7, 4.1 ve 4.2 kurallarına göre sonraki aşamada ele alınır.
