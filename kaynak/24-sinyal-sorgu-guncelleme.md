# Bölüm 24: Sinyaller, Sorgular, Güncellemeler ve Zamanlayıcılar

Şimdiye kadarki workflow'lar başlatıldıktan sonra dış dünyayla yalnızca activity'ler aracılığıyla konuştu; başlatıcı da yalnızca sonucu bekledi. Oysa gerçek iş süreçleri konuşmalarla doludur: Bir masraf talebi yöneticinin onayını bekler, bir müşteri sepetine ürün ekler, bir destek ekranı "bu talep şu an hangi aşamada?" diye sorar, bir abonelik üç gün sonra hatırlatma gönderir.

17\. bölümde LangGraph'ta bunun bir yolunu görmüştük: `interrupt` ile graf durur, dışarıdan `Command(resume=...)` ile sürdürülür. Temporal'da çalışan bir workflow ile konuşmanın üç yolu ve zamanı yönetmenin dayanıklı araçları vardır. Bu bölümde şunları öğreneceksiniz:

- **Dayanıklı zamanlayıcılar**: günler süren beklemeler
- **Sinyaller** (signals): workflow'a tek yönlü mesaj göndermek
- **Sorgular** (queries): workflow'un durumunu okumak
- **Güncellemeler** (updates): workflow'u değiştirip cevap almak
- Bir koşulu zaman sınırıyla beklemek: `workflow.wait_condition`
- Workflow'u iptal etmek ve temizlik yapmak

## 24.1 Dayanıklı zamanlayıcılar

Workflow kodunda `await asyncio.sleep(...)` yazdığınızda, Temporal bunu sıradan bir uyku olarak değil, sunucuda saklanan bir **zamanlayıcı** (timer) olarak uygular:

<<<kod: bolum24/zamanlayici.py>>>

<<<cikti: bolum24/zamanlayici.py>>>

Örnek hızlı bitsin diye bir "gün"ü bir saniye yaptık; gerçek uygulamada `timedelta(days=1)` yazardınız. Olay geçmişindeki altı zamanlayıcı olayı (üç `timer_started`, üç `timer_fired`) beklemelerin sunucuda kaydedildiğini gösteriyor.

Bunun anlamı şu: Workflow bir günlük bir uykudayken worker'ı kapatabilir, sunucuyu yeniden başlatabilir, yeni bir sürüm yükleyebilirsiniz. Zamanlayıcı sunucuda durur. Süre dolduğunda sunucu bir workflow görevi oluşturur, o an çalışan bir worker görevi alır, workflow'u yeniden oynatarak uykudan sonraki satıra kadar getirir ve devam eder. Uyuyan bir workflow hiçbir kaynak tüketmez: Ne bellekte tutulur ne de bir iş parçacığı onu bekler. Milyonlarca workflow aynı anda uyuyabilir.

> **Uyarı:** Workflow kodunda `time.sleep` asla kullanılmaz (22. bölümdeki kurallar); yalnızca `asyncio.sleep` (ya da eşdeğeri `workflow.sleep`) dayanıklı bir zamanlayıcıya dönüşür.

26\. bölümde, günler süren bu tür workflow'ları zamanı "ileri sararak" birkaç saniyede test etmeyi öğreneceğiz.

## 24.2 Sinyaller ve sorgular: Bir onay akışı

Bir çalışanın masraf talebini düşünelim: Talep oluşturulur, yönetici onaylar ya da reddeder; üç gün içinde kimse karar vermezse talep otomatik olarak reddedilir. Bu sırada çalışan, talebinin hangi aşamada olduğunu görmek ister.

<<<kod: bolum24/onay_akisi.py>>>

<<<cikti: bolum24/onay_akisi.py>>>

Workflow sınıfında üç yeni şey var:

**`@workflow.signal`** ile işaretlenen `karar_ver`, bir **sinyal işleyicisi**. Sinyal, workflow'a dışarıdan gönderilen **tek yönlü** bir mesajdır: Gönderen, mesajın workflow'a ulaştığından emin olur (sinyal olay geçmişine kaydedilir), ama bir cevap almaz. İşleyici burada yalnızca kararı bir özelliğe yazıyor. Workflow sınıflarının `__init__` metodunda hazırlanan özellikler (`self.karar`, `self.asama`), workflow'un durumunu tutmanın doğal yoludur; yeniden oynatma sırasında da aynı değerleri alırlar.

