# Bölüm 13: Durum, Reducer'lar ve Mesajlar

Önceki bölümde durumun, graf boyunca elden ele dolaşan bir form olduğunu söyledik ve düğümlerin bu formu nasıl güncellediğine kısaca değindik: Düğümün döndürdüğü her anahtar, durumdaki aynı adlı alanın üzerine yazılıyordu. Bu kural çoğu zaman işimizi görür; ama her zaman değil. Bir sohbet geçmişini düşünün: Her yeni mesajın, geçmişin **üzerine yazılmasını** değil, geçmişe **eklenmesini** istersiniz.

Bu bölüm, LangGraph'ın kalbi olan durum yönetimini derinlemesine ele alıyor. Şunları öğreneceksiniz:

- **Reducer** nedir ve güncellemelerin duruma nasıl birleştirileceğini nasıl belirler?
- Kendi reducer'larınızı yazmak
- Paralel çalışan düğümler aynı alana yazdığında ne olur?
- Mesaj listeleri için özel reducer `add_messages` ve hazır `MessagesState`
- Dil modeliyle sohbet eden ilk grafınız
- Grafın dışarıya açılan girdi ve çıktısını iç durumundan ayırmak
- Pydantic ile doğrulanan durumlar ve mypy ile yakalanan yazım hataları

## 13.1 Reducer: Güncellemeleri birleştirme kuralı

**Reducer** (indirgeyici), bir alanın eski değerini ve düğümün döndürdüğü yeni değeri alıp, alanın **birleşik** yeni değerini üreten bir fonksiyondur. Bir alan için reducer belirtmezseniz LangGraph varsayılan kuralı uygular: Yeni değer eskisinin yerine geçer.

Bir alana reducer vermek için 8. bölümde tanıştığımız `Annotated` yazımını kullanırız. Hatırlarsanız orada bu yapının "minyatür" bir sürümünü kendimiz yazmıştık; şimdi gerçeğini görelim:

<<<kod: bolum13/reducer.py>>>

<<<cikti: bolum13/reducer.py>>>

İki alanın davranışını karşılaştırın:

- `son_adim` için reducer yok. Her düğüm kendi adını yazdı ve her yazım bir öncekini sildi. Sonunda yalnızca son düğümün yazdığı `"sun"` kaldı.
- `gunluk` alanı `Annotated[list[str], operator.add]` olarak tanımlandı. `operator.add`, `+` işlecinin fonksiyon hâlidir; iki liste için `eski + yeni` demektir. Böylece her düğümün döndürdüğü tek elemanlı liste, mevcut listenin sonuna eklendi. Başlangıç durumunda verdiğimiz `"sipariş alındı"` kaydı da korundu.

`Annotated`'ın ilk parçası alanın tipini (`list[str]`), ikinci parçası reducer'ı belirtir. Bir düğüm, reducer'lı bir alana yazarken **yalnızca yeni elemanları** döndürür; listenin tamamını değil. `pisir` düğümünün `{"gunluk": ["yemek pişirildi"]}` döndürdüğüne dikkat edin.

## 13.2 Kendi reducer'ınızı yazmak

Reducer, iki parametre alan herhangi bir fonksiyon olabilir: birincisi alanın mevcut değeri, ikincisi düğümün döndürdüğü değer. Fonksiyonun döndürdüğü şey, alanın yeni değeri olur:

<<<kod: bolum13/ozel_reducer.py>>>

<<<cikti: bolum13/ozel_reducer.py>>>

- `sozlukleri_birlestir`, iki sözlüğü `{**eski, **yeni}` ile birleştiriyor (4. bölüm). Yeni sözlükteki anahtarlar eklendi (`sehir`, `meslek`), ortak anahtarlar güncellendi (`yas` 34'ten 35'e), dokunulmayanlar korundu (`ad`). Bu reducer olmasaydı, `is_ogren` düğümü profili yalnızca `meslek` ve `yas`'tan ibaret bir sözlükle değiştirecek, ad ve şehir bilgisi kaybolacaktı.
- `benzersiz_ekle`, yeni elemanları yalnızca listede yoksa ekliyor. İki düğüm de "yüzme" döndürdü, ama listede bir kez var.

