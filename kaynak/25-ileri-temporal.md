# Bölüm 25: İleri Temporal

Temel yapı taşlarını öğrendiniz: workflow'lar, activity'ler, yeniden denemeler, mesajlar ve zamanlayıcılar. Bu bölüm, bu yapı taşlarıyla büyük ve uzun ömürlü sistemler kurarken karşılaşacağınız desenleri anlatıyor:

- **Alt workflow'lar** (child workflows): büyük işleri bağımsız parçalara bölmek
- **Saga deseni**: birden fazla adımdan oluşan bir işi, bir adım başarısız olduğunda tutarlı biçimde geri almak
- **Continue-as-new**: sonsuza kadar çalışan workflow'ların geçmişini sınırlı tutmak
- **Sürümleme** (versioning): çalışan workflow'lar varken kodu güvenle değiştirmek
- **Zamanlamalar** (schedules): workflow'ları düzenli aralıklarla çalıştırmak

## 25.1 Alt workflow'lar

Bir workflow, activity çalıştırdığı gibi başka bir workflow da başlatabilir. Başlatılan workflow'a **alt workflow** (child workflow), başlatana **ana workflow** (parent workflow) denir:

<<<kod: bolum25/alt_is_akislari.py>>>

<<<cikti: bolum25/alt_is_akislari.py>>>

`workflow.execute_child_workflow`, `execute_activity`'nin workflow karşılığıdır: Alt workflow'u başlatır ve sonucunu bekler. Üç bölge için üç alt workflow `asyncio.gather` ile paralel başladı; her biri de kendi mağazaları için paralel activity'ler çalıştırdı. Alt workflow'ların kimliklerini ana workflow'un kimliğinden türettik (`rapor-2026-12-akdeniz`); böylece web arayüzünde ve kodda kolayca bulunurlar.

Peki aynı işi doğrudan activity'lerle yapmak varken neden alt workflow? Bir alt workflow tam teşekküllü bir workflow'dur ve bu üç fayda sağlar:

- **Ayrı olay geçmişi.** Her workflow'un olay geçmişinin bir üst sınırı vardır (Temporal, geçmiş 51.200 olayı ya da 50 MB'ı aştığında workflow'u sonlandırır; 10.240 olaydan ya da 10 MB'tan itibaren uyarmaya başlar). On bin mağazalı bir raporu tek bir workflow'da yapmaya çalışmak bu sınıra dayanır. Alt workflow'lara bölündüğünde her biri kendi geçmişini taşır; ana workflow'un geçmişinde her alt workflow için yalnızca birkaç olay bulunur. Çıktıda ana workflow'un 23 olayı, Akdeniz alt workflow'unun 20 olayı olduğunu görüyorsunuz.
- **Bağımsız yaşam döngüsü ve yeniden kullanım.** `BolgeRaporu` tek başına da başlatılabilir, sorgulanabilir, iptal edilebilir. Başka ana workflow'lar da onu kullanabilir.
- **Farklı worker'lar.** `execute_child_workflow`'a `task_queue` verirseniz, alt workflow başka bir görev kuyruğunu dinleyen, başka bir ekibin işlettiği worker'larda çalışabilir.

Ana workflow kapanırsa alt workflow'lara ne olacağını `parent_close_policy` parametresi belirler: varsayılan `TERMINATE` (sonlandır), `REQUEST_CANCEL` (iptal isteği gönder) ya da `ABANDON` (kendi hâline bırak, çalışmaya devam etsin).

> **Ne zaman alt workflow, ne zaman activity?** Varsayılan olarak activity kullanın; alt workflow ek bir yük getirir. Bir parça kendi başına uzun süren, kendi zamanlayıcıları ya da mesajları olan, çok sayıda adım içeren ya da başka yerlerde de kullanılacak bir süreçse alt workflow'a dönüştürün.

## 25.2 Saga: Tutarlı biçimde geri almak

