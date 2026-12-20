# Bölüm 14: Dallanma, Döngüler ve Paralel Kollar

Şimdiye kadar kurduğumuz bütün graflar düz bir çizgiydi: A'dan sonra B, B'den sonra C. Bu, bir trenin raylar üzerinde ilerlemesine benziyor; durakları önceden bellidir ve tren hiçbir zaman yolunu değiştirmez. Gerçek dünyadaki süreçler ise daha çok bir şehirdeki araç trafiğine benzer: Kavşaklarda koşullara göre yön değiştirilir, bazı yollar bir döngü hâlinde aynı yere geri döner, bazen de bir grup araç farklı yollara dağılıp ileride tekrar buluşur.

Bu bölümde graflarımıza bu yetenekleri kazandıracağız:

- **Koşullu kenarlar** ile duruma göre farklı düğümlere gitmek
- Yönlendirme kararını bir dil modeline vermek
- **Döngüler** kurmak ve onları güvenle sınırlamak
- **Paralel kollar** ile işleri aynı anda yapıp sonuçları birleştirmek
- **`Command`** ile durumu güncellemek ve yön seçmek işini tek adımda yapmak

Bu bölümün sonunda bir ajanın iskeletini oluşturan bütün yapı taşlarına sahip olacaksınız.

## 14.1 Koşullu kenarlar

Bir müşteri destek sistemi düşünün: Gelen mesaj fatura ile ilgiliyse muhasebeye, teknik bir sorunsa destek ekibine, diğer her şey için genel bir yanıta yönlendirilsin. Bunun için bir **koşullu kenar** (conditional edge) gerekir:

<<<kod: bolum14/yonlendirme.py>>>

<<<cikti: bolum14/yonlendirme.py>>>

Koşullu kenarın iki parçası var:

1. **Yönlendirme fonksiyonu** (`yonlendir`): Durumu alır ve bir sonraki düğümün **adını** döndürür. Bir düğüme benzer, ama durumu güncellemez; yalnızca yön gösterir. Kavşaktaki trafik polisi gibidir.
2. **`add_conditional_edges("siniflandir", yonlendir)`**: "`siniflandir` düğümü bittikten sonra, nereye gidileceğine `yonlendir` fonksiyonu karar versin" der.

Yönlendirme fonksiyonunun dönüş tipine dikkat edin: `Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]`. 8. bölümde gördüğümüz `Literal`, fonksiyonun yalnızca bu üç değerden birini döndürebileceğini belirtir. LangGraph bu bilgiyi okuyarak koşullu kenarın hangi düğümlere gidebileceğini **önceden** bilir ve grafı doğru çizer. Çıktının sonundaki Mermaid satırlarına bakın: Normal kenarlar `-->` ile, koşullu kenarlar ise kesikli çizgiyle `-.->` gösteriliyor. Dönüş tipini yazmasaydınız graf yine çalışırdı, ama LangGraph olası hedefleri bilemeyeceği için çizim eksik kalırdı.

Yönlendirme fonksiyonu grafı bitirmek için `END` de döndürebilir. `END` aslında `"__end__"` metnidir; bu yüzden `Literal` içinde `"__end__"` olarak yazılır. Birazdan döngülerde bunu kullanacağız.

> **Alternatif:** `add_conditional_edges`'e üçüncü bir argüman olarak bir sözlük verebilirsiniz: `add_conditional_edges("siniflandir", yonlendir, {"fatura": "fatura_ekibi", "teknik": "teknik_ekip", "genel": "genel_yanit"})`. Bu durumda yönlendirme fonksiyonu düğüm adı yerine bir etiket döndürür ve sözlük etiketi düğüm adına çevirir. Eski örneklerde bu yazımı sık görürsünüz.

## 14.2 Kararı modele bırakmak

Önceki örnekteki anahtar kelime eşleştirmesi kırılgandır: "Kartımdan iki kez para çekilmiş" mesajı "fatura" kelimesini içermez, ama bir fatura sorunudur. Yönlendirme kararını bir dil modeline bırakalım. Yapı aynı kalıyor; değişen tek şey `siniflandir` düğümünün içi:

