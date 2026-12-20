# Bölüm 26: Temporal'ı Test Etmek

Temporal workflow'ları genellikle bir şirketin en kritik süreçlerini yürütür: ödemeler, siparişler, onaylar. Bu tür kodu test etmeden üretime göndermek istemezsiniz. Ama Temporal kodunu test etmenin kendine özgü zorlukları vardır: Workflow'lar bir sunucuya ihtiyaç duyar, activity'ler dış servislerle konuşur, bazı süreçler günler sürer ve en sinsi hatalar (belirlenimsizlik) ancak kod değiştikten sonra, çalışan workflow'lar yeniden oynatılırken ortaya çıkar.

Temporal'ın Python kütüphanesi bu zorlukların her biri için bir araç sunar. 20. bölümde öğrendiğiniz `pytest` bilgisini temel alarak bu bölümde şunları öğreneceksiniz:

- Activity'leri tek başına, Temporal sunucusu olmadan test etmek: `ActivityEnvironment`
- Workflow'ları geçici bir test sunucusunda, sahte activity'lerle test etmek
- Günler süren workflow'ları **zamanı atlayarak** saniyeler içinde test etmek
- Sinyal ve sorguları testlerde kullanmak
- Kod değişikliklerinin çalışan workflow'ları bozup bozmayacağını **yeniden oynatma testleriyle** dağıtımdan önce yakalamak

Bu bölümdeki testler önceki bölümlerde yazdığımız workflow'ları sınıyor; yeni bir uygulama yazmıyoruz.

## 26.1 Hazırlık: Asenkron testler ve ortak fikstür

Temporal'ın bütün API'si asenkron olduğu için test fonksiyonlarımız da `async def` olacak. pytest asenkron testleri kendi başına çalıştıramaz; bunun için **pytest-asyncio** eklentisi gerekir (`uv add --dev pytest-asyncio`). Eklenti kurulduktan sonra asenkron testleri `@pytest.mark.asyncio` ile işaretlersiniz.

Testlerin çoğu bir Temporal sunucusuna ihtiyaç duyacak. Her testte aynı hazırlık kodunu yazmak yerine bir **fikstür** (fixture) tanımlıyoruz. Fikstür, pytest'in bir teste otomatik olarak sağladığı hazır bir kaynaktır: Test fonksiyonu parametresinde fikstürün adını yazdığında, pytest fikstürü çalıştırır ve ürettiği değeri teste verir. Fikstürleri `conftest.py` adlı bir dosyaya koyarsanız, aynı klasördeki bütün test dosyaları onları kullanabilir:

<<<kod: bolum26/conftest.py>>>

- `@pytest_asyncio.fixture`, asenkron bir fikstür tanımlar. `yield`'den önceki kod testten önce, sonraki kod (burada `async with` bloğunun kapanışı) testten sonra çalışır; 9. bölümdeki üreteçleri ve bağlam yöneticilerini hatırlayın.
- **`WorkflowEnvironment.start_time_skipping()`**, test için özel olarak yapılmış, hafif bir Temporal sunucusu başlatır. İlk kullanımda sunucu programını internetten indirir, sonraki kullanımlarda önbellekten çalıştırır. En önemli özelliği **zamanı atlayabilmesidir**: Bir workflow bir zamanlayıcıda beklerken ve yapılacak başka bir iş yokken, test sunucusu saati doğrudan zamanlayıcının bitiş anına ilerletir. Üç günlük bir bekleme gerçekte milisaniyeler sürer.
- Önceki bölümlerin klasörlerini `sys.path`'e ekleyerek oradaki modülleri içe aktarabilir hâle getiriyoruz. Kendi projelerinizde testler genellikle aynı paketin içinde durur; bu satırlara ihtiyacınız olmaz.

Başka bir seçenek, `WorkflowEnvironment.start_local()`'dır: 21. bölümde kurduğumuz geliştirme sunucusunun tam bir kopyasını başlatır. Zaman atlamaz, ama gerçek sunucuyla birebir aynı davranır. Zamanlayıcı içermeyen testlerde ikisi de iş görür.

## 26.2 Activity'leri tek başına test etmek