Bir seyahat planı düşünün: uçak bileti, otel ve araç kiralama, üç ayrı şirketin üç ayrı sistemi. Uçak ve otel ayrıldıktan sonra araç kiralama başarısız olursa ne yapmalı? Müşteri arabasız bir seyahat istemiyor; uçak ve otel rezervasyonları iptal edilmeli. Ama bu üç sistem tek bir veritabanı işlemiyle (transaction) geri alınamaz; her birinin kendi "iptal et" işlemi vardır.

**Saga** deseni bunun çözümüdür: Her adım için bir **telafi edici** (compensating) adım tanımlarsınız. Bir adım başarısız olduğunda, o ana kadar başarıyla yapılmış adımların telafileri **ters sırayla** çalıştırılır:

<<<kod: bolum25/saga.py>>>

<<<cikti: bolum25/saga.py>>>

Kod son derece okunaklı: Her başarılı adımdan sonra onun telafisi bir listeye ekleniyor; bir `ActivityError` yakalanırsa liste ters çevrilip telafiler sırayla çalıştırılıyor. Kerem'in seyahatinde araç kiralama başarısız olunca önce otel, sonra uçak iptal edildi.

Bu desenin Temporal'da bu kadar sade olmasının sebebi dayanıklı yürütme. Sıradan bir programda telafilerin ortasında süreç çökerse otel iptal edilmiş ama uçak iptal edilmemiş kalabilirdi; bunu önlemek için telafilerin durumu da ayrıca kaydedilmeliydi. Temporal'da `telafiler` listesi workflow'un durumunun bir parçasıdır: Çöküşten sonra workflow yeniden oynatıldığında liste aynı biçimde yeniden oluşur ve telafiler kaldığı yerden devam eder. Telafi activity'leri de yeniden denenir; bu yüzden onlar da eşgüdümlü olmalıdır (zaten iptal edilmiş bir rezervasyonu iptal etmek hata vermemeli).

24\. bölümdeki iptal örneği de aslında küçük bir sagaydı: İptal isteği gelince ayrılan oda serbest bırakılıyordu. Gerçek sistemlerde ikisini birleştirirsiniz: `except` bloğu hem `ActivityError`'ı hem `asyncio.CancelledError`'ı yakalar ve aynı telafileri çalıştırır.

## 25.3 Continue-as-new: Sonsuz workflow'lar

Bazı workflow'lar hiç bitmez: Bir kullanıcının sohbet oturumu, bir cihazın durumunu izleyen bir süreç, her gün bir şey yapan bir abonelik. Ama her workflow'un olay geçmişi bir üst sınıra sahiptir ve yeniden oynatma süresi geçmiş uzadıkça artar. Çözüm, workflow'un belirli aralıklarla kendini **yeni bir çalıştırma olarak yeniden başlatmasıdır**. Buna **continue-as-new** ("yeni olarak devam et") denir:

<<<kod: bolum25/yeniden_baslat.py>>>

<<<cikti: bolum25/yeniden_baslat.py>>>

`workflow.continue_as_new(durum)` çağrıldığında mevcut çalıştırma `CONTINUED_AS_NEW` durumuyla kapanır ve **aynı workflow kimliğiyle**, verilen argümanla yeni bir çalıştırma başlar. Yeni çalıştırmanın geçmişi boştur. Dışarıdan bakan biri için hiçbir şey değişmemiştir: Sinyaller aynı kimliğe gönderilmeye devam eder ve zincirdeki o anki çalıştırmaya ulaşır; tutamacın `result()` metodu zincirin sonundaki çalıştırmanın sonucunu bekler. Örnekte yedi mesaj, her biri en fazla üç mesaj işleyen üç çalıştırmaya yayıldı.

Dikkat edilmesi gereken üç nokta:

- **Durumu taşımak.** Yeni çalıştırma eskisinin değişkenlerini görmez; devam etmesi için gereken her şey argüman olarak verilmelidir. Bu yüzden durumu tek bir dataclass'ta (`OturumDurumu`) topladık. Toplam mesaj sayısı, özet ve tur numarası her turda taşındı. Bir sohbet ajanında bu, 16. bölümde gördüğümüz **özetleme** tekniğinin ta kendisidir: Uzun mesaj geçmişinin yerine bir özet taşınır.
- **Yarım kalan mesajlar.** Continue-as-new anında henüz işlenmemiş sinyaller kaybolmamalı. Önce `workflow.all_handlers_finished`'i bekledik, sonra işlenmemiş mesajları (`self.gelen`) da yeni çalıştırmaya taşıdık.
- **Ne zaman?** Örnekte sabit bir sayı kullandık. Gerçek uygulamalarda Temporal'ın kendi önerisine bakabilirsiniz: Geçmiş büyüdüğünde `workflow.info().is_continue_as_new_suggested()` `True` döner.