Reducer'lar, durum yönetimindeki karmaşıklığı düğümlerden alıp tek bir yere toplar. Düğümler "neyi öğrendiklerini" söyler; bu bilginin mevcut bilgiyle nasıl birleşeceğine reducer karar verir.

## 13.3 Paralel düğümler ve reducer'lar

Reducer'ların asıl vazgeçilmez olduğu yer, **paralel** çalışan düğümlerdir. Bir düğümden (ya da `START`'tan) birden fazla kenar çıkarsa, bu kenarların gösterdiği düğümler **aynı adımda**, birlikte çalışır. Peki ikisi de aynı alana yazarsa ne olur?

<<<kod: bolum13/paralel_yazim.py>>>

<<<cikti: bolum13/paralel_yazim.py>>>

Reducer olmadığında LangGraph bir `InvalidUpdateError` fırlattı: "`bulgular` anahtarı bir adımda yalnızca bir değer alabilir." Bu çok mantıklı bir hata. İki düğüm aynı anda aynı alana yazıyorsa hangisinin kazanacağı belirsizdir ve LangGraph sizin yerinize tahmin yürütmek yerine durmayı tercih eder. Reducer eklediğimizde ise iki güncelleme `operator.add` ile birleştirildi.

LangGraph, grafı **adımlar** hâlinde yürütür; resmî adı **süper adım** (superstep) olan bu birimlerin her birinde, çalışmaya hazır bütün düğümler birlikte çalışır, sonra hepsinin güncellemeleri duruma uygulanır, sonra bir sonraki adıma geçilir. Bu modelin adı, Google'ın büyük graf işleme sistemi **Pregel**'den gelir; hata mesajlarında ve belgelerde bu adı görürseniz şaşırmayın. Paralel düğümlerle 14. ve 19. bölümlerde çok daha fazla çalışacağız.

## 13.4 Mesajlar ve `add_messages`

Sohbet uygulamalarında durumun en önemli alanı mesaj listesidir. Bu liste için `operator.add` yeterli olmaz, çünkü mesajlarla ilgili üç farklı işleme ihtiyaç duyarız: eklemek, bir mesajı düzeltmek ve bir mesajı silmek. LangGraph bunun için özel bir reducer sunar: **`add_messages`**. Bir reducer sıradan bir fonksiyon olduğu için onu doğrudan çağırıp nasıl davrandığını görebiliriz:

<<<kod: bolum13/mesaj_reducer.py>>>

<<<cikti: bolum13/mesaj_reducer.py>>>

`add_messages`'ın kuralları mesaj **kimliklerine** (id) dayanır:

1. **Ekleme:** Kimliği listede olmayan mesajlar sona eklenir.
2. **Güncelleme:** Kimliği listede zaten olan bir mesaj, eskisinin **yerine geçer**. Bu, bir mesajı sonradan düzeltmenizi ya da zenginleştirmenizi sağlar.
3. **Silme:** `RemoveMessage(id=...)`, o kimlikli mesajı listeden çıkarır. Uzun sohbetlerde eski mesajları temizlemek için kullanacağız (16. bölüm).
4. **Dönüştürme:** `("user", "...")` gibi demetler ya da `{"role": ..., "content": ...}` gibi sözlükler otomatik olarak mesaj nesnelerine çevrilir; kimliği olmayan mesajlara benzersiz bir kimlik verilir.

## 13.5 `MessagesState` ve ilk sohbet grafı

Mesaj listesi o kadar yaygındır ki LangGraph bunun için hazır bir durum sınıfı sunar: **`MessagesState`**. Tanımı tek satırdır:

```python
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
```

Şimdi bu durumu kullanarak Claude ile sohbet eden bir graf kuralım:

<<<kod: bolum13/sohbet_grafi.py>>>

<<<cikti: bolum13/sohbet_grafi.py>>>