<<<kod: bolum14/llm_yonlendirici.py>>>

<<<cikti: bolum14/llm_yonlendirici.py>>>

Model, yapılandırılmış çıktı sayesinde kategoriyi her zaman üç geçerli değerden biri olarak döndürüyor; `yonlendir` fonksiyonu da bu değeri bir düğüm adına çeviriyor. Ayrıca modelden kararının **gerekçesini** de istedik. Gerekçe, yanlış yönlendirmelerin nedenini anlamanızı sağlar ve küçük bir bonusu daha vardır: Modelden gerekçe istemek, onu kararı vermeden önce durumu değerlendirmeye yönlendirir.

Bu örneği hazırlarken, test için kullandığım modelle öğretici bir şey yaşadım. İlk sürümde model, "iki kez para çekilmiş" mesajını, gerekçesinde "sistem hatası olabilir" diyerek "teknik" olarak sınıflandırdı. Model aslında haksız değildi; mesaj gerçekten iki kategoriye de uyuyordu. Sorun, **bizim** kuralımızın belirsiz olmasıydı. İsteme "Para, ödeme ve ücretle ilgili her şey 'fatura' kategorisindedir; sorun teknik görünse bile" cümlesini ekleyince doğru yönlendirdi. Bir sınıflandırıcı yanlış karar verdiğinde ilk sorulacak soru şudur: Bir insan bu talimatla doğru kararı verebilir miydi?

Bu kalıba **yönlendirme** (routing) denir ve 11. bölümde bahsettiğimiz iş akışı kalıplarından biridir: Model yalnızca bir karar verir; o kararın ardından ne olacağını kod belirler.

## 14.3 Döngüler

Koşullu bir kenar, daha önce çalışmış bir düğümü gösterebilir. İşte bu kadar: Bir **döngü** kurdunuz. 12. bölümün sonunda söz verdiğim yeniden yazma döngüsünü şimdi kuralım. Model bir slogan yazacak, kod kuralları denetleyecek, kurallara uymayan slogan geri bildirimle birlikte yeniden yazılacak:

<<<kod: bolum14/yeniden_yazma.py>>>

<<<cikti: bolum14/yeniden_yazma.py>>>

Grafın yapısı şöyle:

```text
START → yaz → denetle ─┬─(geçti)──────────→ END
          ↑            ├─(deneme hakkı bitti)→ END
          └────────────┴─(sorun var)
```

- `yaz` düğümü, eğer durumda bir geri bildirim varsa onu istemine ekliyor. Böylece model ikinci denemede ilk denemesini ve neyin yanlış olduğunu görüyor.
- `denetle` düğümü kuralları **Python koduyla** denetliyor ve bulduğu sorunları `geri_bildirim` alanına yazıyor.
- `devam_mi` yönlendirme fonksiyonu üç durumdan birine karar veriyor: Sorun yoksa `END`, deneme hakkı bittiyse yine `END`, aksi hâlde `yaz`'a geri dön.

Kitabı hazırlarken aldığım çıktıda model üç denemede de karakter sınırını tutturamadı ve döngü, deneme sınırına ulaşınca durdu. Sizin çalıştırmanızda model ilk denemede de başarılı olabilir. Ama çıktı öğretici: Dil modelleri metni token olarak gördüğü için (11. bölüm) karakter saymakta zorlanır. Kesin, ölçülebilir kuralları modelin "dikkatine" bırakmak yerine kodla denetlemenin nedeni budur. Geri bildirimin somut olduğuna da dikkat edin: "çok uzun" değil, "23 karakter, 20 ile 22 arasında olmalı".

Bu kalıba **değerlendirici-iyileştirici** (evaluator-optimizer) denir: Bir adım üretir, bir başka adım değerlendirir ve geri bildirim verir; döngü sonuç yeterince iyi olana kadar sürer. Değerlendirmeyi burada kod yaptı; açık uçlu kriterler için (ör. "metin samimi mi?") değerlendirici olarak ikinci bir model çağrısı da kullanabilirsiniz.

### Her döngünün bir çıkışı olmalı