## 25.4 Sürümleme: Çalışan workflow'lar varken kodu değiştirmek

Temporal'ın gücü workflow'ların günlerce, aylarca yaşayabilmesidir. Bunun bir sonucu var: Kodunuzu değiştirip worker'ı yeniden başlattığınızda, eski kodla başlamış ve hâlâ çalışan workflow'lar **yeni kodla yeniden oynatılır**. Değişiklik eski geçmişle çelişiyorsa sorun çıkar. Bunu bir deneyle görelim. Bir fatura workflow'unun ilk sürümü tutarı hesaplayıp muhasebe onayını bekliyor. İkinci sürümde, tutar hesaplanmadan önce müşterinin vergi numarasının doğrulanması isteniyor:

<<<kod: bolum25/surumleme.py>>>

<<<cikti: bolum25/surumleme.py>>>

Üç aşamada neler olduğuna bakalım:

**1. Sürüm 1.** İki fatura başladı, tutarlar hesaplandı ve ikisi de onay beklemeye başladı. Geçmişlerinde "`tutar_hesapla` planlandı ve tamamlandı" yazıyor.

**2. Yanlış güncelleme.** Worker, vergi doğrulamasını doğrudan ekleyen kodla yeniden başladı. `fatura-eski-1`'e onay geldiğinde worker onu yeni kodla yeniden oynattı. Yeni kod ilk olarak `vergi_no_dogrula`'yı istedi; oysa geçmişteki ilk activity `tutar_hesapla`'ydı. Temporal bu çelişkiyi yakaladı: **belirlenimsizlik hatası** (nondeterminism error). Workflow başarısız olmadı, ama takıldı (22. bölümde gördüğümüz davranış). Hata mesajı ne olduğunu açıkça söylüyor: "Planlanmış olayın activity türü ... uyuşmuyor."

**3. Doğru güncelleme.** Worker bu kez değişikliği **`workflow.patched("vergi-dogrulama")`** ile işaretleyen kodla başladı. `patched`, şöyle çalışır:

- Workflow **ilk kez** bu satıra geldiğinde (yani yeni bir çalıştırmada) `True` döndürür ve geçmişe "bu çalıştırma `vergi-dogrulama` yamasıyla çalıştı" diye bir işaret (marker) yazar.
- Yeniden oynatma sırasında geçmişte bu işaret **varsa** `True`, **yoksa** `False` döndürür.

Böylece yamadan önce başlamış `fatura-eski-1` ve `fatura-eski-2` için `False` döndü ve vergi doğrulaması atlandı: Geçmişleriyle uyumlu kaldılar. Yamadan sonra başlayan `fatura-yeni` ise yeni adımı çalıştırdı. En güzeli, ikinci aşamada takılan `fatura-eski-1` de birkaç saniye içinde kendiliğinden toparlandı: Temporal takılan workflow görevini geri çekilmeli olarak yeniden deniyordu ve sıradaki deneme yamalı worker'a düştü.

Bu deneyi hazırlarken öğrendiğim ince bir ayrıntıyı da paylaşayım. İlk denememde yeni adımı onay **beklendikten sonra**, yani geçmişin henüz kaydetmediği bir noktaya eklemiştim; o durumda yamasız kod da hata vermeden çalıştı. Temporal yalnızca yeni kodun **geçmişte kayıtlı olanla çeliştiği** yerde hata verir. Ama buna güvenmeyin: Hangi workflow'un geçmişinin nereye kadar ilerlediğini bilemezsiniz. Çalışan workflow'ları etkileyebilecek her değişikliği bir yamayla işaretleyin.

### Bir yamanın yaşam döngüsü

