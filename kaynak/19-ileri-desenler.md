# Bölüm 19: İleri Desenler

Şimdiye kadar öğrendiklerinizle tek bir ajanı ya da tek bir iş akışını baştan sona kurabiliyorsunuz. Ama uygulamalar büyüdükçe yeni sorular ortaya çıkar: Yüzlerce düğümlük bir grafı nasıl düzenli tutarım? Sayısını önceden bilmediğim işleri nasıl paralel çalıştırırım? Tek bir ajanın kaldıramayacağı kadar geniş bir görevi birden fazla uzman ajana nasıl bölerim? Ve her şeyi graf olarak çizmek zorunda mıyım?

Bu bölümde bu soruların cevabı olan dört deseni öğreneceksiniz:

- **Alt graflar**: Büyük grafları küçük, yeniden kullanılabilir parçalara bölmek
- **`Send` ile map-reduce**: Sayısı çalışma anında belli olan işleri paralel yürütüp sonuçları birleştirmek
- **Çoklu ajan**: Bir yöneticinin uzman ajanlar arasında iş dağıttığı sistemler
- **Functional API**: Graf çizmeden, sıradan Python fonksiyonlarıyla LangGraph'ın bütün yeteneklerini kullanmak

## 19.1 Alt graflar

Büyük bir programı fonksiyonlara, modüllere ve paketlere ayırdığınız gibi (5. ve 6. bölümler), büyük bir grafı da daha küçük graflara ayırabilirsiniz. Derlenmiş bir graf da bir Runnable olduğu için (12. bölüm), onu başka bir grafa **doğrudan bir düğüm olarak** ekleyebilirsiniz:

<<<kod: bolum19/alt_graf.py>>>

<<<cikti: bolum19/alt_graf.py>>>

`on_isleme_grafi` kendi başına çalışabilen, iki düğümlü bir graf. Ana grafa `add_node("on_isleme", on_isleme_grafi)` ile eklediğimizde, ana grafın gözünde tek bir düğüm oluyor. Ana graf ve alt graf **ortak bir alanı** paylaşıyor: `temiz_metin`. Alt graf, ana grafın durumundan kendi şemasındaki alanları (`metin`, `temiz_metin`) okuyor; bittiğinde güncellediği ortak alanlar ana grafın durumuna yazılıyor. `kelime_sayisi` gibi yalnızca ana grafta olan alanlar alt grafa hiç gitmiyor.

Normalde akış, alt grafın içini bir "kara kutu" olarak gösterir: Yalnızca `on_isleme` düğümünün bittiğini görürsünüz. `stream(..., subgraphs=True)` ile alt grafın kendi adımları da akışa katılır. `version="v2"` biçiminde her parçanın `ns` (namespace, ad alanı) alanı, parçanın hangi alt graftan geldiğini söyler: Ana graf için boş bir demet, alt graf için `("on_isleme:<kimlik>",)` gibi bir yol. Örnekte kimlik kısmını atıp yalnızca adı yazdırdık.

Alt grafların faydaları, fonksiyonların faydalarıyla aynıdır: **düzen** (her alt graf tek bir işi yapar), **yeniden kullanım** (aynı ön işleme alt grafı birden fazla ana grafta kullanılabilir), **ayrı test** (alt grafı tek başına `invoke` edip deneyebilirsiniz) ve **ekip çalışması** (farklı kişiler farklı alt grafları geliştirebilir).

### Farklı şemalı alt graflar

Alt grafın durumu ana grafınkiyle hiç ortak alan paylaşmıyorsa ne olacak? O zaman alt grafı bir düğümün **içinden**, sıradan bir fonksiyon gibi çağırırsınız ve girdisini, çıktısını kendiniz dönüştürürsünüz:

<<<kod: bolum19/farkli_durumlu_alt_graf.py>>>

<<<cikti: bolum19/farkli_durumlu_alt_graf.py>>>