`devam_mi` içindeki `EN_FAZLA_DENEME` kontrolü, bu örneğin en önemli satırıdır. Onsuz, kuralları hiç tutturamayan bir model grafı sonsuza kadar döndürür ve her turda token harcar. Peki bir döngünün çıkış koşulunu yanlış yazarsanız ne olur?

<<<kod: bolum14/sonsuz_dongu.py>>>

<<<cikti: bolum14/sonsuz_dongu.py>>>

LangGraph, bir çalıştırmada atılabilecek adım sayısını **`recursion_limit`** ayarıyla sınırlar. Sınıra ulaşılınca bir `GraphRecursionError` fırlatılır ve graf durdurulur. `invoke`'un ikinci argümanı, çalıştırmaya özel ayarları içeren bir **yapılandırma** (config) sözlüğüdür; sınırı orada belirledik.

Bu güvenlik ağını hafife almayın. LangGraph'ın bu sürümünde varsayılan sınır 10.007 adım gibi çok yüksek bir değer. Model çağıran döngülerde bu, ciddi bir faturaya dönüşebilir. Model çağıran her döngüde iki önlem alın: Durumda bir sayaçla kendi mantıksal sınırınızı koyun (yukarıdaki `deneme` gibi) ve `recursion_limit`'i makul bir değere indirin.

## 14.4 Paralel kollar

Bir seyahat planlayıcısı, hava durumunu, otelleri ve etkinlikleri araştırmalı. Bu üç iş birbirinden bağımsız; birinin sonucu diğerini etkilemiyor. Onları sırayla yapmak yerine aynı anda yapalım:

<<<kod: bolum14/paralel_dallar.py>>>

<<<cikti: bolum14/paralel_dallar.py>>>

Her kol yarım saniye sürüyor, ama toplam süre bir buçuk değil yarım saniye. İki yapı taşı kullandık:

- **Dağılma** (fan-out): `START`'tan üç ayrı kenar çıkardık. LangGraph bu üç düğümü aynı süper adımda (13. bölüm), paralel olarak çalıştırdı. Bu bir düğümden de yapılabilir: Bir düğümden birden fazla kenar çıkarsa, gösterdikleri düğümler birlikte çalışır.
- **Birleşme** (fan-in): `add_edge(["hava_durumu", "oteller", "etkinlikler"], "plani_yaz")`. İlk argümanın bir **liste** olduğuna dikkat edin. Bu yazım, "`plani_yaz` düğümü, listedeki düğümlerin **hepsi** bittiğinde çalışsın" demektir.

Üç kol da aynı `bilgiler` alanına yazdığı için alanın bir reducer'ı (`operator.add`) var. 13. bölümde gördüğünüz gibi, reducer olmasaydı LangGraph hata verirdi. Paralel kolların sonuçları reducer'a hangi sırayla ulaşacağına güvenmemek için de `plani_yaz` içinde listeyi sıraladık.

> **Not:** Örnekteki düğümler senkron (`time.sleep`) olmasına rağmen paralel çalıştı; LangGraph senkron düğümleri ayrı iş parçacıklarında yürütür. Gerçek ağ çağrıları yapan düğümleri ise 12. bölümde gördüğünüz gibi asenkron yazıp grafı `ainvoke` ile çalıştırmak daha verimlidir.

### Birleşme tuzağı

Kollar farklı uzunluktaysa birleşmeyi doğru yazmak önemlidir. Bir kolun tek, diğerinin iki düğümden oluştuğu bir grafta iki yazımı karşılaştıralım:

<<<kod: bolum14/birlesme_tuzagi.py>>>

<<<cikti: bolum14/birlesme_tuzagi.py>>>

**Ayrı kenarlarla** (`add_edge("kisa_kol", "birlestir")` ve `add_edge("uzun_kol_2", "birlestir")`), `birlestir` düğümü **iki kez** çalıştı: Önce kısa kol bittiğinde (uzun kol henüz yarıdayken), sonra uzun kol bittiğinde. Çünkü ayrı kenarlar "bu düğümlerden **herhangi biri** bittiğinde çalış" anlamına gelir. **Liste ile** yazıldığında ise `birlestir`, iki kolun da bitmesini bekleyip bir kez çalıştı.