Yamalar zamanla birikir. Eski workflow'ların hepsi bittiğinde yamayı temizleyebilirsiniz:

1. `if workflow.patched("x"): yeni_kod else: eski_kod` — eski ve yeni çalıştırmalar birlikte varken.
2. Yamadan önce başlamış bütün çalıştırmalar bitince: `workflow.deprecate_patch("x")` çağırıp yalnızca yeni kodu bırakın. Bu çağrı, yeni çalıştırmaların geçmişine işaret yazmaya devam eder, ama artık iki dal yoktur.
3. `deprecate_patch` ile başlamış çalıştırmalar da bitince o satırı tamamen silin.

> **Worker sürümleme.** Yamalara alternatif olarak Temporal, worker'ları sürümlerle (deployment version) etiketleyip her workflow'un başladığı sürümün worker'larında bitmesini sağlayan bir **worker sürümleme** (worker versioning) özelliği de sunar (`temporalio.worker.WorkerDeploymentConfig`). Bu yaklaşımda eski ve yeni kod ayrı worker'larda yan yana çalışır, yama yazmanız gerekmez. Büyük ekipler ve sık dağıtım yapan sistemler için değerlendirmeye değer; ayrıntılar için Temporal belgelerine bakın. 26. bölümde ise değişikliklerinizin eski geçmişlerle uyumlu olup olmadığını dağıtımdan **önce** test etmeyi öğreneceğiz.

## 25.5 Zamanlamalar

"Her sabah 07:00'de günün haberlerini özetleyip e-postayla gönder", "her pazartesi haftalık raporu hazırla", "her saat başı stokları kontrol et". Bunlar için workflow'larınızı dışarıdan bir cron aracıyla başlatmak zorunda değilsiniz; Temporal'ın kendi **zamanlamaları** (schedules) vardır:

<<<kod: bolum25/zamanlama.py>>>

<<<cikti: bolum25/zamanlama.py>>>

`create_schedule`, bir kimlik ve bir `Schedule` nesnesi alır: **eylem** (`ScheduleActionStartWorkflow`: hangi workflow, hangi argümanla, hangi kuyrukta) ve **takvim** (`ScheduleSpec`). Örnekte her iki saniyede bir çalışan bir aralık kullandık; gerçek bir uygulamada `cron_expressions=["0 7 * * 1-5"]` ("hafta içi her gün saat 07:00") gibi bir cron ifadesi yazarsınız. Beş saniyelik beklemede iki ya da üç çalıştırma görmeniz, zamanlamanın oluşturulduğu ana göre değişir.

Zamanlamanın başlattığı her workflow, verdiğiniz kimliğe bir zaman damgası eklenerek adlandırılır. Zamanlamalar sunucuda yaşar: Hiçbir worker çalışmasa bile zamanı gelen workflow'lar başlatılır ve worker'lar geri geldiğinde işlenir. Zamanlamayı duraklatabilir (`pause`), elle tetikleyebilir (`trigger`), geçmişe dönük çalıştırabilir (`backfill`) ve aynı anda birden fazla çalıştırma olmasın diye örtüşme politikası (`overlap`) belirleyebilirsiniz. Web arayüzünde de "Schedules" sekmesinden yönetilirler.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Workflow, geçmiş boyutu uyarılarından sonra sonlandırıldı | Tek bir workflow'da çok fazla olay birikti | İşi alt workflow'lara bölün ya da continue-as-new kullanın |
| Telafiler sırasında süreç çöktü, bazı rezervasyonlar açık kaldı (Temporal olmadan) | Telafilerin durumu kaydedilmiyor | Sagayı bir Temporal workflow'u olarak yazın; telafi activity'lerini eşgüdümlü yapın |
| Continue-as-new sonrası sayaçlar sıfırlandı | Durum yeni çalıştırmaya argüman olarak verilmedi | Gerekli her şeyi tek bir dataclass'ta toplayıp `continue_as_new(durum)` ile taşıyın |
| Continue-as-new anında gelen sinyaller kayboldu | İşlenmemiş mesajlar taşınmadı, işleyiciler beklenmedi | `all_handlers_finished`'i bekleyin, bekleyen mesajları argümanla taşıyın |
| `[TMPRL1100] Nondeterminism error: ...` | Çalışan workflow'ların geçmişiyle çelişen bir kod değişikliği | Değişikliği `workflow.patched(...)` ile işaretleyin ya da worker sürümleme kullanın; düzeltilmiş kodu dağıtınca takılan workflow'lar toparlanır |
| Alt workflow'lar ana workflow bitince beklenmedik biçimde sonlandı | Varsayılan `parent_close_policy` `TERMINATE` | Gerekirse `ABANDON` ya da `REQUEST_CANCEL` |

