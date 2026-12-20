# Bölüm 12: İlk Grafınız

Bir fabrikadaki üretim bandını düşünün. Bir iş emri formu bant boyunca istasyondan istasyona ilerler. Her istasyondaki çalışan formu okur, kendi işini yapar ve sonucunu formun ilgili kısmına yazar: Biri parçaları keser ve "kesildi" diye işaretler, bir sonraki onları birleştirip "montaj tamam" yazar, en sondaki de kalite kontrolünü yapıp onay verir. Kimse formun tamamını baştan yazmaz; herkes yalnızca kendi kısmını doldurur. Bandın sonunda, bütün istasyonların katkısını taşıyan eksiksiz bir form çıkar.

LangGraph tam olarak böyle çalışır. Bu bölümde şunları öğreneceksiniz:

- Bir LangGraph uygulamasının üç temel parçası: **durum**, **düğüm** ve **kenar**
- Bir grafı kurmak, derlemek ve çalıştırmak
- Düğümlerin durumu nasıl güncellediği
- Grafın adımlarını izlemek ve grafı çizdirmek
- Dil modeli çağıran ilk grafınız
- Grafları asenkron çalıştırmak

## 12.1 Üç temel kavram

Önceki bölümde bir grafın düğümlerden ve kenarlardan oluştuğunu söylemiştik. LangGraph bu ikisine üçüncü bir kavram ekler:

- **Durum** (state): Graf boyunca taşınan ortak veri. Üretim bandındaki iş emri formu. Her düğüm durumu okuyabilir ve güncelleyebilir. LangGraph'ta durumun yapısını genellikle 8. bölümde öğrendiğiniz bir `TypedDict` ile tanımlarız.
- **Düğüm** (node): İşi yapan adım. Bandın bir istasyonu. LangGraph'ta bir düğüm, durumu parametre olarak alan ve **durumda neyin değişeceğini** bir sözlük olarak döndüren sıradan bir Python fonksiyonudur. Bu fonksiyon bir dil modelini çağırabilir, bir araç çalıştırabilir, bir hesap yapabilir; LangGraph içeriğine karışmaz.
- **Kenar** (edge): Bir düğümden sonra hangi düğümün çalışacağını belirleyen bağlantı. İstasyonlar arasındaki bant.

Ayrıca iki özel düğüm vardır: Grafın giriş noktasını gösteren **`START`** ve çıkış noktasını gösteren **`END`**.

5\. bölümde yazdığımız "minyatür LangGraph"ı hatırlıyorsanız, bu kavramların hiçbiri size yabancı gelmeyecek. Orada da bir durum sözlüğümüz, onu güncelleyen adım fonksiyonlarımız ve adımları sırayla çalıştıran bir döngümüz vardı. LangGraph aynı fikrin, dallanma, döngü, hafıza, insan onayı ve akış gibi yeteneklerle donatılmış profesyonel hâlidir.

## 12.2 İlk graf

<<<kod: bolum12/ilk_graf.py>>>

<<<cikti: bolum12/ilk_graf.py>>>

Kodu dört adımda inceleyelim.

**1. Durumu tanımlamak.** `Durum` sınıfı, grafımızın taşıyacağı verinin şeklini anlatıyor: bir `ad` ve bir `selam`, ikisi de metin. Bu bir `TypedDict` olduğu için durumun kendisi sıradan bir sözlüktür; `state["ad"]` diye okuruz.

**2. Düğümü yazmak.** `selamla` fonksiyonu durumu `state` parametresiyle alıyor, içinden `ad`'ı okuyor ve `{"selam": ...}` sözlüğünü döndürüyor. Dikkat edin: Durumun tamamını değil, **yalnızca değişen kısmı** döndürüyor. `ad` alanına dokunmuyor. Bu, üretim bandındaki çalışanın yalnızca kendi bölümünü doldurmasına benziyor.