`etiket_yaz` düğümü, ana grafın durumundan alt grafın beklediği girdiyi (`deger`, `birim`) hazırlıyor, alt grafı iki kez çağırıyor ve sonuçlarını kendi alanına (`etiket`) yazıyor. Bu yaklaşım daha esnektir: Alt graf, ana grafın yapısından tamamen bağımsız kalır. Çoklu ajan sistemlerinde, her ajanın kendi özel mesaj geçmişine sahip olmasını istediğinizde tam olarak böyle yaparsınız; 19.3'te göreceğiz.

## 19.2 `Send` ile map-reduce

14\. bölümde paralel kolları `add_edge` ile, yani **önceden** çizerek kurmuştuk: Hava durumu, otel ve etkinlik için üç ayrı düğüm. Peki kaç paralel iş olacağını önceden bilmiyorsanız? Kullanıcı bazen iki, bazen yirmi belge yükleyebilir ve her belgenin ayrı ayrı işlenmesini isteyebilirsiniz.

Bunun için **`Send`** kullanılır. Bir yönlendirme fonksiyonu tek bir düğüm adı yerine bir `Send` nesneleri listesi döndürebilir. Her `Send`, belirli bir düğüme, **kendine özel bir durumla** gönderilen bir görevdir:

<<<kod: bolum19/send_temel.py>>>

<<<cikti: bolum19/send_temel.py>>>

- `dagit` yönlendirme fonksiyonu, her dosya için `Send("isle", {"dosya": d})` üretiyor. Böylece `isle` düğümü, dosya sayısı kadar **paralel** çalışıyor.
- Her `isle` çağrısı ana grafın durumunu değil, kendisine gönderilen küçük durumu (`DosyaDurumu`) alıyor. Bir işçinin yalnızca kendi işine ait bilgiyi görmesi hem kodu sadeleştirir hem de gereksiz veri taşımayı önler.
- İşçilerin sonuçları, `operator.add` reducer'ı sayesinde `sonuclar` listesinde toplanıyor.
- `raporla` düğümü, bütün `isle` görevleri bittikten sonra **bir kez** çalışıyor.
- `add_conditional_edges(START, dagit, ["isle"])` çağrısındaki liste, 16. bölümde gördüğümüz gibi olası hedefleri LangGraph'a bildiriyor.

Süreye dikkat edin: İki dosya da beş dosya da yarım saniyede işlendi. İş sayısı arttıkça kazanç da artıyor.

Bu desenin genel adı **map-reduce**'tur (eşle-indirge): Önce bir işi parçalara bölüp her parçaya aynı işlemi uygularsınız (**map**), sonra sonuçları tek bir sonuçta birleştirirsiniz (**reduce**). Dil modelleriyle çok sık kullanılır: uzun bir belgenin bölümlerini ayrı ayrı özetleyip özetleri birleştirmek, yüzlerce müşteri yorumunu tek tek analiz edip bir rapor çıkarmak gibi:

<<<kod: bolum19/map_reduce.py>>>

<<<cikti: bolum19/map_reduce.py>>>

Her yorum ayrı bir model çağrısıyla, kendi küçük bağlamında analiz edildi; `raporla` ise yalnızca kısa analizleri görerek özeti yazdı. Bin yorumu tek bir model çağrısına sığdırmaya çalışmak yerine bu yolu izlemek hem bağlam penceresini korur hem de her analizin kalitesini artırır: Model her seferinde tek bir yoruma odaklanır.

> **Not:** Paralel model çağrıları, kullandığınız API'nin **hız sınırlarına** (rate limit) takılabilir. Çok sayıda `Send` ile çalışırken hata alırsanız, yeniden deneme ayarlarına (11. bölüm) ve eşzamanlılığı sınırlamaya (`invoke`'un yapılandırmasındaki `max_concurrency` anahtarı) bakın. Kitabın Üçüncü Kısmı'nda Temporal ile bu tür sınırları çok daha sağlam biçimde yöneteceğiz.

## 19.3 Çoklu ajan sistemleri

Tek bir ajana çok fazla araç ve çok geniş bir görev verdiğinizde performansı düşer: Hangi aracı ne zaman kullanacağını şaşırır, sistem istemi uzayıp karmaşıklaşır, bağlam penceresi alakasız bilgilerle dolar. Bir şirkette her işi tek bir kişiye yaptırmadığınız gibi, karmaşık görevleri de **uzman ajanlara** bölebilirsiniz.