Bir birleştirme düğümünün bütün kolların sonucunu görmesi gerekiyorsa her zaman liste yazımını kullanın. (Bir diğer yol, düğümü `add_node(birlestir, defer=True)` ile eklemektir; `defer`, düğümün çalışmasını bekleyen bütün diğer işler bitene kadar erteler.)

## 14.5 `Command`: Güncelle ve yönlendir

Şimdiye kadar iki ayrı mekanizma kullandık: Düğümler durumu güncelledi, yönlendirme fonksiyonları yön seçti. Bazen bu ikisini aynı yerde yapmak daha doğaldır. Bir ödeme kontrolü düşünün: Bakiye yetersizse hem bir açıklama yazmak hem de "reddet" yoluna gitmek istersiniz. **`Command`** (komut) bunu sağlar:

<<<kod: bolum14/command_ornegi.py>>>

<<<cikti: bolum14/command_ornegi.py>>>

`odeme_kontrol` düğümü bir sözlük yerine bir `Command` nesnesi döndürüyor:

- **`update`**: Duruma uygulanacak güncelleme (bir düğümün normalde döndürdüğü sözlük).
- **`goto`**: Bir sonraki düğümün adı.

Grafa `odeme_kontrol`'den çıkan hiçbir kenar eklemediğimize dikkat edin; yönü `Command` belirliyor. Dönüş tipindeki `Command[Literal["odemeyi_al", "reddet"]]`, koşullu kenarlardaki `Literal` ile aynı işi görür: LangGraph'a olası hedefleri bildirir. Çıktının son satırında kesikli kenarların doğru çizildiğini görüyorsunuz.

Ne zaman koşullu kenar, ne zaman `Command`? Basit bir kural: Yön kararı, düğümün yaptığı işin doğal bir parçasıysa ve düğüm aynı anda bir şeyler de yazıyorsa `Command` daha okunaklıdır. Yönlendirme, düğümlerden bağımsız bir karar mantığıysa (ve onu ayrıca test etmek istiyorsanız) koşullu kenar daha temizdir. `Command` ile 17. bölümde bir kez daha karşılaşacağız: Duraklatılmış bir grafı bir insanın kararıyla sürdürmek için.

## 14.6 Büyük resim: Ajanın iskeleti

Bu bölümde öğrendiklerinizi bir araya getirin: Bir düğüm modeli çağırıyor, bir koşullu kenar modelin yanıtına bakıp "araç mı istedi, yoksa cevap mı verdi?" diye karar veriyor; araç istediyse bir başka düğüm aracı çalıştırıyor ve bir kenar tekrar modele dönüyor. Model cevap verdiğinde döngü `END` ile bitiyor.

```text
START → model ─┬─(araç istedi)→ araçlar ─┐
         ↑     └─(cevap verdi)→ END      │
         └───────────────────────────────┘
```

Bu, 11. bölümde tarif ettiğimiz ajan döngüsünün ta kendisi. Bir sonraki bölümde bu iskelete gerçek araçlar takacağız.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Grafın çizimi koşullu kenarın hedeflerini göstermiyor | Yönlendirme fonksiyonunun dönüş tipi belirtilmemiş | Dönüş tipini `Literal[...]` ile yazın (ya da bir yol sözlüğü verin) |
| `GraphRecursionError: Recursion limit of N reached` | Döngünün çıkış koşulu hiç sağlanmıyor | Çıkış koşulunu kontrol edin; durumda bir sayaçla mantıksal sınır koyun |
| Model çağıran döngü beklenenden çok uzun sürüyor ve pahalıya patlıyor | Varsayılan `recursion_limit` çok yüksek, mantıksal sınır yok | `{"recursion_limit": 25}` gibi bir değer verin; deneme sayacı ekleyin |
| Birleştirme düğümü birden fazla kez çalışıyor | Kollar ayrı `add_edge` çağrılarıyla bağlanmış | `add_edge(["kol1", "kol2"], "birlestir")` liste yazımı |
| `InvalidUpdateError` paralel kollarda | Kollar reducer'sız bir alana aynı adımda yazıyor | Alana reducer ekleyin |
| `Command` döndüren düğümden sonra graf beklenmedik bir yere gidiyor | Düğümden çıkan ayrıca bir normal kenar da var | `Command` kullanan düğüme ayrıca kenar eklemeyin |