> **Neden `state`?** Kitapta kendi adlarımızı Türkçe veriyoruz, ama düğüm fonksiyonlarının parametresine LangGraph belgelerindeki geleneğe uyarak İngilizce `state` (durum) adını vereceğiz. LangGraph'ın tip tanımları bu adı bekler; başka bir ad verirseniz program yine çalışır, ama mypy gibi tip denetleyicileri gereksiz uyarılar üretir.

**3. Grafı kurmak.** `StateGraph(Durum)` bir **graf kurucusu** (builder) oluşturur. Kurucu, bir mimarın çizim masası gibidir: Üzerine düğümleri ve kenarları yerleştirirsiniz ama henüz hiçbir şey çalışmaz.

- `add_node("selamla", selamla)` grafa bir düğüm ekler. İlk argüman düğümün adı, ikincisi çalıştırılacak fonksiyondur.
- `add_edge(START, "selamla")` "graf başladığında `selamla` düğümüne git" der.
- `add_edge("selamla", END)` "`selamla` bitince grafı sonlandır" der.

**4. Derlemek ve çalıştırmak.** `compile()` çizimi denetler (başlangıç noktası var mı, kenarlar var olan düğümleri mi gösteriyor?) ve çalıştırılabilir bir graf nesnesi üretir. `invoke` ise grafı verilen **başlangıç durumuyla** çalıştırır ve bittiğinde **son durumu** döndürür. Son durumda hem bizim verdiğimiz `ad` hem de düğümün eklediği `selam` var.

11\. bölümde bir dil modelini de `invoke` ile çağırmıştık. Bu bir tesadüf değil: LangChain ve LangGraph dünyasında çalıştırılabilen her şey (modeller, graflar, birazdan göreceğimiz araçlar) aynı ortak arayüzü paylaşır: `invoke`, `stream`, asenkron ikizleri `ainvoke`, `astream` ve birkaç tane daha. Bu ortak arayüzü sağlayan nesnelere LangChain'de **Runnable** (çalıştırılabilir) denir. Derlenmiş bir graf da bir Runnable'dır; yani bir grafı başka bir grafın içinde bir düğüm olarak bile kullanabilirsiniz (19. bölüm).

## 12.3 Durum adım adım nasıl değişir?

Tek düğümlü bir graf, bir fonksiyonu doğrudan çağırmaktan farksızdır. Grafların değeri birden fazla adım olduğunda ortaya çıkar. Şimdi metni üç adımda işleyen bir "hat" kuralım:

<<<kod: bolum12/metin_hatti.py>>>

<<<cikti: bolum12/metin_hatti.py>>>

Bu örnekte görmeniz gereken birkaç önemli nokta var:

- **Her düğüm, önceki düğümlerin yazdıklarını görür.** `incele`, `temizle`'nin yazdığı `temiz_metin`'i okuyor; `raporla` ise `incele`'nin yazdığı iki alanı. Düğümler birbirini doğrudan çağırmıyor; aralarındaki tek iletişim kanalı durum. Bu, her düğümü ayrı ayrı yazmayı, test etmeyi ve değiştirmeyi kolaylaştırır.
- **Bir düğüm birden fazla alanı birden güncelleyebilir.** `incele`, `kelime_sayisi` ve `en_uzun_kelime` alanlarını tek bir sözlükle döndürüyor.
- **Başlangıç durumunun eksiksiz olması gerekmez.** `Durum`'da beş alan tanımlı, ama grafı yalnızca `ham_metin` ile başlattık. Diğer alanlar düğümler çalıştıkça doldu.
- **`stream` ile adımları izleyebilirsiniz.** `invoke` yalnızca son durumu verirken, `stream` her düğüm bittiğinde bir parça üretir. `stream_mode="updates"` ile her parça, `{düğüm_adı: o düğümün döndürdüğü güncelleme}` biçimindedir. Hangi düğümün durumu nasıl değiştirdiğini görmek, hata ayıklamanın en etkili yoludur. 18. bölümde akışın diğer biçimlerini de göreceğiz.