**`@workflow.query`** ile işaretlenen `durum`, bir **sorgu işleyicisi**. Sorgu, workflow'un durumunu **okumak** içindir: Workflow'u değiştirmez, olay geçmişine kaydedilmez. Bu yüzden sorgu işleyicileri `async` olmayan, sıradan metotlardır ve içlerinde activity çağrılamaz, beklenemez. Çıktıda görüldüğü gibi, tamamlanmış bir workflow da sorgulanabilir: Worker, workflow'u geçmişinden yeniden oynatarak son durumunu hesaplar.

**`workflow.wait_condition(koşul, timeout=...)`**, verilen fonksiyon `True` döndürene kadar workflow'u bekletir. Koşul, her sinyal ya da başka bir olaydan sonra yeniden değerlendirilir. `timeout` verilirse ve süre koşul sağlanmadan dolarsa `asyncio.TimeoutError` fırlatılır. Bu tek satır, "bir karar gelene kadar ya da üç gün dolana kadar bekle" kuralını tam olarak ifade ediyor; arkasında yine dayanıklı bir zamanlayıcı var.

Client tarafında, 22. bölümde tanıdığımız tutamaç kullanılıyor: `tutamac.signal(MasrafOnayi.karar_ver, Karar(...))` sinyal gönderir, `tutamac.query(MasrafOnayi.durum)` sorgular. Tutamaç elinizde değilse workflow kimliğiyle alırsınız: Örneğin bir web uygulamasında yöneticinin "Onayla" düğmesi, `client.get_workflow_handle("masraf-101").signal(...)` çağıran bir isteğe bağlanabilir.

Üç senaryo da beklendiği gibi bitti. Üçüncüsünde onay süresini üç saniyeye indirdik; kimse karar vermediği için `wait_condition` zaman aşımına uğradı ve talep otomatik reddedildi.

> **Neden `timedelta` değil de saniye?** Onay süresini `Masraf` dataclass'ına `onay_suresi_sn` adında bir sayı olarak koyduk. İlk denememde süreyi doğrudan bir `timedelta` nesnesi olarak göndermiştim ve başlatıcı `TypeError: Object of type timedelta is not JSON serializable` hatası verdi: Varsayılan veri dönüştürücü (22. bölüm) `timedelta`'yı tanımıyor. Süreleri saniye cinsinden bir sayı olarak taşımak en basit çözüm.

### LangGraph'taki `interrupt` ile karşılaştırma

Bu akış 17. bölümdeki insan onayına çok benziyor. Farklar öğretici:

- LangGraph'ta graf `interrupt` ile **durur** ve çalışması biter; birinin onu `Command(resume=...)` ile yeniden başlatması gerekir. Temporal'da workflow **beklemeye devam eder**; sinyal geldiğinde kendiliğinden ilerler.
- "Üç gün içinde karar gelmezse otomatik reddet" kuralı LangGraph'ta grafın dışında, ayrı bir zamanlayıcı sistemiyle yazılmalıdır. Temporal'da bu, `wait_condition`'ın `timeout` parametresidir.
- LangGraph'ta durumu okumak için checkpointer'dan `get_state` kullanılır; Temporal'da workflow'un kendisi bir sorgu işleyicisiyle cevap verir.

## 24.3 Güncellemeler: Değiştir ve cevap al

Sinyal tek yönlüdür; gönderen, mesajın işlenip işlenmediğini ya da ne sonuç doğurduğunu öğrenemez. Sorgu ise yalnızca okur. Bazen ikisinin birleşimine ihtiyaç vardır: Bir alışveriş sepetine ürün eklemek ve yeni toplamı hemen görmek; eklenemiyorsa nedenini öğrenmek. Bunun için **güncellemeler** (updates) kullanılır:

<<<kod: bolum24/sepet_guncelleme.py>>>

<<<cikti: bolum24/sepet_guncelleme.py>>>

