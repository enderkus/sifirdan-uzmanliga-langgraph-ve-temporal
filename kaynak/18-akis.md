# Bölüm 18: Akış

Bir ajan bir soruyu yanıtlamak için birkaç araç çağırıp birkaç kez model çalıştırdığında, cevabın tamamı 10–20 saniye sürebilir. Bu sürede ekranda hiçbir şey olmazsa kullanıcı programın donduğunu düşünür. Oysa aynı 20 saniye, ekranda "hava durumu alınıyor...", "nüfus verileri karşılaştırılıyor..." gibi ara adımlar ve kelime kelime beliren bir cevapla geçtiğinde, bekleme çok daha kısa hissedilir. Kullanıcı ne olup bittiğini görür ve sisteme güvenir.

9\. bölümde üreteçlerle, 11. bölümde bir modelin yanıtını parça parça almakla tanışmıştık. Bu bölümde LangGraph'ın **akış** (streaming) yeteneklerini ele alacağız. Şunları öğreneceksiniz:

- Grafın durumunu adım adım akıtmak: `values` ve `updates` modları
- Model düğümlerinin ürettiği tokenları akıtmak: `messages` modu
- Düğümlerin içinden kendi ilerleme mesajlarınızı göndermek: `custom` modu
- Birden fazla modu birlikte kullanmak ve `version="v2"` biçimi
- Asenkron akış

## 18.1 Durumu akıtmak: `values` ve `updates`

12\. bölümden beri `stream_mode="updates"` ile her düğümün güncellemesini izliyoruz. Şimdi onun kardeşiyle karşılaştıralım:

<<<kod: bolum18/akis_modlari.py>>>

<<<cikti: bolum18/akis_modlari.py>>>

- **`values`**: Her adımdan sonra durumun **tamamını** verir. İlk parça başlangıç durumudur. Arayüzde her zaman durumun son hâlini göstermek istediğinizde kullanışlıdır. `invoke`'un varsayılan olarak döndürdüğü şey, aslında bu akışın son parçasıdır.
- **`updates`**: Her adımda yalnızca **değişen** kısmı, `{düğüm_adı: güncelleme}` biçiminde verir. Hangi düğümün ne yaptığını görmek istediğinizde idealdir; daha az veri taşır.

Durum büyüdükçe (yüzlerce mesajlık bir sohbet gibi) `values` modu her adımda bütün durumu tekrar tekrar gönderir. Bu yüzden ağ üzerinden bir istemciye akış yaparken genellikle `updates` tercih edilir.

## 18.2 Tokenları akıtmak: `messages`

Durum güncellemeleri ancak bir düğüm **bittiğinde** gelir. Bir model düğümü 10 saniye sürüyorsa, `updates` modunda 10 saniye hiçbir şey görmezsiniz. Modelin ürettiği metni **üretildiği anda** görmek için `messages` modunu kullanırsınız:

<<<kod: bolum18/token_akisi.py>>>

<<<cikti: bolum18/token_akisi.py>>>

Bu örnekte dikkat çekici bir şey var: Düğümlerin içinde modeli `model.stream(...)` ile değil, sıradan `model.invoke(...)` ile çağırdık. Yine de tokenlar akış hâlinde geldi. LangGraph, `messages` modunda bir graf çalıştırıldığında, düğümlerin içindeki bütün model çağrılarını otomatik olarak izler ve ürettikleri parçaları akışa ekler. Düğüm kodunu değiştirmeden grafın tamamını akış yapar hâle getirebilirsiniz.

`messages` modunda her parça bir demettir: `(mesaj_parcasi, bilgi)`.

- **`mesaj_parcasi`**: Bir `AIMessageChunk`. Metnine her zaman `.text` ile ulaşın; Claude'un düşünme blokları gibi metin dışı parçalar için `.text` boş döner, böylece ekrana yalnızca cevap metni yazılır.
- **`bilgi`**: Parçanın nereden geldiğini anlatan bir sözlük. En önemlisi `langgraph_node`, yani parçayı üreten düğümün adı. Örnekte bunu, düğüm değiştiğinde yeni bir satır başlatmak için kullandık. Birden fazla model çağıran bir grafta yalnızca belirli bir düğümün (ör. son cevabı yazan düğümün) tokenlarını göstermek için bu alana göre süzersiniz.

Kendi bilgisayarınızda çalıştırdığınızda başlığın ve paragrafın kelime kelime belirdiğini göreceksiniz.

## 18.3 Kendi akış mesajlarınız: `custom`

Her uzun süren iş bir model çağrısı değildir. Yüz dosyayı işleyen, bir veritabanında arama yapan ya da bir web sayfasını indiren bir düğüm de kullanıcıyı bekletebilir. Böyle düğümlerin içinden kendi ilerleme mesajlarınızı akışa ekleyebilirsiniz:

<<<kod: bolum18/ozel_akis.py>>>