Activity'ler sıradan Python fonksiyonları olduğu için onları doğrudan çağırarak test edebilirsiniz; ama `activity.info()` ya da `activity.heartbeat()` kullanan bir activity, Temporal'ın içinde çalışmadığında hata verir. **`ActivityEnvironment`**, activity'yi sahte bir Temporal bağlamında çalıştırır: Bilgileri siz belirlersiniz, kalp atışlarını yakalarsınız, isterseniz iptal edersiniz. Sunucu gerekmez.

23\. bölümdeki kalp atışlı `belgeleri_isle` activity'sini test edelim:

<<<kod: bolum26/test_aktivite.py>>>

<<<cikti: bolum26/test_aktivite.py>>>

- `ortam.on_heartbeat`, activity'nin gönderdiği her kalp atışında çağrılan bir fonksiyon. Kalp atışlarını bir listede topladık ve ilk denemenin 6. belgede çökmeden önce beş kalp atışı gönderdiğini doğruladık.
- `ortam.info`, activity'nin `activity.info()` ile göreceği bilgilerdir. İkinci testte `dataclasses.replace` ile bir kopyasını oluşturup deneme numarasını 2'ye, önceki kalp atışı bilgisini `[5]`'e ayarladık. Böylece 23. bölümdeki "kaldığı yerden devam" davranışını, gerçek bir çökme ve yeniden deneme yaşamadan test ettik.
- `ortam.run(fonksiyon, argümanlar...)`, activity'yi bu bağlamda çalıştırır ve sonucunu döndürür.

## 26.3 Workflow'ları sahte activity'lerle test etmek

Bir workflow'u test ederken gerçek activity'leri çalıştırmak çoğu zaman istenmez: Gerçek bir karttan para çekmek, gerçek bir kargo kaydı açmak ya da ücretli bir dil modelini çağırmak istemezsiniz. Temporal'da activity'ler **adlarıyla** çağrılır; bu yüzden aynı adla kaydedilmiş sahte bir activity, workflow'un gözünde gerçeğinden ayırt edilemez:

<<<kod: bolum26/test_siparis.py>>>

<<<cikti: bolum26/test_siparis.py>>>

- `@activity.defn(name="karttan_cek")`, fonksiyonun adı ne olursa olsun activity'yi "karttan_cek" adıyla kaydeder. Worker'a gerçek activity'ler yerine bunları verdik.
- İlk test, workflow'un doğru sonucu döndürdüğünü ve activity'leri doğru sırayla çağırdığını doğruluyor; 20. bölümdeki "sonuç ve yol" testlerinin Temporal karşılığı.
- İkinci test bir hata yolunu sınıyor: Kargo activity'si kalıcı bir hata fırlattığında workflow ne yapıyor? `SiparisAkisi` hatayı yakalamadığı için `ActivityError` workflow'un dışına taşıyor ve workflow **başarısız** oluyor. Bu, 22. bölümdeki "workflow kodundaki hatalar workflow'u askıya alır" kuralının önemli bir istisnasıdır: `ActivityError` gibi Temporal'ın kendi hata türleri (`ApplicationError` da bunlardan biridir) workflow'u askıya almaz, başarısız kılar. Test bunu belgeliyor; sipariş akışına bir saga eklemeye karar verirseniz (25. bölüm), bu test size neyin değiştiğini hatırlatacak.

Her test kendi test sunucusunu aldığı için workflow kimlikleri testler arasında çakışmaz. Sunucunun başlaması 0,1 saniye kadar sürüyor; yine de test sayısı arttıkça fikstürü dosya ya da oturum düzeyinde paylaşmak isteyebilirsiniz.

## 26.4 Zamanı atlamak

Zamanı atlayan test sunucusunun asıl değeri, zamanlayıcı içeren workflow'larda ortaya çıkar. 24. bölümdeki masraf onay akışını, gerçek ayarıyla (üç günlük onay süresi) test edelim:

<<<kod: bolum26/test_onay.py>>>

<<<cikti: bolum26/test_onay.py>>>