En yaygın çoklu ajan desenlerinden biri **yönetici** (supervisor) desenidir: Bir yönetici ajan isteği değerlendirir, hangi uzmanın çalışması gerektiğine karar verir, uzmana bir görev verir, raporunu alır ve iş bitene kadar bunu tekrarlar:

<<<kod: bolum19/yonetici_ajan.py>>>

<<<cikti: bolum19/yonetici_ajan.py>>>

Bu sistemde bu bölüme kadar öğrendiğiniz neredeyse her şey bir arada:

- **Uzmanlar**, 15. bölümdeki `create_agent` ile kurulmuş, her biri yalnızca kendi araçlarına sahip küçük ajanlar. Her uzman ana grafa bir düğümün içinden, kendi mesaj geçmişiyle çağrılıyor; yani 19.1'deki "farklı şemalı alt graf" deseni. Uzmanın kendi içinde yaptığı araç çağrıları ana grafın durumunu kirletmiyor; ana grafa yalnızca son raporu dönüyor.
- **Yönetici**, kararını yapılandırılmış çıktıyla (11. bölüm) veriyor ve yönü `Command` ile seçiyor (14. bölüm). Uzmanlar da işleri bitince `Command(goto="yonetici")` ile kontrolü yöneticiye geri veriyor.
- **Raporlar**, reducer'lı bir listede birikiyor (13. bölüm).
- **Güvenlik sınırları**: Kodda en fazla dört rapor kontrolü ve çalıştırmada `recursion_limit` (14. bölüm). Bir yöneticinin uzmanları sonsuz bir döngüde birbirine yönlendirmesi, çoklu ajan sistemlerinin bilinen bir sorunudur.

Bu örneğin ilk sürümü öğretici biçimde başarısız oldu. Yöneticiye uzmanları tanıtmamış ve uzmanlara kullanıcının isteğini **olduğu gibi** iletmiştim. Sonuç: Hava uzmanı, otel fiyatlarını da kendi bildiğince "tahmin ederek" uzun bir rapor yazdı, yönetici de bütçe uzmanını hiç çağırmadan aynı hava uzmanını üç kez çalıştırdı. Düzeltmek için iki şey yaptım. Birincisi, yöneticinin istemine ekibi ve görevlerini yazıp "zaten rapor vermiş bir uzmanı tekrar çağırma" dedim. İkincisi, yöneticinin her uzmana **kendine özel, tek cümlelik bir görev** vermesini sağladım (`gorev` alanı) ve uzmanlara "yalnızca sana verilen görevi yap, araç sonucuna dayan" talimatını ekledim. Ders şu: Çoklu ajan sistemlerinde her ajanın **neyi bildiği** ve **neyi bilmediği** dikkatle tasarlanmalıdır. Uzmanı odakta tutmanın en iyi yolu, ona yalnızca işini yapmak için gereken bilgiyi vermektir.

### Ne zaman çoklu ajan?

Çoklu ajan sistemleri etkileyicidir, ama her zaman doğru seçim değildir. Daha fazla model çağrısı, daha fazla maliyet ve gecikme, daha fazla hata noktası demektir. 11. bölümdeki ilke burada da geçerli: **Problemi çözen en basit yapıyla başlayın.** Tek bir ajan iyi araçlarla işi görüyorsa onu bölmeyin. Çoklu ajana şu durumlarda başvurun: Görev doğal olarak birbirinden bağımsız uzmanlık alanlarına ayrılıyorsa, tek bir ajanın araç sayısı ve talimatları yönetilemez hâle geldiyse, ya da alt görevler paralel yürütülebiliyorsa.

> **Devretme deseni:** Yönetici deseninin yanında bir de **devretme** (handoff) deseni vardır: Merkezi bir yönetici yerine, her ajan gerektiğinde kontrolü doğrudan başka bir ajana devreder. Örneğin bir karşılama ajanı, kullanıcının sorunu teknikse konuşmayı teknik destek ajanına devreder. LangGraph'ta bu genellikle, ajana verilen ve bir `Command(goto=...)` döndüren özel "devret" araçlarıyla yapılır.