<<<cikti: bolum18/ozel_akis.py>>>

`get_stream_writer()` bir **yazıcı** fonksiyon döndürür; ona verdiğiniz her değer, `custom` modunda dinleyen herkese anında iletilir. Değerin biçimi tamamen size kalmış: bir metin, bir sözlük, bir yüzde...

Bu örnekte ayrıca `stream_mode`'a bir **liste** verdik: `["custom", "updates"]`. Birden fazla mod istendiğinde her parça `(mod, veri)` biçiminde bir demet olur; hangi modun parçası olduğuna bakarak farklı davranırsınız. İlerleme mesajları düğüm çalışırken, durum güncellemesi ise düğüm bittiğinde geldi.

## 18.4 Hepsi bir arada: Bir ajanın akışı

Gerçek bir sohbet arayüzü genellikle birkaç modu birden kullanır: Araç çağrılarını ve sonuçlarını küçük bilgi satırları olarak, modelin cevabını ise kelime kelime gösterir. 15. bölümde gördüğümüz `create_agent` ile kurulan bir ajan için bunu yapalım:

<<<kod: bolum18/ajan_akisi.py>>>

<<<cikti: bolum18/ajan_akisi.py>>>

Bu sefer `stream`'e `version="v2"` parametresini de verdik. Bu sürümde her parça, birden fazla mod kullanılsa da kullanılmasa da aynı biçimde bir sözlüktür:

- **`type`**: Parçanın modu (`"updates"`, `"messages"`, `"custom"`...).
- **`data`**: Modun verisi; eski biçimdekiyle aynı.
- **`ns`**: Parçanın hangi alt graftan geldiği (19. bölümde alt grafları göreceğiz; ana graf için boştur).

Tek bir biçimle çalışmak, akışı işleyen kodu sadeleştirir: `if parca["type"] == ...` ile her türü ayrı ele alırsınız. Yeni kodlarda `version="v2"` kullanmanızı öneririm.

Akışın iki katmanını birlikte kullandık: `updates` ile ajanın **ne yaptığını** (hangi aracı hangi argümanlarla çağırdığını, ne sonuç aldığını), `messages` ile **ne söylediğini** gösterdik. `messages` parçalarını `langgraph_node == "model"` ile süzdük, çünkü yalnızca modelin cevabını kelime kelime göstermek istiyoruz.

Bu örneği ilk çalıştırdığımda araç İzmir için "bilinmiyor" döndürdü. Neden olduğunu tahmin edebilirsiniz: 15. bölümde anlattığım Türkçe "İ" tuzağı, bu kez de `sehir.lower()` satırında karşıma çıktı. İlginç olan modelin davranışıydı: Araç "bilinmiyor" dedikten sonra model, İzmir'in nüfusunu kendi bilgisinden tahmin edip cevaba ekledi. Akış sayesinde araç sonucunu ve modelin cevabını yan yana gördüğüm için hatayı ve modelin onu nasıl "örttüğünü" hemen fark ettim. Ajanların ara adımlarını görünür kılmanın değeri budur: Son cevap makul görünse bile, ona nasıl ulaşıldığını görmek istersiniz.

## 18.5 Asenkron akış

10\. ve 12. bölümlerde gördüğümüz gibi, bir sunucu aynı anda çok sayıda kullanıcıya hizmet verecekse asenkron çalışmak gerekir. Akışın asenkron karşılığı `astream`'dir ve `async for` ile dolaşılır:

<<<kod: bolum18/asenkron_akis.py>>>

<<<cikti: bolum18/asenkron_akis.py>>>

İki soru eşzamanlı olarak akıtıldı; her `akit` çağrısı kendi parçalarını topladı. Gerçek bir web sunucusunda her parçayı toplamak yerine, onu geldiği anda kullanıcının tarayıcısına iletirsiniz. Bunun için yaygın kullanılan yöntemlerden biri **SSE**'dir (server-sent events, "sunucu tarafından gönderilen olaylar"): Sunucunun, açık bir HTTP bağlantısı üzerinden istemciye art arda küçük mesajlar göndermesini sağlayan basit bir web standardı. Sohbet uygulamalarındaki "yazıyor" efekti çoğu zaman bu şekilde yapılır.

## 18.6 Hangi mod, ne zaman?

| Mod | Ne verir? | Ne zaman? |
|---|---|---|
| `values` | Her adımdan sonra durumun tamamı | Arayüzde durumun son hâlini göstermek |
| `updates` | Her adımda düğümün güncellemesi | Ajanın adımlarını izlemek, hata ayıklamak |
| `messages` | Model tokenları ve kaynak bilgisi | Cevabı kelime kelime göstermek |
| `custom` | Düğümlerin `get_stream_writer` ile gönderdiği değerler | Uzun işlerde ilerleme bildirmek |