LangGraph, düğümün döndürdüğü güncellemeyi mevcut duruma **birleştirir**. Varsayılan kural basittir: Güncellemedeki her anahtar, durumdaki aynı adlı alanın değerini **değiştirir** (üzerine yazar). Bir sonraki bölümde bu kuralı değiştirmeyi, örneğin bir listeye üzerine yazmak yerine eleman eklemeyi öğreneceğiz.

### Kısayol: `add_sequence`

Düğümleri tek tek ekleyip aralarını kenarlarla bağlamak, düz bir hat için biraz uzun. `add_sequence` aynı işi tek satırda yapar: Verdiğiniz fonksiyonları, adlarını düğüm adı olarak kullanarak ekler ve sırayla birbirine bağlar.

<<<kod: bolum12/grafi_ciz.py>>>

<<<cikti: bolum12/grafi_ciz.py>>>

Hattın son düğümünden `END`'e bir kenar eklemediğimizi fark ettiniz mi? Çıkan kenarı olmayan bir düğüm bittiğinde graf da kendiliğinden biter. Yine de okunabilirlik için `END`'i açıkça yazmak iyi bir alışkanlıktır; bundan sonraki örneklerde öyle yapacağız.

## 12.4 Grafı çizdirmek

Bir önceki örnekte, grafı çalıştırmadan önce `graf.get_graph().draw_mermaid()` ile yazdırdık. Çıktı, **Mermaid** adlı yaygın bir diyagram dilinde yazılmış bir metin. Bu metni mermaid.live gibi bir çevrimiçi düzenleyiciye yapıştırırsanız ya da GitHub'daki bir Markdown dosyasına ```` ```mermaid ```` bloğu içinde koyarsanız, kutulardan ve oklardan oluşan bir şemaya dönüşür:

```text
   __start__
       │
    onayla
       │
    paketle
       │
    kargola
       │
    __end__
```

Düz bir hatta bu şema pek bir şey anlatmıyor. Ama bir sonraki bölümlerde dallanan, döngüye giren ve paralel kollara ayrılan graflar kurduğumuzda, grafı görmek onu anlamanın en hızlı yolu olacak. Bir grafın beklediğiniz gibi kurulup kurulmadığından emin değilseniz, onu çizdirin.

## 12.5 Sessiz bir tuzak: Yanlış anahtar

LangGraph'a başlayan hemen herkesin bir kez düştüğü bir tuzak var:

<<<kod: bolum12/yanlis_anahtar.py>>>

<<<cikti: bolum12/yanlis_anahtar.py>>>

Düğüm `"sicaklik"` yerine yanlışlıkla `"sicakllik"` döndürdü. LangGraph, durumda tanımlı olmayan bu anahtarı **hata vermeden yok saydı**. Program çalıştı, ama sıcaklık bilgisi kayboldu. Gerçek bir uygulamada bu tür bir hata, saatlerce "model neden hava durumunu bilmiyor?" diye düşünmenize yol açabilir.

Korunmanın iki yolu var. Birincisi, 12.3'te gördüğünüz `stream_mode="updates"` ile düğümlerin gerçekte ne döndürdüğüne bakmak. İkincisi, 8. bölümde öğrendiğiniz tip denetimini kullanmak: Düğümün dönüş tipini `-> dict` yerine daha kesin yazarsanız mypy gibi bir araç bu hatayı siz programı çalıştırmadan yakalar. Bir sonraki bölümde bunun nasıl yapıldığını göreceğiz.

## 12.6 Dil modeliyle ilk graf

Şimdiye kadarki düğümler sıradan Python kodu çalıştırdı. Şimdi düğümlerden ikisinin Claude'u çağırdığı bir graf kuralım. Bir ürün için önce satış özelliklerini çıkaracak, sonra bu özelliklerden bir tanıtım metni yazacak, en sonunda da metnin uzunluğunu denetleyeceğiz:

<<<kod: bolum12/llm_zinciri.py>>>