## 19.4 Functional API

Şimdiye kadar her şeyi düğümler ve kenarlarla, yani bir **graf** olarak çizdik. Bu, karmaşık akışları görselleştirmek ve anlamak için güçlü bir yaklaşım. Ama bazen akışınız sıradan Python koduyla çok daha doğal ifade edilir: birkaç adım, bir `if`, bir döngü... LangGraph'ın **Functional API**'si (fonksiyonel arayüz), checkpointer, kesintiler ve akış gibi bütün yetenekleri, graf çizmeden, iki dekoratörle kullanmanızı sağlar:

<<<kod: bolum19/fonksiyonel_api.py>>>

<<<cikti: bolum19/fonksiyonel_api.py>>>

İki yapı taşı var:

- **`@task`** (görev): Bir iş birimini işaretler. Bir görev çağrıldığında hemen çalışmaz; arka planda başlatılır ve bir **gelecek** (future) nesnesi döndürür. Sonucuna `.result()` ile ulaşırsınız; sonuç hazır değilse beklenir. Örnekte üç fiyat görevini önce başlattık, sonra sonuçlarını topladık; görevler paralel çalıştığı için üç yarım saniyelik iş toplam yarım saniye sürdü.
- **`@entrypoint`** (giriş noktası): İş akışının ana fonksiyonunu işaretler. `checkpointer` parametresi alır; dekoratörün ürettiği nesne, derlenmiş bir graf gibi `invoke`, `stream` ve `get_state` metotlarına sahiptir.

En ilginç kısım, kesintiden sonra olanlar: Graf sürdürüldüğünde giriş noktası fonksiyonu **baştan** çalıştı (17. bölümdeki kural), ama fiyat görevleri **yeniden çalışmadı**: "fiyatı getiriliyor" satırları ikinci kez yazılmadı. Çünkü tamamlanmış görevlerin sonuçları checkpointer'a kaydedilmişti; fonksiyon yeniden çalışırken görev çağrıları bu kayıtlı sonuçları döndürdü. Yani yan etkili ya da pahalı işleri `@task` içine koymak, onları yeniden çalıştırmalardan korur.

Bu mekanizmayı aklınızın bir köşesine yazın: **Kodu baştan çalıştır, ama tamamlanmış adımların sonuçlarını kayıttan oku.** Kitabın Üçüncü Kısmı'nda Temporal'ın çalışma prensibini öğrendiğinizde aynı fikirle, çok daha güçlü bir biçimde, yeniden karşılaşacaksınız.

### Graf mı, fonksiyon mu?

İki arayüz aynı altyapı üzerinde çalışır ve aynı yetenekleri sunar; birbirlerinin içinde de kullanılabilirler (bir `@task` içinden bir graf çağırabilir, bir grafın düğümünde bir giriş noktası kullanabilirsiniz). Seçim çoğunlukla bir zevk ve okunabilirlik meselesidir:

