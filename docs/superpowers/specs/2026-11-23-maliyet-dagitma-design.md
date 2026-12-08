# Maliyet Dağıtma — Tasarım Taslağı

Durum: Kullanıcı ayrı Desk Page yaklaşımını seçti; bu tasarımın tamamı henüz onaylanmadı. Uygulama yapılmadı.

## Amaç ve sınır
Furisan için iki tarih arasındaki üretime ait işçilik ve genel üretim giderlerini Mikro'dan salt okunur alarak kilogram bazında ERPNext üretim maliyetlerine dağıtmak. Resmî muhasebe Mikro'dadır; Mikro'ya fiş yazılmaz. ERPNext'te maliyet ve ilgili muhasebe etkileri gerçek olduğundan kontrollü işlem şarttır. 770 giderleri kapsam dışıdır.

## Yaklaşımlar
- Seçilen: ayrı Frappe Desk Page; mevcut Landed Cost Voucher (LCV) ürün çekme, doğrulama ve maliyet güncelleme mantığı yeniden kullanılır. Kg dağıtımı manuel dağıtım alanlarına yazılır.
- Alternatif: standart LCV formunu genişletmek. Mikro ve dönem kontrolleri standart formu kalabalıklaştırdığı için seçilmedi.
- Ayrı özel stok/muhasebe motoru: mevcut LCV mantığını çoğaltacağı ve defter riski getireceği için seçilmedi.

## Akış
1. Başlangıç ve bitiş tarihi dahil seçilir; LCV kayıt tarihi bitiş tarihidir.
2. Aynı şirketin onaylı Manufacture Stock Entry belgeleri ve standart LCV'nin is_finished_item işaretli çıktı satırları getirilir. Repack'e doğrudan pay verilmez. Mamul ve yarı mamul üretim aşamaları dahildir. Fiş ve satır kimlikleri korunur.
3. Mikro muhasebe fişlerinden seçilen aralığın 720 ve 730 alt hesap hareketleri salt okunur çekilir; seçili gelir, kullanıcı istemediği hesapları çıkarır. Borç, alacak, net, hesap ve kaynak fiş detayı gösterilir. Açılış, kapanış, pasif, mahsup ve yansıtma hareketlerinin hangi filtreyle ele alınacağı finansal mutabakatla henüz doğrulanmamıştır; doğru kural doğrulanmadan canlı onay kullanılmaz.
4. Çıktılar stok birimine göre normalize edilir: kg ise doğrudan; diğerlerinde üretim satırının stok birimindeki miktarı, ürün kartındaki Kg satırındaki Furisan'ın onayladığı kg/stok-birimi katsayısı ile çarpılır. Bu yorum ERPNext'in standart alternatif UOM katsayı semantiğinden farklıdır; çekirdek dönüşüm değiştirilmez. Eksik/sıfır/çelişkili katsayıda dağıtım durur. Hesaplanan kg, kaynak miktar ve katsayı önizlenir, belgeyle birlikte anlık değerleri saklanır.
5. 720 ve 730 giderleri tek ortak kg havuzuna göre üretim satırlarına paylaştırılır. Her bir gider havuzu toplamı, satır payları ve genel toplam para birimi yuvarlaması dahil eşleşir. Kg, pay, 720, 730, toplam yük ve mevcut maliyet gösterilir; sonraki zincire etki test edilmedikçe tahmini toplam kesinmiş gibi sunulmaz.
6. Seçim kutusu 'Doğrudan onayla' varsayılan kapalıdır; kapalıysa LCV taslağı, açıksa önizleme ardından onaylı LCV oluşur. Taslak stok değerini değiştirmez. Doğrudan onay normal Frappe yetkileri ve onay uyarısı ile sınırlandırılır.

## Tekrar ve iptal
- Üretim fişi durumu bağlı LCV'den türetilir: maliyetlenmedi, taslakta bekliyor, maliyetlendi. Bağlı belgeye link verilir. Aynı fiş yeniden seçilmez. İptal sonrası geçerli kalan tüm bağlantılara göre durum hesaplanır.
- Bu sayfanın taslak/onaylı dağıtımları seçilen dönemle kısmen dahi çakışıyorsa gösterilir ve yeni dağıtım durdurulur. Taslakta düzeltme/silme, onaylı belgede iptal ve yeniden oluşturma yolu sağlanır; çakışma aralığı ve dağıtımın kaynak hesap/fiş anlık görüntüsü kalıcı izlenir. Kontroller istemciyle sınırlı kalmaz, eşzamanlı iki kullanıcı ve standart LCV formundan onay senaryoları sunucuda ele alınmalıdır.
- Kaydedilmiş Mikro kaynak verisi ile yeni okuma karşılaştırılır; fark ve kaynak gösterilir, değişiklik otomatik uygulanmaz. Aynı dönemin ikinci dağıtımı engellenir.

## Muhasebe ve güvenlik
720→721 ve 730→731 kavramsal eşlemedir; Mikro alt hesapları ile ERPNext uygun yaprak hesap eşlemeleri doğrulanmadan kayıt yapılmaz. Hesap tipi, şirket, masraf merkezi ve maliyet merkezi kontrolleri standart LCV ile doğrulanır. Mikro kimlik bilgileri sunucuda kalır; sadece yetkili kullanıcılara veri gösterilir. ERPNext stok defteri, ilgili GL ve repost süreçleri gerçek etkidir; Mikro bağımsızdır.

