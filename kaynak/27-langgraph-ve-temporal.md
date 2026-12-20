# Bölüm 27: LangGraph ve Temporal Birlikte

Kitabın İkinci Kısmı'nda ajanların **ne düşüneceğini ve ne yapacağını** LangGraph ile tarif etmeyi öğrendik. Üçüncü Kısım'da Temporal ile bir işin, ne olursa olsun **sonuna kadar götürülmesini** sağladık. Bu bölümde ikisini birleştiriyoruz: LangGraph ile kurulmuş bir ajanın her adımını Temporal'ın dayanıklılığıyla çalıştıracağız.

Şunları öğreneceksiniz:

- Bir ajanı Temporal üzerinde çalıştırmanın üç yolu ve aralarındaki farklar
- Ajan döngüsünü doğrudan bir Temporal workflow'u olarak yazmak
- Resmî **`temporalio-langgraph`** eklentisiyle bir LangGraph grafını, düğümlerini activity olarak çalıştırarak Temporal'a taşımak
- Bir ajan çalışırken worker çöktüğünde neyin korunduğu, neyin yeniden yapıldığı
- LangGraph'ın `interrupt`'ını Temporal'ın sinyalleri ve zamanlayıcılarıyla birleştirmek

## 27.1 Neden birlikte?

16\. bölümde LangGraph'ın checkpointer'ı sayesinde bir grafın, hata verdikten sonra `invoke(None, yapilandirma)` ile kaldığı yerden sürdürülebildiğini görmüştük. Bu güçlü bir özellik, ama üç eksiği var:

1. **Birinin fark etmesi gerekir.** Süreç çöktüğünde grafı kim, ne zaman sürdürecek? Bunun için yine 21. bölümdeki "süpürge" programlarına ihtiyaç duyarsınız.
2. **Yarıda kalan adım kaybolur.** Checkpointer bir düğüm **bittikten sonra** kayıt alır. Bir dakikadır cevap üreten bir model çağrısının ortasında süreç çökerse o çağrı baştan yapılır; ama en azından bitmiş adımlar tekrarlanmaz. Yeniden deneme, zaman aşımı ve geri çekilme ayarları ise düğüm düzeyinde sınırlıdır.
3. **Uzun beklemeler ve zamanlar.** "Onay 24 saat içinde gelmezse reddet" gibi kuralları LangGraph'ın dışında kurmanız gerekir.

Temporal bu üç eksiği de kapatır. Buna karşılık Temporal, bir ajanın mantığını (durum, mesajlar, araçlar, koşullu kenarlar, alt graflar) tarif etmek için LangGraph kadar zengin bir dil sunmaz. İkisini birleştirmek, her birini en iyi olduğu işte kullanmak demektir.

## 27.2 Üç yol

Bir ajanı Temporal üzerinde çalıştırmanın üç yolu vardır:

1. **Bütün grafı tek bir activity'de çalıştırmak.** En basit yol: Bir activity `graf.ainvoke(...)` çağırır. Temporal yeniden denemeleri, zaman aşımlarını ve görünürlüğü sağlar. Ama çok kaba bir dayanıklılıktır: Ajanın onuncu adımında bir hata olursa activity yeniden denenir ve ajan **baştan** başlar; o ana kadarki bütün model çağrıları yeniden yapılır ve ödenir. Ajan içinde uzun beklemeler de yapılamaz, çünkü activity'ler kısa ömürlü olmalıdır. Kısa, birkaç saniyelik ajanlar için kabul edilebilir.
2. **Ajan döngüsünü elle bir workflow olarak yazmak.** Workflow döngüyü yönetir; her model çağrısı ve her araç çağrısı ayrı bir activity'dir. En ince dayanıklılık budur ve Temporal'ın bütün özellikleri doğrudan kullanılabilir. Ama LangGraph'ın graf yapısından vazgeçersiniz; ajanı Temporal'ın diliyle yeniden yazarsınız.
3. **Resmî eklentiyle LangGraph grafını Temporal'da çalıştırmak.** Grafınızı olduğu gibi kullanırsınız; eklenti her düğümü (sizin seçiminize göre) bir activity olarak ya da doğrudan workflow kodunda çalıştırır. LangGraph'ın ifade gücüyle Temporal'ın dayanıklılığını birleştirir. Bu bölümün ağırlık merkezi bu yol.