Grafın tek düğümü `sohbet_et`, durumdaki mesajların başına sistem mesajını ekleyip modeli çağırıyor ve modelin yanıtını `{"messages": [yanit]}` olarak döndürüyor. `add_messages` reducer'ı bu yanıtı geçmişin sonuna ekliyor. Böylece her çalıştırmanın sonunda durum, sohbetin tamamını içeriyor.

Birkaç ayrıntıya dikkat edin:

- **Sistem mesajını durumda saklamadık.** Her model çağrısında başa ekliyoruz. Bu, talimatı istediğimiz zaman değiştirebilmemizi sağlar ve durumu yalnızca gerçek konuşmayla sınırlı tutar. (İsterseniz durumda da saklayabilirsiniz; iki yaklaşım da yaygındır.)
- **İkinci tur için geçmişi elle taşıdık.** `durum["messages"] + [HumanMessage(...)]` ile önceki mesajları yeni soruyla birlikte gönderdik. 11. bölümdeki "model hafızasızdır" ilkesi hâlâ geçerli; değişen tek şey, geçmişin artık grafın durumunda tutulması. 16. bölümde LangGraph'ın **checkpointer** özelliğiyle bu elle taşıma işinden de kurtulacağız: Graf, her konuşmanın durumunu kendisi saklayacak ve siz yalnızca yeni mesajı göndereceksiniz.

`MessagesState`'e kendi alanlarınızı eklemek için ondan kalıtım almanız yeterli (7. bölüm):

```python
class Durum(MessagesState):
    kullanici_adi: str
    konu: str
```