## Doğrulama şartları
- Gerçek kayda dayalı ve izole kontrollü senaryoda yarı mamul→mamul→Repack zincirinde, parti bazlı değerleme ve sonraki stok/GL etkilerini test et; başarısız/eksik repost varken kesin sonuç iddia edilmez.
- Mikro hesabı seçimi, açılış/kapanış/iade/iptal, başlangıç son gün, para birimi, toplamlar, kaynak değişikliği ve erişim hataları doğrulanır.
- Üretim miktarının stok birimi, katsayı, kg, negatif/sıfır ve para yuvarlaması doğrulanır; geçmiş dönemde güncel UOM katsayısı kullanımı açıkça gösterilir.
- Taslak/onay/iptal, çakışan tarihler, fiş mükerrerliği, eşzamanlı istek, izin ve standart LCV üzerinden gönderim yolları test edilir.
- Repack ek üretim giderinden pay almaz. Eksik dönüşümler örnekleri MMK 0028 ve YMM 0021 Ekim 2026 incelemesindedir; bu tarihli bulgular güncel kabul edilmez.

## Salt okunur boşluk analizi — 23.11.2026
- Mikro Ekim: iptal olmayan 720 net 2.556.842,54 TL, 730 net 2.077.917,85 TL. Örnek tediye fişlerinde doğrudan gider var; tüm tediye satırlarının dışlanması doğru değildir. Fiş tarihi, aktiflik, iptal, borç/alacak işareti, kapanış ve yansıtma işlemleri ayrıştırılmalı; mali müşavir ile dönem toplamı mutabakatı gerekir.
- Mikro 721/731 hesap kartlarının bulunması, yansıtma işleminin yapıldığını kanıtlamaz. ERPNext'te aynı dönem 730 giderleri de bulunmaktadır; örtüşme tek başına otomatik çift sayım kanıtı değildir. Gider, yansıtma, stok ve kâr raporları bir bütün olarak; 720/730 ve 721/731 kapanışları ve hesap düzeyinde mutabakat sağlanmadan net kâra etkisi varsayılmamalıdır.
- Çekirdek stock_entry.py 3012–3069: LCV satırındaki hesap alacaklandırılır; stok fişi çıktı satırındaki expense_account karşı kayıt ayağında kullanılır. Aynı modüldeki diğer stok kayıtlarıyla birlikte fişin tam borç/alacak etkisi incelenmeli; yalnızca bu iki satırdan nihai muhasebe sonucuna varılmamalıdır. Hesap eşlemesi ve geçmiş tarihlerdeki GL etkisi canlı işlemden önce doğrulanır.
- LCV güncellemesi kaynak stok fişinin stok/GL kayıtlarını yeniden işler ve sonraki hareketler için repost başlatır (landed_cost_voucher.py 494–537); LCV bitiş tarihi, tüm GL kayıtlarının o tarihe yazılacağını garanti etmez. Kuyruk bekliyor/başarısız/tamamlandı durumu ayrıca gösterilmelidir.
- Somut zincir, 20.11.2026: MAT-STE-2026-00999 2.700 kg YMM 0010 Armut Şurubu Şekerli üretir; MAT-STE-2026-01000 2.454 kg aynı ürünü tüketip 1.227 adet MMA 0001-1 Armut Konserve üretir. Aynı ürün/depo/zaman bağlantısı güçlüdür; şurup partisiz olduğundan belirli girdinin fiziksel olarak ilk fişten geldiği kesin değildir. Her üretim aşamasına pay verilmesi, bu ürün zincirine tek aşamalı ürünlerden daha yüksek ağırlık verebilir; bu, giderin toplamda iki kez dağıtılması demek değildir. Nihai maliyetin yayılımı henüz test edilmemiştir.
- Standart LCV bir Stock Entry için birden çok onaylı fişin payını toplayabilir. Sadece yeni sayfadaki engel yetersizdir; standart form, API ve eşzamanlı istekler için sunucu tarafında koruma tasarlanmalıdır. Diğer meşru LCV akışlarını bozacak genel kısıtın kapsamı ayrıca belirlenir.
- Dağıtım sonrasında döneme geçmiş tarihli üretim girilirse maliyet dışında kalabilir. Böyle bir üretim tespitinde uyarı ve dağıtımı gözden geçirme davranışı tasarlanmalı; üretimi genel olarak bloke etmek için ayrıca onay gerekir.
- MMK 0028 ve YMM 0021 için Ekim incelemesinde Kg dönüşümü eksikti; kapsamlı kart sayımındaki eksikler dönemsel üretim kapsamıyla karıştırılmamalıdır. Her fişte dönüştürme ve snapshot zorunludur.

## Hâlâ doğrulanacaklar
Mikro mizan ve kaynak fişlerinin mutabakatı; ERPNext 721/731 yaprak hesap eşlemesi ve üretim fişinin tam GL etkisi; yarı mamul→mamul→Repack/satış zincirinde izole LCV testi ve repost tamamlanması; sonradan girilen üretim fişlerinde izlenecek süreç. Hiçbiri yalnız tasarım seçiminin onaylanmasından dolayı canlıda uygulanmış sayılmaz.