<<<cikti: bolum12/llm_zinciri.py>>>

Bu yapıya **istem zinciri** (prompt chaining) denir: Bir model çağrısının çıktısı, bir sonrakinin girdisi olur. 11. bölümde bahsettiğimiz "iş akışı" kalıplarının en basitidir ve şaşırtıcı derecede etkilidir. Büyük bir görevi küçük, odaklı adımlara bölmek, her adımda modelin işini kolaylaştırır ve sonucu daha öngörülebilir kılar. Ayrıca her adımın çıktısını ayrı ayrı görebildiğiniz için bir şeyler ters gittiğinde sorunun hangi adımda olduğunu hemen anlarsınız.

Grafın yapısına dikkat edin:

- Modeli düğümlerin dışında, **bir kez** oluşturduk; düğümler onu paylaşıyor.
- `ozellik_cikar` modelin serbest metin yanıtını satırlara bölüp bir listeye çeviriyor. Modelden "her satıra bir özellik" istedik, ama modeller her zaman söyleneni harfiyen yapmaz; bu yüzden en fazla üç satır alarak kendimizi koruduk. 11. bölümdeki yapılandırılmış çıktı bu tür ayrıştırma işleri için daha sağlam bir yoldur; alıştırmalarda onu kullanacaksınız.
- `denetle` düğümü bir model çağırmıyor; sıradan bir Python fonksiyonu. LangGraph için iki düğüm türü arasında hiçbir fark yok. Gerçek uygulamalarda modeller ve sıradan kod hep böyle iç içedir: Model, yaratıcılık ve anlama gerektiren işleri, kod ise kesinlik gerektiren işleri yapar.
- Örnek çıktıdaki tanıtım metni istediğimiz 40 kelimenin altında kaldı. 14. bölümde, denetimden geçemeyen bir metni modele **yeniden yazdıran** bir döngü kuracağız. Grafların düz hatlardan daha güçlü olduğu yer de tam orası.

## 12.7 Asenkron graflar

10\. bölümde ağ çağrıları gibi beklemeli işlerin asenkron yapıldığında ne kadar hızlandığını görmüştük. LangGraph düğümleri de `async def` ile yazılabilir ve derlenmiş bir graf `ainvoke` ile asenkron çalıştırılabilir:

<<<kod: bolum12/asenkron_graf.py>>>

<<<cikti: bolum12/asenkron_graf.py>>>

Her çalıştırma 1 saniye bekliyor, ama `asyncio.gather` ile üçünü eşzamanlı başlattığımız için toplam süre 3 değil 1 saniye oldu. Gerçek bir sunucuda aynı grafı aynı anda yüzlerce kullanıcı için çalıştırmanız gerektiğinde bu fark hayati önem taşır.

İki kural akılda tutulmalı: Asenkron düğümleri olan bir grafı `ainvoke` (ya da `astream`) ile çalıştırın. Düğümleriniz içinde de modelleri `await model.ainvoke(...)` ile, yani asenkron olarak çağırın; 10. bölümde gördüğünüz gibi asenkron kodda engelleyici çağrılar bütün eşzamanlılığı bozar. Temporal ile birleştirdiğimiz Dördüncü Kısım'da dil modellerini ve dış servisleri çağıran bütün düğümlerimiz asenkron olacak.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `AttributeError: 'StateGraph' object has no attribute 'invoke'` | Kurucu derlenmeden çalıştırılmaya çalışılmış | `graf = kurucu.compile()`, sonra `graf.invoke(...)` |
| `ValueError: Graph must have an entrypoint` | `START`'tan çıkan kenar yok | `kurucu.add_edge(START, "ilk_dugum")` |
| `ValueError: Found edge ending at unknown node` | Kenar, adı yanlış yazılmış ya da eklenmemiş bir düğümü gösteriyor | Düğüm adlarını kontrol edin |
| `InvalidUpdateError: Expected dict, got ...` | Düğüm sözlük yerine başka bir şey döndürmüş | Düğümler her zaman `{"alan": değer}` biçiminde sözlük döndürmeli |
| Bir düğümün yazdığı bilgi kayboluyor | Döndürülen anahtar durumda tanımlı değil (yazım hatası) | Anahtarı düzeltin; `stream_mode="updates"` ile güncellemeleri izleyin |
| `KeyError` bir düğümün içinde | Düğüm, henüz hiçbir düğümün yazmadığı bir alanı okumaya çalışıyor | Başlangıç durumuna alanı ekleyin ya da düğüm sırasını kontrol edin |