## Özet

- **Koşullu kenar**, bir yönlendirme fonksiyonunun durumu okuyup bir sonraki düğümün adını (ya da `END`) döndürmesiyle çalışır: `add_conditional_edges(kaynak, fonksiyon)`. Dönüş tipini `Literal` ile yazmak, LangGraph'ın olası hedefleri bilmesini sağlar.
- **Yönlendirme** kalıbında karar bir modele bırakılabilir; yapılandırılmış çıktı, kararın her zaman geçerli olmasını sağlar. Belirsiz kararlar çoğu zaman belirsiz talimatlardan kaynaklanır.
- Koşullu bir kenar daha önceki bir düğüme dönerse **döngü** oluşur. **Değerlendirici-iyileştirici** kalıbı, üretimi geri bildirimle tekrarlar. Her döngünün mantıksal bir çıkışı olmalıdır; `recursion_limit` son güvenlik ağıdır (varsayılanı çok yüksektir).
- Bir düğümden birden fazla kenar çıkarsa hedefler **paralel** çalışır (dağılma). `add_edge([...], hedef)` liste yazımı, hedefin bütün kolları beklemesini sağlar (birleşme). Aynı alana yazan paralel kollar reducer gerektirir.
- **`Command(update=..., goto=...)`**, bir düğümün durumu güncellemesini ve yönü seçmesini tek adımda yapar.
- Model düğümü + koşullu kenar + araç düğümü + geri dönen kenar = **ajan döngüsü**.

## Alıştırmalar

1. **Sayı tahmin oyunu.** 3. bölümdeki tahmin oyununu bir LangGraph döngüsü olarak yeniden yazın. Durumda gizli sayı, son tahmin, ipucu ve deneme sayısı olsun. `tahmin_et` düğümü, ikili arama mantığıyla (alt ve üst sınırın ortası) bir tahmin üretsin; `degerlendir` düğümü "büyük", "küçük" ya da "doğru" ipucu versin; bir yönlendirme fonksiyonu doğru tahminde ya da 10 denemede `END`'e gitsin. Gizli sayı 37 iken kaç denemede bulunduğunu yazdırın.
2. **Dil algılayıcı.** Gelen bir metnin dilini bir modelle (yapılandırılmış çıktı) `"türkçe"`, `"ingilizce"` ya da `"diğer"` olarak sınıflandıran ve buna göre üç farklı düğüme yönlendiren bir graf kurun: Türkçe metinler olduğu gibi özetlensin, İngilizce metinler önce Türkçeye çevrilsin sonra özetlensin, diğer diller için "desteklenmeyen dil" yanıtı verilsin. (İpucu: İngilizce yolunda `cevir` düğümünden `ozetle` düğümüne normal bir kenar gider.)
3. **Paralel değerlendirme.** Bir ürün açıklaması metnini aynı anda üç farklı açıdan değerlendiren bir graf kurun: `dilbilgisi`, `ton` ve `uzunluk` düğümleri paralel çalışsın. İlk ikisi modeli kullanarak 1–10 arası bir puan ve kısa bir yorum versin (yapılandırılmış çıktı), `uzunluk` ise kodla kelime sayısını değerlendirsin. Bir `rapor` düğümü üç değerlendirmeyi birleştirsin. Değerlendirmeleri bir sözlük reducer'ıyla toplayın.
4. **`Command` ile onay akışı.** Bir izin talebi grafı kurun: `kontrol` düğümü talep edilen gün sayısına bakarak `Command` ile yön seçsin: 0 veya daha az gün geçersizdir (`reddet`, gerekçeyle), 3 güne kadar otomatik onaylanır (`onayla`), daha fazlası yönetici onayına gider (`yoneticiye_gonder`). Her yol durumda bir `sonuc` alanı yazsın. Grafın Mermaid çiziminde kesikli kenarları kontrol edin.

Çözümler: `kod/cozumler/bolum14.py`