- **Graph API**: Akış dallanıyor, döngüye giriyor ve birden fazla yoldan birleşiyorsa; akışı görselleştirmek ve ekiple paylaşmak istiyorsanız; durumun her adımda nasıl değiştiğini açıkça modellemek istiyorsanız.
- **Functional API**: Akış doğrusal ya da basit koşullardan ibaretse; mevcut bir Python kodunu az değişiklikle hafıza ve insan onayı yetenekleriyle donatmak istiyorsanız.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Alt grafın yazdığı alan ana grafta görünmüyor | Alan yalnızca alt grafın şemasında var, ana grafta yok | Alanı ana grafın şemasına da ekleyin ya da alt grafı bir düğüm içinden çağırıp sonucu dönüştürün |
| Akışta alt grafın adımları görünmüyor | `subgraphs=True` verilmemiş | `stream(..., subgraphs=True)` |
| `Send` ile gönderilen işçi `KeyError` veriyor | İşçi düğümü ana grafın alanlarını okumaya çalışıyor, oysa yalnızca `Send` ile gönderilen durumu alır | İşçinin ihtiyaç duyduğu her şeyi `Send`'in durumuna koyun |
| Paralel işçilerin sonuçları birbirini siliyor | Sonuç alanında reducer yok | `Annotated[list, operator.add]` |
| Yönetici aynı uzmanı tekrar tekrar çağırıyor | Yönetici ekibi ve gelen raporları yeterince net görmüyor | Ekibi istemde tanıtın, raporları gösterin, kodda bir tekrar/sayı sınırı koyun |
| Uzman ajan görev alanı dışında "tahmin" yürütüyor | Uzmana bütün istek olduğu gibi verilmiş | Uzmana yalnızca kendi görevini verin; araç sonuçlarına dayanmasını isteyin |
| `@task` sonucu yerine bir gelecek nesnesi kullanılıyor | `.result()` çağrılmamış | `sonuc = gorev(x).result()` |

## Özet

- **Alt graflar** büyük grafları düzenler. Derlenmiş bir graf, ortak alanları paylaşıyorsa doğrudan düğüm olarak eklenir; şemalar farklıysa bir düğümün içinden çağrılıp girdisi ve çıktısı dönüştürülür. `stream(..., subgraphs=True)` alt grafların adımlarını da akıtır; `ns` alanı kaynağı söyler.
- **`Send`**, sayısı çalışma anında belli olan işleri paralel başlatır; her `Send` hedef düğüme kendine özel bir durum taşır. Sonuçlar reducer ile toplanır. Bu, **map-reduce** desenidir ve büyük veriyi dil modelleriyle işlemenin temel yoludur.
- **Çoklu ajan** sistemlerinde bir **yönetici**, uzman ajanlara görev dağıtır ve raporlarını toplar. Her ajanın bağlamını dar ve odaklı tutun; döngülere sınır koyun; gerekmedikçe çoklu ajana başvurmayın.
- **Functional API**, `@entrypoint` ve `@task` ile graf çizmeden LangGraph yeteneklerini sunar. Görevler paralel çalışır ve sonuçları kaydedilir; sürdürülen bir giriş noktası baştan çalışır ama tamamlanmış görevler yeniden çalışmaz.

## Alıştırmalar

1. **Yeniden kullanılabilir doğrulama alt grafı.** Bir e-posta adresini ve bir telefon numarasını doğrulayan, kendi şeması olan (`deger`, `tur`, `gecerli`, `mesaj`) bir alt graf yazın. Bir "üye kaydı" ana grafında bu alt grafı bir düğümün içinden iki kez (e-posta ve telefon için) çağırın ve iki sonucu birleştirip kaydın geçerli olup olmadığına karar verin.
2. **Paralel çeviri.** Bir cümleyi `Send` ile aynı anda beş farklı dile (İngilizce, Almanca, Fransızca, İspanyolca, Japonca) çeviren bir graf kurun. Her işçi `{"dil": ..., "metin": ...}` durumunu alsın. Sonuçları `dil: çeviri` biçiminde bir sözlük reducer'ında toplayın ve dillere göre alfabetik sırayla yazdırın.
3. **Üç uzmanlı yönetici.** 19.3'teki seyahat ekibine üçüncü bir uzman ekleyin: `etkinlik_uzmani` (bir `etkinlik_ara(sehir)` aracıyla). Kullanıcı yalnızca hava ve etkinlik sorduğunda yöneticinin bütçe uzmanını çağırmadığını, üçünü birden sorduğunda üçünü de çağırdığını gösterin.
4. **Functional API ile değerlendirici döngü.** 14. bölümdeki slogan yazma döngüsünü Functional API ile yeniden yazın: `slogan_yaz` ve `denetle` birer `@task` olsun, giriş noktası bir `for` döngüsüyle en fazla üç deneme yapsın. Graph API sürümüyle karşılaştırın: Hangisi size daha okunaklı geldi?

Çözümler: `kod/cozumler/bolum19.py`