## Özet

- Bir LangGraph uygulaması **durum** (ortak veri), **düğüm** (işi yapan fonksiyon) ve **kenardan** (düğümler arası geçiş) oluşur. `START` giriş, `END` çıkış noktasıdır.
- Durumu bir `TypedDict` ile tanımlarız. Düğümler durumu okur ve **yalnızca değişen alanları** bir sözlük olarak döndürür; LangGraph bunu duruma birleştirir (varsayılan olarak üzerine yazar).
- `StateGraph(Durum)` bir kurucu oluşturur; `add_node`, `add_edge` ve `add_sequence` ile graf kurulur; `compile()` çalıştırılabilir grafı üretir.
- `invoke` son durumu döndürür; `stream(stream_mode="updates")` her düğümün güncellemesini adım adım verir. Derlenmiş graflar da modeller gibi ortak **Runnable** arayüzünü paylaşır.
- `graf.get_graph().draw_mermaid()` grafın şemasını Mermaid diliyle üretir.
- Durumda tanımlı olmayan anahtarlar **sessizce yok sayılır**.
- **İstem zinciri**, model çağrılarını sırayla birbirine bağlayan basit ve etkili bir iş akışı kalıbıdır. Model çağıran düğümler ile sıradan kod çalıştıran düğümler arasında LangGraph için fark yoktur.
- Düğümler `async def` olabilir; asenkron graflar `ainvoke`/`astream` ile çalıştırılır.

## Alıştırmalar

1. **Not hesaplayıcı.** Bir öğrencinin adını ve sınav notlarını (bir liste) alan, üç düğümlü bir graf kurun: `ortalama_hesapla` (ortalamayı hesaplar), `harf_notu_ver` (85 ve üstü AA, 70 ve üstü BA, 50 ve üstü CC, altı FF) ve `karne_yaz` (ör. "Zeynep: ortalama 78.3, harf notu BA"). Grafı `stream_mode="updates"` ile çalıştırıp her adımın güncellemesini yazdırın ve grafın Mermaid şemasını üretin.
2. **Yapılandırılmış zincir.** 12.6'daki `llm_zinciri.py` örneğinde `ozellik_cikar` düğümünü, serbest metni satırlara bölmek yerine `with_structured_output` ile tam olarak üç özellik içeren bir Pydantic modeli döndürecek şekilde değiştirin. İpucu: `ozellikler: list[str] = Field(min_length=3, max_length=3)`.
3. **Çevirmen hattı.** İki model çağrısı yapan bir graf kurun: İlk düğüm Türkçe bir cümleyi İngilizceye çevirsin, ikinci düğüm İngilizce çeviriyi tekrar Türkçeye çevirsin. Son düğüm (model çağırmadan) orijinal cümle ile geri çevrilmiş cümleyi yan yana yazdırsın. Bu tekniğe "geri çeviri" (back-translation) denir ve çeviri kalitesini kabaca denetlemek için kullanılır.
4. **Asenkron zincir.** Üçüncü alıştırmadaki grafın düğümlerini `async def` yapın ve modeli `await model.ainvoke(...)` ile çağırın. Grafı üç farklı cümle için `asyncio.gather` ile eşzamanlı çalıştırın ve toplam süreyi, üç cümleyi sırayla çevirmenin süresiyle karşılaştırın.

Çözümler: `kod/cozumler/bolum12.py`