Bu `Durum`, `messages` alanını (reducer'ıyla birlikte) miras alır ve iki yeni alan ekler.

## 13.6 Girdi ve çıktı şemaları

Graflar büyüdükçe durum, yalnızca grafın içinde anlamlı olan ara alanlarla dolar: arama sonuçları, ara hesaplamalar, denetim bayrakları... Grafı kullanan kişinin bunları bilmesi gerekmez. LangGraph, grafın **dışarıya açılan** girdi ve çıktı şemalarını iç durumundan ayırmanıza izin verir:

<<<kod: bolum13/sema_ayirma.py>>>

<<<cikti: bolum13/sema_ayirma.py>>>

`StateGraph(IcDurum, input_schema=Girdi, output_schema=Cikti)` ile grafa üç şema verdik:

- **`IcDurum`** grafın içinde kullanılan tam durum: dört alan.
- **`input_schema=Girdi`** grafın dışarıdan kabul ettiği alanları belirler: yalnızca `soru`.
- **`output_schema=Cikti`** grafın dışarıya döndürdüğü alanları belirler: yalnızca `cevap`. `invoke` sonucunda `anahtar_kelimeler` ve `belgeler` alanlarının görünmediğine dikkat edin.

Bu ayrım, grafınızı bir **arayüz** gibi düşünmenizi sağlar: Kullanıcılar ne vereceklerini ve ne alacaklarını bilir; içerideki ayrıntıları değiştirmekte özgürsünüz. Ayrıca `kelimelere_ayir` düğümünün parametre tipinin `Girdi` olduğuna dikkat edin: Bir düğüm, durumun yalnızca ihtiyaç duyduğu kısmını tanımlayan bir tiple de yazılabilir.

> **Not:** Örnekteki "belge bulma" mantığı, gerçek uygulamalarda **RAG** (retrieval-augmented generation, "getirme destekli üretim") denen tekniğin çok basit bir taklidi: Önce soruyla ilgili belgeler bulunur, sonra model bu belgelere dayanarak yanıt üretir. Gerçek bir RAG sisteminde anahtar kelime eşleştirme yerine anlamsal arama yapılır.

## 13.7 Pydantic ile durum

Durumu bir `TypedDict` yerine bir Pydantic modeliyle de tanımlayabilirsiniz. Bu durumda grafın girdisi, 8. bölümde öğrendiğiniz kurallarla **doğrulanır**:

<<<kod: bolum13/pydantic_durum.py>>>

<<<cikti: bolum13/pydantic_durum.py>>>

İki fark var: Düğümler durumu bir Pydantic nesnesi olarak alır, bu yüzden alanlara `state.urun` gibi nokta ile erişilir; ve `adet: int = Field(gt=0)` kuralını çiğneyen bir girdi, graf daha çalışmaya başlamadan bir `ValidationError` ile reddedilir.

Hangisini seçmeli? `TypedDict` daha hafif ve hızlıdır, LangGraph belgelerinin ve örneklerinin çoğu onu kullanır. Grafınızın girdisi dış dünyadan (bir web formundan, başka bir sistemden) geliyorsa ve doğrulanması gerekiyorsa Pydantic iyi bir seçimdir. Kitapta çoğunlukla `TypedDict` kullanacağız.

## 13.8 Yazım hatalarını mypy ile yakalamak

12\. bölümde, durumda tanımlı olmayan bir anahtar döndüren düğümün hatasının sessizce yok sayıldığını görmüştük. Bu hatayı program çalışmadan yakalamanın yolu, 8. bölümde öğrendiğiniz tip denetimidir. İki küçük değişiklik yeterli:

<<<kod: bolum13/tip_denetimi.py>>>

<<<cikti: bolum13/tip_denetimi.py>>>

Program yine çalıştı ve hatayı yine sessizce yuttu. Ama mypy ile denetlediğimizde:

```text
$ uv run mypy tip_denetimi.py
tip_denetimi.py:12: error: Extra key "sicakllik" for TypedDict "Durum"  [typeddict-unknown-key]
Found 1 error in 1 file (checked 1 source file)
```

Yaptığımız iki değişiklik şunlar:

1. **Düğümün dönüş tipini `-> dict` yerine `-> Durum` yazdık.** Böylece mypy, döndürülen sözlüğün `Durum`'a uyup uymadığını denetleyebiliyor.
2. **`Durum`'u `total=False` ile tanımladık.** Normalde bir `TypedDict`'in bütün alanları zorunludur; düğümler ise genellikle yalnızca birkaç alan döndürür. `total=False`, alanların hiçbirinin zorunlu olmadığını söyler; böylece mypy kısmi güncellemelere itiraz etmez, ama tanımsız bir anahtarı ya da yanlış tipte bir değeri hemen yakalar.

Büyük projelerde bu küçük disiplin, saatlerce sürebilecek hata aramalarını önler.

## 13.9 Bir kural: Durumu yerinde değiştirmeyin

Düğümlerin durumu güncellemesinin tek doğru yolu, değişiklikleri **döndürmektir**. Durum nesnesini düğümün içinde doğrudan değiştirmeyin:

```python
def kotu_dugum(state: Durum) -> dict:
    state["gunluk"].append("yeni kayıt")   # YAPMAYIN: durumu yerinde değiştiriyor
    return {}

def iyi_dugum(state: Durum) -> dict:
    return {"gunluk": ["yeni kayıt"]}      # değişikliği döndürün
```

İlk düğüm basit örneklerde "çalışıyor gibi" görünebilir, çünkü Python'da listeler değiştirilebilir nesnelerdir (4. bölüm). Ama LangGraph'ın durumu kaydetme, geçmişe dönme ve paralel düğümleri birleştirme gibi yetenekleri, değişikliklerin döndürülen güncellemeler üzerinden yapıldığını varsayar. Durumu yerinde değiştiren bir düğüm, bu yeteneklerle birlikte öngörülemeyen hatalara yol açar.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Liste her adımda sıfırlanıyor, yalnızca son eleman kalıyor | Alanın reducer'ı yok, her güncelleme üzerine yazıyor | `Annotated[list[...], operator.add]` |
| Liste iç içe geçiyor ya da elemanlar tekrar ediyor | Reducer'lı alana listenin tamamı döndürülmüş | Yalnızca yeni elemanları döndürün |
| `InvalidUpdateError: At key '...': Can receive only one value per step` | Paralel düğümler reducer'sız bir alana aynı adımda yazmış | Alana bir reducer ekleyin ya da düğümlerin farklı alanlara yazmasını sağlayın |
| Mesaj eklenmek yerine başka bir mesajın yerini alıyor | Yeni mesajın kimliği mevcut bir mesajla aynı | Kimlik vermeyin (otomatik verilir) ya da benzersiz kimlik kullanın |
| `ValidationError` graf çalışmadan önce | Pydantic durumunun kuralına uymayan bir girdi | Girdiyi düzeltin; kurallar beklendiği gibi çalışıyor |
| mypy, kısmi güncelleme döndüren düğümler için "Missing keys" diyor | Durum `TypedDict`'i `total=True` (varsayılan) | `class Durum(TypedDict, total=False)` |

## Özet

- **Reducer**, bir alanın eski değeriyle düğümün döndürdüğü yeni değeri birleştiren fonksiyondur. `Annotated[tip, reducer]` ile belirtilir. Reducer'sız alanlarda yeni değer eskisinin üzerine yazar.
- `operator.add` listeleri birleştirir; kendi reducer'larınızı `(eski, yeni) -> birleşik` imzalı fonksiyonlar olarak yazabilirsiniz.
- Paralel düğümler aynı adımda (**süper adım**) çalışır. Aynı alana yazıyorlarsa o alanın bir reducer'ı olmalıdır.
- **`add_messages`** mesajları kimliklerine göre ekler, günceller (`aynı id`) ve siler (`RemoveMessage`); demet ve sözlükleri mesaj nesnelerine çevirir. **`MessagesState`** bu reducer'lı `messages` alanını hazır sunar ve kalıtımla genişletilebilir.
- `input_schema` ve `output_schema`, grafın dışarıya açılan arayüzünü iç durumundan ayırır.
- Durum bir **Pydantic** modeliyle tanımlanırsa girdi doğrulanır ve alanlara nokta ile erişilir.
- `total=False` ve `-> Durum` dönüş tipiyle mypy, durumdaki yazım hatalarını program çalışmadan yakalar.
- Durumu yerinde değiştirmeyin; değişiklikleri döndürün.

## Alıştırmalar

1. **Puan tablosu.** Bir bilgi yarışmasını simüle eden bir graf kurun. Durumda `toplam_puan: Annotated[int, operator.add]` ve `cevaplar: Annotated[list[str], operator.add]` alanları olsun. Üç düğümün her biri bir soruyu "cevaplasın" (sabit bir cevap ve puan döndürsün). Grafın sonunda toplam puanı ve cevap listesini yazdırın.
2. **Kayan pencere.** Bir listeye yeni elemanları ekleyen ama listenin uzunluğunu en fazla 3 elemanda tutan (en eskileri atan) bir `son_uc` reducer'ı yazın. Beş düğümlü bir hatta her düğüm bir olay kaydı eklesin; sonunda yalnızca son üç kaydın kaldığını gösterin. Bu fikir, uzun sohbetlerde bağlam penceresini yönetmenin en basit yoludur.
3. **Konuya göre uzman.** `MessagesState`'ten türeyen ve `konu: str` alanı ekleyen bir durumla iki düğümlü bir sohbet grafı kurun. İlk düğüm, son kullanıcı mesajının konusunu yapılandırılmış çıktıyla `"teknoloji"`, `"sağlık"` ya da `"genel"` olarak sınıflandırsın. İkinci düğüm, konuya özel bir sistem mesajıyla (ör. "Sen deneyimli bir yazılım mühendisisin...") yanıt üretsin. Üç farklı konuda soru sorup sınıflandırmayı ve yanıtları yazdırın.
4. **Doğrulanan kayıt formu.** Pydantic ile tanımlanmış bir durum kullanan bir kayıt grafı kurun: `ad` (boş olamaz), `yas` (18 veya üstü) ve `eposta` (içinde `@` olmalı; bir `field_validator` yazın). Graf, geçerli bir kayıt için kişiye özel bir hoş geldin mesajı üretsin. Bir geçerli ve iki geçersiz girdiyle deneyin.

Çözümler: `kod/cozumler/bolum13.py`