Bu dördünün yanında hata ayıklama için daha ayrıntılı modlar da (`debug`, `tasks`, `checkpoints`) vardır; ihtiyaç duyduğunuzda belgelere bakabilirsiniz.

Son bir not: Kesintiler (17. bölüm) akışla da çalışır. Bir graf `interrupt` ile durduğunda, `updates` modunda `{"__interrupt__": (Interrupt(...),)}` biçiminde özel bir parça gelir ve akış sona erer. Grafı yine `Command(resume=...)` ile, istersek yine `stream` kullanarak sürdürürüz. Akış bittikten sonra `graf.get_state(yapilandirma).interrupts` ile de kontrol edebilirsiniz.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Tokenlar akmıyor, cevap tek seferde geliyor | `messages` yerine `updates` ya da `values` modu kullanılmış | `stream_mode="messages"` (ya da listede `"messages"`) |
| Ekrana `[{'type': 'thinking', ...}]` gibi yapılar yazılıyor | Parçanın `.content`'i yazdırılmış | `parca.text` kullanın |
| Ekranda kelimeler alt alta çıkıyor ya da gecikmeli geliyor | `print`'e `end=""` ve `flush=True` verilmemiş | `print(parca.text, end="", flush=True)` |
| Araç çağrısı argümanları parça parça, anlamsız görünüyor | `messages` modundaki araç isteği parçaları yazdırılmış | Araç isteklerini `updates` modundan okuyun |
| `ValueError: too many values to unpack` | Birden fazla mod istenmiş ama parça tek değer gibi açılmış (ya da tersi) | Çoklu modda `for mod, veri in ...`; ya da `version="v2"` ile `parca["type"]` |
| `get_stream_writer` çağrısı hata veriyor | Graf dışında, düğüm olmayan bir yerden çağrılmış | Yalnızca düğümlerin (ve araçların) içinde kullanın |

## Özet

- Akış, uzun süren ajan çalıştırmalarında kullanıcının neler olduğunu görmesini sağlar.
- `values` her adımdan sonra durumun tamamını, `updates` yalnızca düğüm güncellemelerini verir.
- `messages` modu, düğümlerin içindeki model çağrılarının tokenlarını (`invoke` ile çağrılsalar bile) `(parça, bilgi)` demetleri olarak akıtır; `bilgi["langgraph_node"]` parçanın kaynağını söyler; metin için `.text` kullanılır.
- `get_stream_writer()` ile düğümlerden `custom` modunda kendi mesajlarınızı gönderirsiniz.
- `stream_mode` bir liste olabilir; parçalar `(mod, veri)` olur. `version="v2"` her parçayı `{"type", "ns", "data"}` sözlüğü olarak verir.
- `astream` ve `async for` ile asenkron akış yapılır; web uygulamalarında parçalar genellikle SSE ile tarayıcıya iletilir.
- Ara adımları görünür kılmak, ajanın son cevabının arkasındaki hataları fark etmenizi sağlar.

## Alıştırmalar

1. **Yüzdeli ilerleme çubuğu.** 18.3'teki örneği, `custom` modunda yüzde değeri (`{"yuzde": 33}`) gönderecek şekilde değiştirin ve terminalde `[######    ] %60` gibi bir çubuk çizin. (İpucu: Satır başına dönmek için `print("\r...", end="", flush=True)`.)
2. **Yalnızca son cevap.** 12. bölümdeki üç düğümlü istem zincirini (`ozellik_cikar`, `tanitim_yaz`, `denetle`) `messages` modunda çalıştırın, ama ekrana yalnızca `tanitim_yaz` düğümünün tokenlarını yazdırın. Diğer düğümler çalışırken ekranda "(özellikler çıkarılıyor...)" gibi tek satırlık bir bilgi gösterin.
3. **Akış günlüğü.** Bir ajan çalıştırmasının bütün `updates` parçalarını bir JSON Lines dosyasına (her satıra bir JSON nesnesi) yazan bir program yazın. Her satırda düğüm adı, mesaj türü ve kısa bir içerik bulunsun. Mesaj nesnelerini JSON'a çevirmek için `mesaj.type` ve `mesaj.text` gibi alanları kullanın. Bu tür günlükler, üretimde ajanların davranışını sonradan incelemek için çok değerlidir.
4. **Eşzamanlı akışları birleştirmek.** 18.5'teki örneği, iki akışın parçalarını geldikleri sırayla, önlerine etiketleriyle (`[A] `, `[B] `) **anında** yazdıracak şekilde değiştirin (toplamadan). İki cevabın parçaları birbirine karışıyor mu? Kaç kez bir akıştan diğerine geçildiğini sayın. (Hiç karışmıyorsa, kullandığınız model sunucusu istekleri aynı anda değil sırayla işliyor olabilir; Claude API istekleri eşzamanlı işler.)

Çözümler: `kod/cozumler/bolum18.py`