- **`@workflow.update`** ile işaretlenen `urun_ekle`, workflow'un durumunu değiştirir **ve** bir değer döndürür. Client tarafında `execute_update`, güncelleme işlenene kadar bekler ve dönen değeri verir. Güncelleme işleyicileri `async` olabilir, yani içlerinde activity çağırabilir ve bekleyebilirler.
- **`@urun_ekle.validator`** ile işaretlenen doğrulayıcı, güncelleme **kabul edilmeden önce** çalışır. Bir istisna fırlatırsa güncelleme reddedilir ve **olay geçmişine hiç yazılmaz**; client `WorkflowUpdateFailedError` alır. Katalogda olmayan "çaydanlık" böyle reddedildi. Doğrulayıcılar durumu değiştirmemeli, yalnızca kontrol etmelidir.
- `run` metodu, ödeme sinyali gelene kadar bekliyor. Sonra **`workflow.all_handlers_finished`** koşulunu bekliyor: Workflow biterken hâlâ çalışan bir güncelleme ya da sinyal işleyicisi varsa, onların yarıda kesilmemesini sağlar. İşleyicileri `async` olan ve içinde activity çağıran workflow'larda bu satırı eklemeyi alışkanlık hâline getirin.

### Hangisi ne zaman?

| | Sinyal | Sorgu | Güncelleme |
|---|---|---|---|
| Workflow'u değiştirir mi? | Evet | Hayır | Evet |
| Gönderene cevap döner mi? | Hayır | Evet | Evet |
| Olay geçmişine yazılır mı? | Evet | Hayır | Evet (kabul edilirse) |
| Reddedilebilir mi? | Hayır | — | Evet, doğrulayıcı ile |
| İşleyici `async` olabilir mi? | Evet | Hayır | Evet |
| Örnek | "Onaylandı", "iptal et", yeni veri geldi | "Şu an hangi aşamada?" | "Ürünü ekle ve toplamı söyle" |

Kısa bir kural: Cevaba ihtiyacınız yoksa sinyal, yalnızca okuyorsanız sorgu, değiştirip sonucunu öğrenmeniz gerekiyorsa güncelleme.