## Özet

- **Alt workflow'lar** büyük işleri kendi geçmişi, yaşam döngüsü ve isteğe bağlı olarak kendi worker'ları olan parçalara böler. Varsayılan olarak activity kullanın; uzun, karmaşık ya da yeniden kullanılacak parçalar için alt workflow'a geçin.
- **Saga** deseninde her adımın bir telafisi vardır; bir adım başarısız olursa yapılmış adımlar ters sırayla telafi edilir. Temporal'ın dayanıklı yürütmesi sayesinde telafiler de yarıda kalmaz.
- **Continue-as-new**, workflow'u aynı kimlikle, boş bir geçmişle yeniden başlatır. Uzun ömürlü workflow'ların geçmişini sınırlı tutar; gerekli durum argüman olarak taşınır.
- Çalışan workflow'lar yeni kodla yeniden oynatılır; geçmişle çelişen değişiklikler belirlenimsizlik hatasına yol açar. Değişiklikleri **`workflow.patched`** ile işaretleyin, eski çalıştırmalar bitince `deprecate_patch` ile temizleyin. Worker sürümleme bir alternatiftir.
- **Zamanlamalar**, workflow'ları cron ifadeleri ya da aralıklarla, sunucu tarafında başlatır.

## Alıştırmalar

1. **Alt workflow ile hata yalıtımı.** `GenelRapor`'daki bölgelerden birinin mağazalarından biri için `satis_getir` kalıcı bir hata fırlatsın (`non_retryable=True`). Ana workflow, başarısız olan alt workflow'u `ChildWorkflowError` olarak yakalasın ve raporu diğer bölgelerle, başarısız bölgeyi "veri alınamadı" diye işaretleyerek tamamlasın. (İpucu: `asyncio.gather(..., return_exceptions=True)`.)
2. **İptale dayanıklı saga.** `SeyahatPlani`'nı, workflow dışarıdan iptal edildiğinde de telafileri çalıştıracak şekilde değiştirin. Araç kiralama activity'sini 5 saniye uyuyacak şekilde yavaşlatın, workflow'u başlatıp 1 saniye sonra iptal edin ve uçak ile otelin iptal edildiğini gösterin. (İpucu: `except (ActivityError, asyncio.CancelledError)`; iptalden sonra telafi activity'lerini çalıştırabilmek için 24. bölümdeki gibi `raise` ile bitirin.)
3. **Özetle taşınan sohbet.** `SohbetOturumu`'ndaki `ozet` alanını, her turun sonunda bir activity ile güncelleyin: Activity, önceki özeti ve bu turun mesajlarını alıp yeni bir özet döndürsün (bir dil modeli kullanabilir ya da basitçe mesajları birleştirip kısaltabilirsiniz). Üç tur sonra özetin bütün turlardan bilgi içerdiğini gösterin.
4. **Yamayı emekliye ayırmak.** `surumleme.py`'ye dördüncü bir aşama ekleyin: Eski faturaların hepsi bittikten sonra worker'ı `workflow.deprecate_patch("vergi-dogrulama")` kullanan ve yalnızca yeni kodu içeren bir sürümle başlatın. Yeni bir fatura başlatıp vergi doğrulamasının çalıştığını gösterin. Ardından worker'ı aynı kodla yeniden başlatın (böylece bellekteki workflow önbelleği boşalır) ve faturayı ancak o zaman onaylayın: Yeniden oynatmanın `deprecate_patch` ile yazılmış işaretle sorunsuz geçtiğini doğrulayın.

Çözümler: `kod/cozumler/bolum25.py`