- **İlk test** mutlu yolu sınıyor: Workflow'u başlat, sorguyla durumunu kontrol et, onay sinyali gönder, sonucu ve son durumu doğrula. Sinyaller ve sorgular testlerde de üretimdeki gibi tutamaç üzerinden gönderilir.
- **İkinci test**, kimse karar vermediğinde ne olduğunu sınıyor. Workflow üç gün bekliyor, ama test birkaç saniyeden kısa sürdü; bunu `gecen < 5` ile ayrıca doğruladık. Bekleyen tek şey zamanlayıcı olduğu için test sunucusu saati üç gün ileri aldı.
- **Üçüncü test**, zamanı elle ilerletiyor: `ortam.sleep(timedelta(days=2))`, test sunucusunun saatini iki gün ileri sarar. Bu noktada workflow'un hâlâ onay beklediğini sorguyla doğruladık, sonra ret sinyali gönderdik. "Süre dolmadan gelen karar geçerli olmalı" gibi zamana bağlı iş kurallarını böyle test edersiniz.

> **Zaman atlama ne zaman durur?** Test sunucusu, `result()` gibi bir workflow sonucunu beklediğinizde zamanı otomatik atlar. Sorgu ve sinyal gönderirken atlamaz. Belirli bir ana gitmek istediğinizde `ortam.sleep(...)` kullanın.

## 26.5 Yeniden oynatma testleri

25\. bölümde, çalışan workflow'ların geçmişiyle çelişen bir kod değişikliğinin belirlenimsizlik hatasına yol açtığını gördük. O deneyde hatayı ancak yeni kod bir worker'da çalıştıktan, yani **üretimde** fark etmiştik. Bunu dağıtımdan önce yakalamanın yolu **yeniden oynatma testleridir** (replay tests): Eski kodla oluşmuş gerçek bir olay geçmişini, yeni kodla yeniden oynatıp çelişki olup olmadığına bakmak.

<<<kod: bolum26/test_tekrar_oynatma.py>>>

<<<cikti: bolum26/test_tekrar_oynatma.py>>>

- `v1_gecmisi_uret`, faturanın ilk sürümünü test sunucusunda çalıştırıyor ve `fetch_history()` ile olay geçmişini alıyor.
- **`Replayer`**, bir sunucuya bağlanmadan, yalnızca verilen geçmişi kullanarak workflow kodunu yeniden oynatır. Hiçbir activity çalışmaz, hiçbir şey dış dünyaya dokunmaz; kod, geçmişteki kararlarla karşılaştırılır.
- Yamalı sürüm (`FaturaAkisiV2`) eski geçmişle uyumlu çıktı. Yamasız sürüm ise `NondeterminismError` fırlattı: 25. bölümde üretimde yaşadığımız sorunu bu kez bir testte, dağıtımdan önce yakaladık.
- `to_json()` ve `WorkflowHistory.from_json(...)`, geçmişi JSON olarak saklayıp geri yüklemeyi sağlar.

Gerçek projelerde bu testi şöyle kurarsınız: Üretimde çalışan workflow'lardan bir örnek seçip geçmişlerini JSON dosyaları olarak test klasörüne kaydedersiniz. Geçmişleri komut satırından da indirebilirsiniz (`temporal workflow show --workflow-id <kimlik> --output json`). Her kod değişikliğinde testler bu geçmişleri yeni kodla yeniden oynatır. Bir geliştirici bir workflow'a yama yazmayı unutursa test kırmızıya döner ve değişiklik üretime ulaşmadan durdurulur. Bu tür bir otomatik kontrole **sürekli entegrasyon** (continuous integration, CI) denir; her kod değişikliğinde testlerin otomatik çalıştırılmasıdır.

## 26.6 Ne test edilmeli?

Temporal uygulamalarında şu katmanları öneririm:

| Katman | Araç | Neyi yakalar? |
|---|---|---|
| Activity birim testleri | `ActivityEnvironment` | Activity'nin mantığı, kalp atışları, deneme numarasına göre davranış, hata sınıflandırması |
| Workflow testleri | Test sunucusu + sahte activity'ler | İş akışının adımları, dallanmalar, hata yolları, telafiler, sinyal/sorgu/güncelleme işleyicileri |
| Zamana bağlı testler | `start_time_skipping()`, `ortam.sleep` | Zaman aşımları, hatırlatmalar, süre dolunca uygulanan varsayılanlar |
| Yeniden oynatma testleri | `Replayer` + kayıtlı geçmişler | Çalışan workflow'ları bozacak kod değişiklikleri |
| Uçtan uca testler | Gerçek geliştirme sunucusu, gerçek (ya da test ortamındaki) servisler | Bütün parçaların birlikte çalıştığı |