Önce ikinci yola kısaca bakalım; çünkü eklentinin perde arkasında yaptığı işi anlamanıza yardımcı olacak.

## 27.3 Elle yazılmış dayanıklı bir ajan

15\. bölümde bir ajan döngüsünü elle yazmıştık: Modeli çağır, araç istiyorsa araçları çalıştır, sonuçları modele geri ver, model son cevabı verene kadar tekrarla. Aynı döngüyü bir Temporal workflow'u olarak yazalım. Araçları, birazdan eklentiyle de kullanacağımız `ajan.py` dosyasından alıyoruz (dosyanın tamamını 27.4'te göreceğiz):

<<<kod: bolum27/elle_ajan.py>>>

<<<cikti: bolum27/elle_ajan.py>>>

- **Döngü workflow'da, işler activity'lerde.** `model_cagir` ve `arac_calistir` dış dünyayla konuşan, başarısız olabilen işlerdir; activity olmaları gerekir. Döngünün kendisi, yani "araç istedi mi, ne kadar tur döndük" kararları belirlenimcidir; workflow'da durur. Olay geçmişindeki activity listesi ajanın tam olarak ne yaptığını gösteriyor: model, iki araç (paralel), tekrar model.
- **Mesajlar sözlük olarak taşınıyor.** Temporal'ın varsayılan veri dönüştürücüsü (22. bölüm) LangChain mesajlarını JSON'a çevirebiliyor, ama bir uyarı basıyor ve öbür tarafta mesajın sınıfı kayboluyor: Parametrenin türü belirtilmemişse düz sözlükler, `list[BaseMessage]` diye belirtilmişse sınıfı ve araç çağrıları silinmiş `BaseMessage` nesneleri geliyor. Bunu denediğimde iki durumla da karşılaştım. `messages_to_dict` ve `messages_from_dict` fonksiyonları, mesajın türünü (`human`, `ai`, `tool`) de saklayarak mesajları JSON'a uygun sözlüklere ve geri çevirir. Workflow içinde `messages_from_dict` kullanmak sorun değil: Saf bir dönüşümdür, belirlenimcidir.
- **Her araç çağrısı ayrı bir activity.** Model aynı turda iki araç isterse ikisi paralel çalışır ve her birinin kendi yeniden deneme hakkı olur. Birazdan bu ayrıntının neden önemli olduğunu göreceğiz.
- **Bir adım sınırı.** 14. bölümdeki `recursion_limit`'in karşılığı: Model sonsuza kadar araç istemeye devam ederse döngü on turda durur.

