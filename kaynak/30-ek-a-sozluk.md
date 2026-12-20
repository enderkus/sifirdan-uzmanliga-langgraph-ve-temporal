# Ek A: Terimler Sözlüğü

Kitapta geçen başlıca terimler, İngilizce karşılıkları ve ilk anlatıldıkları bölümle birlikte. Kütüphanelerin kendi adlarıyla kullandığımız kavramlar (Activity, Worker gibi) kitapta kullandığımız biçimiyle sıralandı. Sıralamada Türk alfabesi esas alındı.

| Terim | İngilizcesi | Açıklama | Bölüm |
|---|---|---|---|
| Activity | activity | Temporal'da dış dünyayla konuşan, başarısız olabilen ve yeniden denenebilen iş birimi | 21 |
| Ad alanı | namespace | Temporal'da birbirinden yalıtılmış bölüm; LangGraph Store'da verileri gruplayan anahtar dizisi | 16, 29 |
| Ajan | agent | Bir dil modelinin, araçlar kullanarak ve sonuçlara göre bir sonraki adıma kendisi karar vererek bir görevi yürüttüğü sistem | 11 |
| Akış | streaming | Bir sonucun tamamı hazır olmadan parça parça iletilmesi | 9, 18 |
| Alt graf | subgraph | Başka bir grafın içinde düğüm olarak kullanılan graf | 19 |
| Alt sınıf | subclass | Başka bir sınıftan türeyen sınıf | 7 |
| Alt workflow | child workflow | Bir workflow'un başlattığı ve kendi olay geçmişi olan başka bir workflow | 25 |
| Ara katman | middleware | `create_agent` ile kurulan ajanların davranışına araya girerek ekleme yapan bileşen | 15, 17 |
| Araç | tool | Dil modelinin çağırabildiği, açıklaması ve parametreleri tanımlanmış fonksiyon | 11, 15 |
| Argüman | argument | Fonksiyon çağrılırken parametreye verilen değer | 5 |
| Atama | assignment | Bir değeri bir değişkene bağlamak (`x = 5`) | 2 |
| Bağımlılık | dependency | Bir projenin çalışmak için ihtiyaç duyduğu paket | 1 |
| Bağımlılık enjeksiyonu | dependency injection | Bir bileşenin ihtiyaç duyduğu şeyleri kendisinin oluşturması yerine dışarıdan alması; test edilebilirliğin temel tekniği | 20 |
| Bağlam penceresi | context window | Bir dil modelinin tek seferde görebildiği en fazla metin miktarı | 11 |
| Bağlam yöneticisi | context manager | `with` bloğuyla kullanılan, girişte hazırlık, çıkışta temizlik yapan nesne | 9 |
| Belgeleme dizesi | docstring | Fonksiyonun ya da sınıfın ne yaptığını anlatan, tanımın ilk satırındaki metin | 5 |
| Belirlenimci | deterministic | Aynı girdiyle her seferinde aynı sonucu üreten | 10, 22 |
| Belirlenimsizlik hatası | nondeterminism error | Yeniden oynatılan workflow kodunun, kayıtlı olay geçmişiyle çeliştiğinde alınan hata | 25 |
| Betik | script | Bir dosyaya yazılmış ve baştan sona çalıştırılan program | 1 |
| Birim | volume | Docker'da kapsayıcı silinse de kalan verilerin saklandığı alan | 20 |
| Checkpointer | checkpointer | LangGraph'ta grafın durumunu her adımdan sonra kaydeden bileşen | 16 |
| Continue-as-new | continue-as-new | Bir workflow'un olay geçmişini sıfırlamak için kendini yeni bir çalıştırma olarak yeniden başlatması | 25 |
| Çalışma bağlamı | runtime context | LangGraph'ta bir çalıştırma boyunca düğümlere verilen, durumun parçası olmayan bilgiler | 16 |
| Dağılma / birleşme | fan-out / fan-in | Bir düğümden birden fazla düğüme paralel geçiş ve paralel kolların tek düğümde buluşması | 14 |
| Dağıtık izleme | distributed tracing | Bir isteğin bütün bileşenlerden geçen yolculuğunu tek zaman çizelgesinde gösterme | 29 |
| Dayanıklı yürütme | durable execution | Bir işin, çökmelere ve yeniden başlatmalara rağmen kaldığı yerden sonuna kadar sürdürülmesi | 21 |
| Dekoratör | decorator | Bir fonksiyonu sarıp davranışını değiştiren, `@ad` ile uygulanan fonksiyon | 7, 9 |
| Değer | value | Programın işlediği veri parçası (sayı, metin, liste) | 2 |
| Değerlendirme | evaluation | Bir modelin ya da istemin kalitesini etiketli örneklerle ölçmek | 20 |
| Değişken | variable | Bir değere verilen ad | 2 |
| Değiştirilemez | immutable | Oluşturulduktan sonra içeriği değiştirilemeyen (metin, demet) | 2, 4 |
| Demet | tuple | Değiştirilemez, sıralı eleman topluluğu | 4 |
| Devretme | handoff | Çoklu ajan sistemlerinde kontrolün bir ajandan diğerine geçmesi | 19 |
| Dil modeli (büyük) | large language model, LLM | Metnin devamını token token üreten büyük sinir ağı | 11 |
| Docker | Docker | Programları imajlar hâlinde paketleyip kapsayıcılarda çalıştıran araç | 20 |
| Docker Compose | Docker Compose | Birden fazla kapsayıcıyı bir YAML dosyasında tanımlayıp birlikte çalıştıran araç | 20 |
| Durum | state | LangGraph'ta düğümler arasında taşınan ve güncellenen ortak veri | 12 |
| Düğüm | node | LangGraph'ta durumu alıp güncelleme döndüren adım (fonksiyon) | 12 |
| Eşgüdümlü | idempotent | Birden fazla kez çalıştırıldığında bir kez çalıştırılmış gibi sonuç veren | 22 |
| Eşgüdüm anahtarı | idempotency key | Aynı işlemin tekrarlarını tanımaya yarayan benzersiz anahtar | 22 |
| Eşyordam | coroutine | `async def` ile tanımlanan, bekleyebilen fonksiyonun çağrılmasıyla oluşan nesne | 10 |
| Eşzamanlılık | concurrency | Birden fazla işin, bekleme sürelerini değerlendirerek iç içe ilerlemesi | 10 |
| Fikstür | fixture | pytest'in bir teste otomatik olarak sağladığı hazır kaynak | 26 |
| f-string | f-string | İçine `{ifade}` ile değer yerleştirilebilen metin (`f"..."`) | 2 |
| Geçici hata | transient error | Kısa süre sonra kendiliğinden düzelebilecek hata (ağ kopması, aşırı yük) | 23 |
| Geri çağırma | callback | Belirli olaylarda (ör. model çağrısı başladı) çağrılan fonksiyon | 20 |
| Geri çekilme (üstel) | exponential backoff | Yeniden denemeler arasındaki beklemenin her seferinde katlanarak artması | 6, 23 |
| Geri izleme | traceback | Bir hata oluştuğunda Python'un gösterdiği çağrı zinciri | 1 |
| Girinti | indentation | Python'da kod bloklarını belirleyen satır başı boşlukları | 3 |
| Görev kuyruğu | task queue | Temporal'da işlerin worker'lara dağıtıldığı adlandırılmış kuyruk | 21 |
| Görünürlük | visibility | Temporal'da workflow'ları sorgularla listeleme ve arama özelliği | 28 |
| Gözlem | observation | Bir izin içindeki tek bir adımın (düğüm, model çağrısı) kaydı | 20 |
| Gözlemlenebilirlik | observability | Çalışan bir sistemin içinde ne olduğunu günlükler, metrikler ve izlerle görebilme | 20 |
| Graf | graph | LangGraph'ta düğümler ve kenarlardan oluşan iş akışı tarifi | 12 |
| Güncelleme | update | Temporal'da çalışan workflow'a gönderilen, doğrulanabilen ve sonuç döndüren mesaj | 24 |
| Günlük | log | Bir programın çalışırken yazdığı kayıtlar | 20 |
| Hakem model | LLM-as-a-judge | Başka bir modelin çıktısını puanlamak için kullanılan model | 20 |
| Halüsinasyon | hallucination | Dil modelinin gerçek olmayan bilgiyi kendinden emin biçimde üretmesi | 11 |
| İmaj | image | Bir programın çalışması için gereken her şeyin Docker için paketlenmiş hâli | 20 |
| İnsan döngüde | human-in-the-loop | Bir sürecin belirli adımlarında insan onayı ya da girdisi beklenmesi | 17 |
| İptal | cancellation | Çalışan bir işin durmasının istenmesi; işe temizlik yapma fırsatı verir | 10, 24 |
| İstem | prompt | Dil modeline verilen metin; terminalde komut beklendiğini gösteren işaret | 1, 11 |
| İstem enjeksiyonu | prompt injection | Modele giden metnin içine yerleştirilmiş talimatlarla modelin davranışını değiştirme girişimi | 15 |
| İstem önbelleği | prompt caching | Tekrarlanan istem kısımlarının daha ucuza okunmasını sağlayan özellik | 29 |
| İstisna | exception | Programın normal akışını kesen hata nesnesi | 6 |
| İş akışı | workflow | Adımları önceden tanımlanmış süreç; Temporal'da dayanıklı biçimde yürütülen kod | 11, 21 |
| İz | trace | Bir çalıştırmanın baştan sona, adım adım kaydı | 20, 29 |
| İzleme | tracing | Bir uygulamanın çalıştırmalarını adım adım kaydedip inceleme | 20 |
| Kalıcı hata | permanent error | Yeniden denemekle düzelmeyecek hata (geçersiz kart, yetkisiz erişim) | 23 |
| Kalıtım | inheritance | Bir sınıfın başka bir sınıfın nitelik ve metotlarını devralması | 7 |
| Kalp atışı | heartbeat | Uzun süren bir activity'nin hâlâ çalıştığını ve ilerlemesini sunucuya bildirmesi | 23 |
| Kapanış | closure | İç fonksiyonun, tanımlandığı dış fonksiyonun değişkenlerini hatırlaması | 9 |
| Kapsam | scope | Bir adın programın hangi bölümünde geçerli olduğu | 5 |
| Kapsayıcı | container | Bir imajın, sistemin geri kalanından yalıtılmış olarak çalışan kopyası | 20 |
| Kenar | edge | LangGraph'ta düğümler arasındaki geçiş | 12 |
| Kesinti | interrupt | LangGraph'ta grafı durdurup dışarıdan bir değer beklemek | 17 |
| Kimlik bilgisi | credential | Bir servise kim olduğunuzu kanıtlayan bilgi (oturum, API anahtarı) | 11 |
| Kodek sunucusu | codec server | Temporal web arayüzü için şifreli verileri yetki denetimiyle çözen sunucu | 29 |
| Kontrol noktası | checkpoint | Grafın belirli bir andaki kaydedilmiş durumu | 16 |
| Koşullu kenar | conditional edge | Bir yönlendirme fonksiyonuna göre bir sonraki düğümü seçen kenar | 14 |
| Kum havuzu | sandbox | Temporal'ın workflow kodunu belirlenimsiz çağrılara karşı denetlediği yalıtılmış ortam | 21, 22 |
| Küme | set | Tekrarsız, sırasız eleman topluluğu | 4 |
| Liste | list | Değiştirilebilir, sıralı eleman topluluğu | 4 |
| Maskeleme | masking | Kişisel verileri bir kayda yazılmadan önce gizlemek | 20 |
| Metot | method | Bir nesneye ait fonksiyon | 2, 7 |
| Modül | module | İçe aktarılabilen bir Python dosyası | 6 |
| Nesne | object | Verisi (nitelikleri) ve davranışı (metotları) olan değer | 7 |
| Nitelik | attribute | Bir nesneye ait değer | 7 |
| Nonce | nonce | Şifrelemede bir kez kullanılan rastgele sayı | 29 |
| Olay döngüsü | event loop | Eşzamansız görevleri sırayla ilerleten mekanizma | 10 |
| Olay geçmişi | event history | Temporal'ın bir workflow çalıştırmasında olan her şeyi sırayla kaydettiği liste | 21 |
| Oturum | session | İzleme platformlarında aynı sohbete ait izlerin grubu | 20 |
| Özyineleme | recursion | Bir fonksiyonun kendini çağırması | 20 |
| Paket | package | Kurulabilen, yeniden kullanılabilir kod topluluğu | 1, 6 |
| Paralellik | parallelism | Birden fazla işin aynı anda, farklı işlemcilerde çalışması | 10 |
| Parametre | parameter | Fonksiyon tanımında girdiye verilen ad | 5 |
| Payload codec (veri kodeği) | payload codec | Temporal verilerini sunucuya gitmeden dönüştüren (ör. şifreleyen) bileşen | 29 |
| Puan | score | Bir ize eklenen değerlendirme ya da geri bildirim değeri | 20 |
| Reducer (indirgeyici) | reducer | Bir durum alanına gelen güncellemenin mevcut değerle nasıl birleştirileceğini belirleyen fonksiyon | 13 |
| Saf fonksiyon | pure function | Yan etkisi olmayan ve aynı girdiyle hep aynı sonucu veren fonksiyon | 5 |
| Saga | saga | Adımlardan biri başarısız olursa öncekileri telafi edici işlemlerle geri alan desen | 25 |
| Sanal ortam | virtual environment | Bir projenin paketlerini diğer projelerden yalıtan klasör | 1 |
| Sınıf | class | Nesnelerin nasıl oluşturulacağını tanımlayan kalıp | 7 |
| Sinyal | signal | Temporal'da çalışan workflow'a gönderilen, cevap beklemeyen mesaj | 24 |
| Sorgu | query | Temporal'da çalışan ya da bitmiş bir workflow'un durumunu değiştirmeden okumak | 24 |
| Sözdizimi hatası | syntax error | Kodun Python'un dil kurallarına uymaması | 1 |
| Sözlük | dictionary | Anahtar-değer çiftlerinden oluşan topluluk | 4 |
| Store | store | LangGraph'ta thread'ler arasında paylaşılan uzun süreli hafıza | 16 |
| Sürekli entegrasyon | continuous integration, CI | Her kod değişikliğinde testlerin otomatik çalıştırılması | 26 |
| Sürümleme | versioning | Çalışan workflow'ları bozmadan workflow kodunu değiştirme teknikleri | 25 |
| Süper adım | superstep | LangGraph'ta aynı anda çalışan düğümlerin oluşturduğu adım | 13 |
| Task Queue | task queue | Bkz. görev kuyruğu | 21 |
| Telafi edici işlem | compensating action | Önceki bir adımın etkisini geri alan işlem (iptal, iade) | 25 |
| Thread | thread | LangGraph'ta aynı konuşmaya ya da sürece ait kontrol noktaları dizisi; Python'da iş parçacığı | 10, 16 |
| Tip ipucu | type hint | Bir değişkenin ya da parametrenin beklenen tipini belirten not | 7, 8 |
| Tohum | seed | Aynı sonucu yeniden üretmek için bir üretece verilen başlangıç değeri | 29 |
| Token | token | Dil modelinin metni işlediği küçük parça (kelime ya da kelime parçası) | 11 |
| Tutamaç | handle | Temporal'da başlatılmış bir workflow'la konuşmaya yarayan nesne | 22 |
| Üreteç | generator | `yield` ile değerleri birer birer üreten fonksiyon | 9 |
| Veri dönüştürücü | data converter | Temporal'da değerleri sunucuya gönderilecek biçime çeviren ve geri çeviren bileşen | 22 |
| Worker | worker | Görev kuyruğundan iş alıp workflow ve activity kodunu çalıştıran süreç | 21 |
| Workflow görevi | workflow task | Workflow kodunun bir sonraki karara kadar ilerletilmesi işi | 21 |
| YAML | YAML | Girintiyle iç içe yapı kuran, insanların kolayca okuduğu yapılandırma biçimi | 20 |
| Yan etki | side effect | Bir fonksiyonun sonuç döndürmek dışında dünyada yaptığı değişiklik | 5 |
| Yapısal çıktı | structured output | Dil modelinden belirli bir şemaya uyan veri almak | 11 |
| Yedek model | fallback | Model bir isteği reddettiğinde isteği yanıtlayan başka bir model | 11, 29 |
| Yeniden deneme politikası | retry policy | Başarısız bir activity'nin ne zaman ve kaç kez yeniden deneneceğini belirleyen ayarlar | 23 |
| Yeniden oynatma | replay | Kaydedilmiş geçmişe bakarak kodu baştan çalıştırıp durumu yeniden kurmak | 16, 21 |
| Yeniden oynatma testi | replay test | Eski olay geçmişlerini yeni kodla oynatarak uyumluluğu denetleyen test | 26 |
| Yinelenebilir | iterable | Üzerinde `for` ile dolaşılabilen nesne | 9 |
| Yorumlayıcı | interpreter | Python kodunu okuyup çalıştıran program | 1 |
| Yönetici | supervisor | Çoklu ajan sistemlerinde işi uzman ajanlara dağıtan ajan | 19 |
| Yönlendirme fonksiyonu | routing function | Koşullu kenarda bir sonraki düğümün adını döndüren fonksiyon | 14 |
| Zaman yolculuğu | time travel | Grafı geçmişteki bir kontrol noktasından yeniden oynatmak ya da çatallamak | 16 |
| Zamanlama | schedule | Temporal'da bir workflow'un belirli aralıklarla ya da takvime göre başlatılması | 25 |
| Zamanlayıcı | timer | Workflow'un dayanıklı biçimde belirli bir süre beklemesi | 24 |