Dil modeli çağıran activity'ler için 20. bölümdeki ilke geçerli: Workflow testlerinde modeli sahte bir activity ile değiştirin ve önceden belirlenmiş cevaplar döndürün; modelin kalitesini ise ayrı bir değerlendirmeyle ölçün.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `async def` test hiç çalışmıyor ya da "coroutine was never awaited" uyarısı | pytest-asyncio kurulu değil ya da test işaretlenmemiş | `uv add --dev pytest-asyncio`; testi `@pytest.mark.asyncio` ile işaretleyin |
| `fixture 'ortam' not found` | Fikstür `conftest.py`'de değil ya da dosya başka klasörde | Fikstürü test dosyalarıyla aynı klasördeki `conftest.py`'ye koyun |
| `activity.info()` testte hata veriyor | Activity, Temporal bağlamı olmadan doğrudan çağrıldı | `ActivityEnvironment().run(activity, ...)` |
| Sahte activity çağrılmıyor, test takılıyor | Sahte activity farklı bir adla kaydedildi | `@activity.defn(name="gercek_ad")` |
| Zamanlayıcılı test gerçek zamanda bekliyor | `start_local()` kullanılıyor | Zamanlayıcılı testlerde `start_time_skipping()` |
| Belirlenimsizlik hatası üretimde fark edildi | Yeniden oynatma testi yok | Üretimden geçmiş örnekleri kaydedip `Replayer` ile her değişiklikte test edin |

## Özet

- Temporal testleri asenkron olduğu için pytest-asyncio gerekir. Ortak test sunucusunu `conftest.py`'deki bir fikstürle sağlayın.
- `ActivityEnvironment`, activity'leri sunucu olmadan, sahte bir Temporal bağlamında çalıştırır; `info`'yu ayarlayabilir, kalp atışlarını yakalayabilirsiniz.
- `WorkflowEnvironment.start_time_skipping()` zamanı atlayabilen hafif bir test sunucusu başlatır; `start_local()` gerçek geliştirme sunucusunu başlatır.
- Activity'ler adlarıyla çağrıldığı için, aynı adla kaydedilmiş sahte activity'ler workflow testlerinde gerçeklerinin yerini alır.
- Test sunucusu, beklenen tek şey bir zamanlayıcıysa zamanı otomatik atlar; `ortam.sleep(...)` saati elle ilerletir. Günler süren workflow'lar saniyeler içinde test edilir.
- `Replayer`, kayıtlı olay geçmişlerini yeni kodla yeniden oynatarak belirlenimsizlik hatalarını dağıtımdan önce yakalar. Üretimden alınmış geçmişlerle sürekli entegrasyonda çalıştırılmalıdır.

## Alıştırmalar

1. **Deneme süresi testi.** 24. bölümdeki `DenemeSuresi` workflow'unu, gün uzunluğu gerçek değerinde (`86400` saniye) çalıştıran bir test yazın. `hatirlatma_gonder` için gönderilen mesajları bir listeye kaydeden sahte bir activity kullanın; üç hatırlatmanın doğru sırayla gönderildiğini ve testin birkaç saniyede bittiğini doğrulayın.
2. **Saga testi.** 25. bölümdeki `SeyahatPlani` için, çağrıları kaydeden sahte activity'lerle iki test yazın: (a) araç istenmediğinde hiçbir telafi çalışmamalı, (b) araç kiralama başarısız olduğunda telafiler `otel_iptal`, `ucak_iptal` sırasıyla çalışmalı.
3. **Güncelleme doğrulayıcısı testi.** 24. bölümdeki `AlisverisSepeti` için, katalogda olmayan bir ürünün `WorkflowUpdateFailedError` ile reddedildiğini ve reddedilen güncellemenin sepetin toplamını değiştirmediğini doğrulayan bir test yazın.
4. **İptal testi.** 24. bölümdeki `Rezervasyon` workflow'unun, iptal edildiğinde `ayirmayi_birak` activity'sini çağırdığını ve `CANCELED` durumunda bittiğini test edin. Workflow 24 saat uyuduğu hâlde testin hızlı bittiğine dikkat edin.

Çözümler: `kod/cozumler/bolum26/test_cozumler.py`