Bu yaklaşım tamamen geçerlidir ve Temporal topluluğunda yaygın olarak kullanılır. Ama ajan büyüdükçe (birden fazla uzman, alt graflar, durum alanları, reducer'lar, `Send` ile paralellik) LangGraph'ın sunduğu yapıları Temporal'ın içinde yeniden icat etmeye başlarsınız. Eklenti tam bu noktada devreye girer.

## 27.4 Resmî eklenti: `temporalio-langgraph`

Temporal'ın LangGraph eklentisi ayrı bir paket olarak kurulur:

```
$ uv add temporalio-langgraph
```

Eklentiyle çalışan bir proje dört dosyadan oluşuyor. 22. bölümdeki düzene çok benzediğini göreceksiniz.

### Grafın tanımı

<<<kod: bolum27/ajan.py>>>

Bu dosya neredeyse tamamen sıradan bir LangGraph kodu: 15. bölümdeki araç kullanan ajanın aynısı. Temporal'a özgü tek şey, her düğümün `metadata` parametresi:

- **`"execute_in"`**: Düğümün nerede çalışacağı. `"activity"` derseniz düğüm bir Temporal activity'si olarak çalışır: yeniden denenir, zaman aşımına uğrayabilir, sonucu olay geçmişine kaydedilir. `"workflow"` derseniz düğüm doğrudan workflow kodunda çalışır; o zaman 22. bölümdeki belirlenimcilik kuralları geçerlidir. Model ve araç çağrıları her zaman activity olmalıdır. Bu etiket her düğüm için zorunludur; unutursanız eklenti oluşturulurken `ValueError: Node danisman.model is missing required 'execute_in' in metadata` gibi bir hata alırsınız.
- **Activity seçenekleri**: `start_to_close_timeout`, `retry_policy`, `heartbeat_timeout` gibi, 23. bölümde öğrendiğiniz her seçenek düğümün `metadata`'sına yazılabilir. Model düğümüne cömert bir süre ve geri çekilmeli yeniden deneme verdik; `ChatAnthropic`'in kendi yeniden denemesini de 23. bölümdeki nedenle kapattık (`max_retries=0`).

Dikkat edilecek birkaç nokta daha:

- **Koşullu kenarlar workflow'da çalışır.** `tools_condition` gibi yönlendirme fonksiyonları her zaman workflow kodunda çalışır; bu yüzden belirlenimci olmalıdırlar. Yalnızca durumu okuyan fonksiyonlar (14. bölümdeki gibi) bu koşulu zaten sağlar.
- **Araç düğümünü sarmak.** Hazır `ToolNode`'u, `async def` bir activity düğümünün içinden `ainvoke` ile çağırdık. Eklentinin belgeleri bunu önerir: `ToolNode` doğrudan activity düğümü yapılırsa asenkron araçları çalıştıramaz.
- **Mesaj kimlikleri.** Workflow'a giren ya da bir düğümden kimliksiz dönen mesajlar workflow içinde rastgele bir kimlik alır ve bu kimlik yeniden oynatmada değişir. `ToolNode`'un döndürdüğü araç mesajlarının kimliği yoktur; bu yüzden activity'nin içinde onlara kimlik verdik. Activity'nin sonucu olay geçmişine kaydedildiği için bu rastgele kimlikler yeniden oynatmada değişmez.
- **Derlemeyi workflow yapar.** Dosya grafı derlemeden, `StateGraph` kurucusu olarak dışarı veriyor. Düğüm fonksiyonları da bu modülde, yani içe aktarılabilir bir modülde tanımlı: Eklenti, doğrudan çalıştırılan dosyada (`__main__`) tanımlanmış düğüm fonksiyonlarını kabul etmez.

### Workflow

<<<kod: bolum27/ajan_is_akisi.py>>>

Workflow, kayıtlı grafı **adıyla** alıyor: `graph("danisman")`. Grafı derleyip `ainvoke` ile çalıştırıyor. Hepsi bu. Workflow dosyası `ajan.py`'yi hiç içe aktarmıyor; böylece `langchain_anthropic` gibi sağlayıcı paketleri kum havuzuna hiç girmiyor. Eklentinin belgeleri de bunu öneriyor: Modelleri, düğümleri ve grafı workflow'dan ayrı bir modülde tanımlayın; workflow modülü o modülü içe aktarmak zorundaysa içe aktarmayı `workflow.unsafe.imports_passed_through()` bloğuna alın. Aksi hâlde worker `Failed validating workflow` hatasıyla başlamaz.

Kullanıcının mesajına `workflow.uuid4()` ile belirlenimci bir kimlik verdiğimize dikkat edin; yukarıda anlattığımız mesaj kimliği kuralının workflow tarafı.

> **Checkpointer?** Bu workflow'da grafı checkpointer olmadan derledik. Dayanıklılığı artık Temporal'ın olay geçmişi sağlıyor; PostgreSQL ya da SQLite gibi kalıcı checkpointer'lara gerek yok. `interrupt` gibi checkpointer gerektiren özellikler için (27.6) yalnızca `InMemorySaver` kullanılır ve eklenti onun içeriğini yeniden oynatmada olay geçmişinden yeniden kurar.

### Worker ve başlatıcı

<<<kod: bolum27/calisan.py>>>

Worker'a, workflow'ların kullanacağı bütün grafları içeren **tek bir** `LangGraphPlugin` veriyoruz. Grafların adları (`"danisman"`) workflow'daki `graph(...)` çağrılarıyla eşleşir. `default_activity_options`, `metadata`'sında süre belirtilmemiş activity düğümleri için varsayılan seçeneklerdir. Eklenti, her activity düğümü için `<graf>.<düğüm>` adında (burada `danisman.model` ve `danisman.araclar`) bir activity kaydeder; bunları worker'ın `activities` listesine sizin eklemeniz gerekmez.

<<<kod: bolum27/baslat.py>>>

Worker'ı bir terminalde, başlatıcıyı diğerinde çalıştırdığınızda:

<<<cikti: bolum27/baslat.py>>>

Ajan iki aracı aynı turda istedi, araçlar çalıştı ve model son cevabı verdi. Günlükte görüldüğü gibi iki model çağrısı yapıldı. Web arayüzünde `danisman-1` workflow'unu açarsanız, her düğümün bir activity olarak (`danisman.model`, `danisman.araclar`, `danisman.model`) olay geçmişinde yer aldığını, girdilerini ve çıktılarını görebilirsiniz. Bir ajanın her adımının bu şekilde kalıcı ve incelenebilir olması, üretimde hata ayıklarken paha biçilmezdir.

## 27.5 Çökme deneyi: Ajan versiyonu

22\. bölümdeki deneyi şimdi ajanla tekrarlayalım. Ajan yavaş `pazar_raporu` aracını çalıştırırken worker'ı öldüreceğiz:

<<<kod: bolum27/cokme_deneyi.py>>>

<<<cikti: bolum27/cokme_deneyi.py>>>

Günlüğü dikkatle okuyalım:

- **İlk model çağrısı tekrarlanmadı.** worker-A'da yapılan model çağrısının sonucu (hangi araçların isteneceği) olay geçmişindeydi. worker-B workflow'u yeniden oynatırken bu sonucu geçmişten okudu. Gerçek bir uygulamada bu, belki on binlerce tokenlık bir isteğin **yeniden ödenmemesi** demektir. Uzun süren bir araştırma ajanında, onlarca model çağrısından sonra yaşanan bir çökmede tasarruf çok daha büyüktür.
- **Araç düğümü baştan çalıştı.** `araclar` düğümü tek bir activity'dir; içinde iki araç çalışıyordu. worker-A öldüğünde activity tamamlanmamıştı. `start_to_close_timeout` (10 saniye) dolunca Temporal activity'yi worker-B'de yeniden denedi ve iki araç **birlikte** yeniden çalıştı. `doviz_kuru` worker-A'da başarıyla bitmiş olmasına rağmen ikinci kez çağrıldı.

İkinci gözlem, eklentiyle çalışırken akılda tutulması gereken bir tasarım kuralını ortaya koyuyor: **Dayanıklılığın birimi düğümdür.** Bir düğümün içinde yapılan her şey, düğüm yarıda kalırsa yeniden yapılır. 22. bölümde activity'ler için söylediğimiz "en az bir kez" kuralı, burada her düğüm için geçerlidir. Bunun üç sonucu var:

1. **Araçlar eşgüdümlü olmalı.** Kur sorgulamak gibi yalnızca okuyan araçlarda tekrar zararsızdır. Para gönderen, e-posta atan ya da kayıt oluşturan araçlarda 22. bölümdeki eşgüdüm anahtarı tekniğini kullanın.
2. **Pahalı ya da yan etkili işleri ayrı düğümlere koyun.** Bir düğümde hem uzun bir model çağrısı hem de yan etkili bir işlem varsa, ikisini iki düğüme bölmek, birinin başarısızlığının diğerini tekrarlatmasını önler.
3. **Gerekirse aracı başına bir activity.** 27.3'teki elle yazılmış ajanda her araç ayrı bir activity'ydi; birinin yeniden denenmesi diğerini etkilemiyordu. Eklentiyle aynı inceliği, 19. bölümdeki `Send` ile her araç çağrısını ayrı bir düğüm çalıştırmasına göndererek elde edebilirsiniz.

## 27.6 İnsan onayı: `interrupt` ile sinyaller buluşuyor

17\. bölümde `interrupt` ile insan onayı bekleyen ajanlar kurduk; 24. bölümde Temporal'da sinyaller, sorgular ve zaman sınırlı beklemelerle bir onay akışı yazdık. Şimdi ikisini birleştiriyoruz: Ajanın içindeki onay adımı LangGraph'ın `interrupt`'ını kullanıyor; workflow ise bu kesintiyi bir sinyalle cevaplıyor ve 24 saatlik bir süre sınırı uyguluyor.

Önce graf: Serbest metin bir transfer talebinden alıcıyı ve tutarı çıkaran, onay isteyen ve onaya göre transferi yapan ya da reddeden bir akış:

<<<kod: bolum27/transfer_grafi.py>>>

`onay_iste` ve `reddet` düğümleri `execute_in: "workflow"` ile işaretlendi: Dış dünyaya dokunmuyorlar, yalnızca durumu okuyup yazıyorlar. Model çağrısı yapan `talebi_coz` ve bankaya istek gönderen `transfer_yap` ise activity.

Sonra workflow ve onu çalıştıran program:

<<<kod: bolum27/onayli_transfer.py>>>

<<<cikti: bolum27/onayli_transfer.py>>>

Workflow'un yaptığı iş 17. bölümdeki istemci kodunun dayanıklı hâli:

1. Grafı `InMemorySaver` ile derleyip çalıştırıyor. `thread_id` olarak workflow kimliğini kullanmak doğal bir seçim.
2. Sonuçta `__interrupt__` varsa, graf bir insan cevabı bekliyor demektir. Workflow kesintinin değerini (soruyu) bir özellikte saklıyor; dışarıdan `bekleyen_soru` sorgusuyla okunabiliyor. Bir web arayüzü bu sorguyla kullanıcıya onay ekranını gösterebilir.
3. `wait_condition` ile ya cevap sinyali gelene ya da süre dolana kadar bekliyor. Bu bekleme günler sürebilir; worker'lar yeniden başlasa bile workflow beklemeye devam eder (24. bölüm).
4. Cevabı `Command(resume=...)` ile grafa veriyor ve graf kaldığı yerden devam ediyor. Süre dolarsa "zaman aşımı" cevabı veriliyor ve `yonlendir` fonksiyonu bunu ret olarak yorumluyor: güvenli varsayılan.

İkinci talepte kimse cevap vermedi; üç saniyelik süre dolunca transfer yapılmadı. Gerçek uygulamada bu süre 24 saat olurdu ve 26. bölümde öğrendiğiniz zaman atlamalı testlerle saniyeler içinde test edilebilirdi.

Eklentinin belgelerinde `interrupt` için iki kural var: Bir activity düğümünde birden fazla `interrupt` çağrısı yapmayın (bir düğümde birden fazla soru sormanız gerekiyorsa o düğümü `execute_in: "workflow"` yapın ya da soruları ayrı düğümlere bölün) ve kesintileri teker teker, `Command(resume=deger)` biçiminde düz bir değerle sürdürün. Örneğimiz ikisine de uyuyor.

## 27.7 Diğer özellikler

Eklentinin, burada ayrıntılı göstermediğimiz ama bilmeniz gereken birkaç özelliği daha var:

- **Functional API.** 19. bölümdeki `@entrypoint` ve `@task` ile yazılmış iş akışları da desteklenir: `LangGraphPlugin(entrypoints={...}, tasks=[...], activity_options={...})`. Görevler modül düzeyinde tanımlanmalıdır.
- **Çalışma bağlamı.** 16. bölümdeki `Runtime[Baglam]` ile düğümlere verilen bağlam (kullanıcı kimliği gibi) activity düğümlerine de ulaşır. Bağlam sınıfı `context_schema` olarak bildirilmeli ve içe aktarılabilir bir modülde tanımlanmalıdır.
- **Continue-as-new.** Uzun ömürlü ajanlarda (25. bölüm) `temporalio.langgraph.cache()`, o ana kadar çalışmış activity düğümlerinin sonuçlarını verir; bunu `continue_as_new` ile yeni çalıştırmaya taşıyıp `graph(ad, cache=...)` ile verirseniz, aynı girdiyle tekrar çağrılan düğümler yeniden çalışmaz.
- **Hata işleyicileri.** `set_node_defaults(error_handler=...)` ile tanımlanan varsayılan hata işleyicisi, bir activity düğümü Temporal'ın bütün yeniden denemelerini tükettikten sonra çalışır.
- **Özetler.** Düğümlerin `metadata`'sına `summary` ya da `summary_fn` eklerseniz, web arayüzünde her adımın yanında okunabilir bir açıklama görünür.
- **Akış.** Düğümlerin `get_stream_writer()` ile yazdıkları bir workflow akışına yayımlanabilir; bu özellik şimdilik deneysel.

## 27.8 Hangi yol, ne zaman?

| | Tek activity'de graf | Elle workflow | Eklenti |
|---|---|---|---|
| Kurulum zahmeti | En az | Orta | Az |
| Çökmede kaybedilen iş | Bütün ajan çalıştırması | Yalnızca yarıda kalan çağrı | Yalnızca yarıda kalan düğüm |
| LangGraph özellikleri (durum, reducer, alt graf, `Send`, `interrupt`) | Var | Yok; yeniden yazılır | Var |
| Uzun beklemeler, sinyaller, zamanlayıcılar | Yok | Var | Var |
| Uygun olduğu durum | Kısa, ucuz, yan etkisiz ajanlar | Basit döngülü ajanlar; LangGraph kullanılmayan projeler | LangGraph ile yazılmış, uzun süren ya da kritik ajanlar |

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `ValueError: Node ... is missing required 'execute_in' in metadata` | Bir düğüme çalışma yeri etiketi verilmemiş | Her düğüme `metadata={"execute_in": "activity"}` ya da `"workflow"` |
| Worker başlamıyor: `Failed validating workflow`, altında `RestrictedWorkflowAccessError` | Workflow modülü sağlayıcı paketlerini (ör. `langchain_anthropic`) doğrudan içe aktarıyor | Grafı ayrı bir modülde tanımlayın; workflow'da `graph(ad)` kullanın ya da içe aktarmayı `imports_passed_through()` içine alın |
| Workflow takıldı: `Activity must have start_to_close_timeout or schedule_to_close_timeout` | Activity düğümü için süre yok | Düğümün `metadata`'sına ya da `default_activity_options`'a süre ekleyin |
| Araç düğümünde `NotImplementedError: StructuredTool does not support sync invocation` | `ToolNode` doğrudan activity düğümü yapılmış ve asenkron bir araç var | `ToolNode`'u `async def` bir düğümün içinde `ainvoke` ile çağırın |
| Yeniden oynatmadan sonra mesaj silme/değiştirme çalışmıyor | Mesajlar workflow içinde rastgele kimlik aldı | Mesajlara `workflow.uuid4()` ile (workflow'da) ya da activity içinde kimlik verin |
| Bir çökmeden sonra bir araç iki kez çalıştı | Dayanıklılığın birimi düğümdür; yarıda kalan düğüm baştan çalışır | Araçları eşgüdümlü yazın; yan etkili işleri ayrı düğümlere bölün |
| Eklenti, `__main__`'deki düğüm fonksiyonlarını reddediyor | Düğümler doğrudan çalıştırılan dosyada tanımlı | Grafı içe aktarılabilir bir modüle taşıyın |
| Elle yaklaşımda activity'ye verilen mesajlar öbür tarafta sözlük ya da sınıfsız `BaseMessage` olarak geliyor; "use pydantic_data_converter" uyarısı | Varsayılan dönüştürücü mesajın sınıfını saklamıyor | `messages_to_dict` / `messages_from_dict` |

## Özet

- LangGraph ajanın mantığını, Temporal o mantığın dayanıklı biçimde uygulanmasını sağlar. Birlikte kullanıldıklarında çöküşler fark edilir ve kendiliğinden toparlanır, bitmiş model çağrıları yeniden ödenmez, uzun beklemeler ve süre sınırları doğal biçimde yazılır.
- Üç yol vardır: bütün grafı tek bir activity'de çalıştırmak (kaba), ajan döngüsünü elle workflow olarak yazmak (ince ama LangGraph'sız) ve resmî eklentiyle grafın düğümlerini activity olarak çalıştırmak.
- Eklentide her düğüm `execute_in` ile etiketlenir; activity seçenekleri düğümün `metadata`'sına yazılır; yönlendirme fonksiyonları workflow'da çalışır ve belirlenimci olmalıdır. Graf ayrı bir modülde tanımlanır, workflow onu `graph(ad)` ile alır, worker tek bir `LangGraphPlugin` ile kurulur.
- Mesajlara belirlenimci kimlikler verin; `ToolNode`'u asenkron bir düğümün içinde çağırın; checkpointer olarak yalnızca `InMemorySaver` kullanın.
- Dayanıklılığın birimi düğümdür: Yarıda kalan düğüm baştan çalışır. Araçları eşgüdümlü yazın, yan etkili işleri ayrı düğümlere ayırın.
- `interrupt` ile durdurulan bir graf, workflow içinde bir sinyalle ve `wait_condition`'ın süre sınırıyla sürdürülebilir; bekleyen soru bir sorguyla dışarıya açılır.

## Alıştırmalar

1. **Araç başına bir düğüm.** `ajan.py`'deki grafı, model aynı turda birden fazla araç istediğinde her araç çağrısını `Send` ile ayrı bir `tek_arac` düğümüne gönderecek şekilde değiştirin (19. bölüm). Çökme deneyini yeniden çalıştırıp `doviz_kuru`'nun artık tekrar çalışmadığını gösterin. (İpucu: `tek_arac` düğümünün durumu, araç çağrısını içeren küçük bir sözlük olabilir; araç mesajları `add_messages` reducer'ıyla ana duruma eklenir.)
2. **Onay süresinin testi.** 26. bölümdeki zaman atlamalı test ortamını kullanarak `OnayliTransfer` workflow'unu 24 saatlik gerçek süresiyle test edin: (a) cevap gelmezse transferin yapılmadığını, (b) 23 saat sonra gelen "evet" cevabının kabul edildiğini doğrulayın. `talebi_coz` düğümü bir model çağırdığı için testte bir dil modeline ihtiyaç duyacaksınız; bunun yerine, aynı yapıda ama `talebi_coz`'un sabit bir sonuç döndürdüğü bir test grafı kurup eklentiye onu kaydedin.
3. **Bağlam.** `DanismanAkisi`'na müşteri adını taşıyan bir bağlam ekleyin (`@dataclass class Musteri: ad: str`, ayrı bir modülde). Model düğümü, sistem mesajına "Müşterinin adı: ..." satırını `runtime.context.ad` ile eklesin. Grafı `context_schema=Musteri` ile kurup workflow'da `ainvoke(..., context=Musteri("Deniz"))` ile çağırın ve modelin cevabında adın kullanıldığını gözlemleyin.
4. **Elle ajana sinyalle müdahale.** 27.3'teki `ElleAjan`'a bir `durdur` sinyali ekleyin: Sinyal geldiğinde ajan, o anki turu bitirdikten sonra yeni bir model çağrısı yapmadan "Kullanıcı tarafından durduruldu" diye bitsin. Ayrıca kaç tur döndüğünü gösteren bir `tur_sayisi` sorgusu ekleyin.

Çözümler: `kod/cozumler/bolum27/`