> **Sinyalle başlatmak:** "Workflow çalışmıyorsa başlat, çalışıyorsa ona sinyal gönder" ihtiyacı çok yaygındır (örneğin bir kullanıcının ilk mesajı onun sohbet workflow'unu başlatır, sonrakiler sinyal olarak gider). Bunun için `start_workflow`'un `start_signal` ve `start_signal_args` parametreleri kullanılır; işlem tek adımda ve güvenle yapılır.

## 24.4 İptal ve sonlandırma

Bir workflow'u dışarıdan durdurmanın iki yolu vardır:

- **Sonlandırma** (`tutamac.terminate(...)`): Workflow'u anında, kodu hiç çalıştırmadan durdurur. 22. bölümde takılı kalan workflow'u böyle durdurmuştuk. Workflow'a temizlik yapma fırsatı vermez; acil durumlar içindir.
- **İptal** (`tutamac.cancel()`): Workflow'a bir iptal isteği gönderir. İstek, workflow'un o an beklediği yerde (bir zamanlayıcı, bir activity, bir koşul) `asyncio.CancelledError` olarak ortaya çıkar. Workflow bunu yakalayıp temizlik yapabilir:

<<<kod: bolum24/iptal.py>>>

<<<cikti: bolum24/iptal.py>>>

Workflow odayı ayırdı ve müşterinin ödemesini beklemek için 24 saatlik bir uykuya daldı. İptal isteği uykuyu `CancelledError` ile kesti; workflow `except` bloğunda ayırmayı bırakan bir activity çalıştırdı ve hatayı yeniden fırlattı. Böylece workflow `CANCELED` durumunda bitti; başlatıcı `WorkflowFailureError` aldı ve nedeni `CancelledError`'dı.

`CancelledError`'ı yakalayıp yeniden fırlatmak, 10. bölümde asyncio'da öğrendiğimiz kuralın aynısıdır: İptali yutmayın, yalnızca temizlik için yakalayın. Yeniden fırlatmazsanız workflow iptal edilmemiş gibi devam eder.

Bu desen, bir sonraki bölümde göreceğimiz **saga** deseninin küçük bir örneği: Yapılmış işleri, bir şeyler ters gittiğinde **telafi edici** işlerle geri almak.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `TypeError: Object of type timedelta is not JSON serializable` | Workflow'a ya da activity'ye `timedelta` gibi dönüştürücünün tanımadığı bir nesne verildi | Süreleri saniye olarak taşıyın; dataclass'lara temel tipler koyun |
| Sorgu işleyicisinde hata: activity çağrılamıyor ya da `await` kullanılamıyor | Sorgular salt okunur ve senkrondur | Durumu sinyal ya da güncellemeyle değiştirin; sorgu yalnızca okusun |
| Workflow sinyalle değişen bir değeri hiç görmüyor | Değer `run` içinde yerel değişkende tutuluyor | Durumu `self.xxx` özelliklerinde tutun; `__init__`'te hazırlayın |
| Güncelleme reddedildiğinde workflow'un durumu yarı değişmiş | Kontrol, güncelleme işleyicisinin içinde ve değişiklikten sonra yapılmış | Kontrolleri doğrulayıcıya (`@x.validator`) taşıyın |
| Workflow biterken bir işleyicinin activity'si yarıda kaldı | `run` metodu işleyicilerin bitmesini beklemeden döndü | `await workflow.wait_condition(workflow.all_handlers_finished)` |
| İptal edilen workflow çalışmaya devam ediyor | `CancelledError` yakalandı ama yeniden fırlatılmadı | Temizlikten sonra `raise` |
| Workflow'da `time.sleep` kullanıldı | Engelleyici uyku; dayanıklı değil, kum havuzu da izin vermez | `await asyncio.sleep(...)` |

## Özet

- Workflow içindeki `asyncio.sleep`, sunucuda saklanan **dayanıklı bir zamanlayıcıdır**: Günler sürebilir, worker'lar ve sunucu yeniden başlasa bile doğru zamanda biter; uyuyan workflow kaynak tüketmez.
- **Sinyal** workflow'a tek yönlü mesaj gönderir; **sorgu** durumunu değiştirmeden okur; **güncelleme** durumu değiştirip cevap döndürür ve bir **doğrulayıcı** ile reddedilebilir.
- `workflow.wait_condition(koşul, timeout=...)` bir koşulu zaman sınırıyla bekler; insan onayı gibi akışlar ve "süre dolarsa varsayılanı uygula" kuralları bununla tek satırda yazılır.
- Workflow'un durumu sınıf özelliklerinde tutulur; işleyiciler bu özellikleri değiştirir. `workflow.all_handlers_finished` işleyicilerin yarıda kalmamasını sağlar.
- `cancel` workflow'a temizlik fırsatı verir (`CancelledError` yakalanır, temizlik yapılır, yeniden fırlatılır); `terminate` anında durdurur.

## Alıştırmalar

1. **İki aşamalı onay.** Masraf onay akışını, 10.000 TL'nin üzerindeki talepler için hem yöneticinin hem de finans müdürünün onayını gerektirecek şekilde değiştirin. Her onaylayıcı aynı sinyali kendi adıyla göndersin; workflow iki farklı kişiden onay gelene kadar beklesin. Sorgu, hangi onayların geldiğini ve hangilerinin beklendiğini göstersin.
2. **Sepetten çıkarma.** Alışveriş sepetine bir `urun_cikar` güncellemesi ekleyin. Sepette olmayan bir ürünü çıkarmaya çalışmak doğrulayıcıda reddedilsin. Sepet 10 dakika boyunca hiç güncellenmezse (her güncellemede sıfırlanan bir süre), workflow sepeti "terk edildi" olarak bitirsin. (İpucu: `wait_condition`'ı bir döngü içinde, her seferinde son güncelleme zamanını kontrol ederek kullanabilirsiniz; örnekte süreyi birkaç saniyeye indirin.)
3. **İlerleme sorgusu.** 23. bölümdeki `belgeleri_isle` benzeri, birkaç activity'yi sırayla çalıştıran bir workflow yazın ve `ilerleme` adında, "3/10 belge işlendi" gibi bir metin döndüren bir sorgu ekleyin. Başlatıcı, workflow çalışırken her yarım saniyede bir sorgulayıp ilerlemeyi ekrana yazsın.
4. **Sinyalle başlatma.** Bir müşteri destek sohbeti için, her mesajı bir sinyal olarak alan ve mesajları bir listede biriktiren bir workflow yazın. Başlatıcı, aynı müşteri kimliğiyle `start_signal` kullanarak üç mesaj göndersin: İlk mesaj workflow'u başlatsın, sonrakiler çalışan workflow'a ulaşsın. Son durumda listede üç mesaj olduğunu sorguyla doğrulayın.

Çözümler: `kod/cozumler/bolum24.py`
