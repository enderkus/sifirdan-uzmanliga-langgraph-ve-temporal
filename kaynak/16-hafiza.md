# Bölüm 16: Hafıza

Bir doktora her gittiğinizde, doktorun sizi ilk kez görüyormuş gibi davrandığını düşünün. Her seferinde adınızı, yaşınızı, alerjilerinizi, geçen ay yazılan ilacı baştan anlatmak zorundasınız. Gerçek bir muayenehanede böyle olmaz: Bir **hasta dosyanız** vardır. Doktor dosyayı açar, son ziyaretten bu yana neler olduğunu okur ve kaldığınız yerden devam eder. Dosyada yalnızca son durum değil, her ziyaretin kaydı da vardır; gerekirse doktor aylar önceki bir muayeneye dönüp bakabilir.

11\. bölümde dil modellerinin hafızasız olduğunu, 13. bölümde ise sohbet geçmişini her seferinde elle taşımamız gerektiğini görmüştük. Bu bölümde graflarımıza bir hasta dosyası vereceğiz. Şunları öğreneceksiniz:

- **Checkpointer** ve **thread** ile bir grafın durumunu çalıştırmalar arasında saklamak
- Durumu ve geçmişini incelemek
- **Zaman yolculuğu**: geçmiş bir noktaya dönüp yeniden oynatmak ya da farklı bir yoldan devam etmek
- Hafızayı bir veritabanında kalıcı hâle getirmek
- Bir hatadan sonra kalınan yerden devam etmek
- Uzayan konuşmaları kırpmak ve özetlemek
- **Store** ile konuşmalar arasında süren uzun süreli hafıza

## 16.1 Checkpointer ve thread

LangGraph'ta hafızayı sağlayan bileşene **checkpointer** (kontrol noktası kaydedici) denir. Grafı bir checkpointer ile derlediğinizde LangGraph her süper adımın sonunda durumun bir kopyasını, yani bir **kontrol noktasını** (checkpoint) kaydeder. Kontrol noktaları **thread** (iş parçacığı) adı verilen ayrı kayıtlar altında tutulur. Bir thread, tek bir konuşmanın ya da tek bir işin hasta dosyasıdır.

> **Terim notu:** LangGraph'taki "thread" ile 10. bölümde `asyncio.to_thread` ile karşılaştığımız işletim sistemi iş parçacığı (thread) farklı şeylerdir. LangGraph'ta thread, bir konuşmanın kimliğidir. Karışıklığı önlemek için bu bölümde çoğunlukla İngilizce "thread" kelimesini kullanacağım.

<<<kod: bolum16/hafizali_sohbet.py>>>

<<<cikti: bolum16/hafizali_sohbet.py>>>

13\. bölümdeki sohbet grafıyla karşılaştırın; yalnızca iki şey değişti:

1. **`compile(checkpointer=InMemorySaver())`**: Grafı bir checkpointer ile derledik. `InMemorySaver`, kontrol noktalarını bilgisayarın belleğinde tutar; program kapanınca kaybolurlar. Geliştirme ve test için idealdir.
2. **`{"configurable": {"thread_id": "elif-1"}}`**: Her `invoke` çağrısına, hangi thread'in kullanılacağını söyleyen bir yapılandırma verdik.

Ve en önemlisi: **Her çağrıda yalnızca yeni mesajı gönderdik.** Geçmişi elle taşımadık. LangGraph, `elif-1` thread'inin son durumunu yükledi, yeni mesajı `add_messages` reducer'ıyla geçmişe ekledi ve grafı öyle çalıştırdı. Model kedinin adını, LangGraph geçmişi ona okuttuğu için bildi.

`can-1` thread'i ise boş bir dosyayla başladı; aynı soru orada cevapsız kaldı. Thread'ler birbirinden tamamen yalıtılmıştır. Gerçek bir uygulamada her kullanıcının her konuşmasına ayrı bir thread kimliği verirsiniz (ör. bir veritabanı kimliği ya da rastgele üretilmiş bir UUID).

## 16.2 Durumu ve geçmişini incelemek

Checkpointer'lı bir grafın durumuna her an bakabilirsiniz. Model çağrısı içermeyen basit bir grafla inceleyelim:

<<<kod: bolum16/durum_gecmisi.py>>>

<<<cikti: bolum16/durum_gecmisi.py>>>

**`get_state(yapilandirma)`**, thread'in son kontrol noktasını bir `StateSnapshot` (durum fotoğrafı) nesnesi olarak döndürür. En kullanışlı alanları:

- **`values`**: O andaki durum.
- **`next`**: Sırada çalışmayı bekleyen düğümler. Graf bittiyse boş bir demettir. Bir graf yarıda kaldığında (bir hata ya da bir sonraki bölümde göreceğimiz bir duraklatma yüzünden) nerede kaldığını buradan anlarsınız.
- **`metadata`**: Adım numarası, kontrol noktasının kaynağı gibi ek bilgiler.
- **`config`**: Bu kontrol noktasını gösteren yapılandırma. İçinde `thread_id`'nin yanında bir `checkpoint_id` de bulunur.

**`get_state_history(yapilandirma)`** ise thread'in bütün kontrol noktalarını, en yeniden en eskiye doğru verir. Listeyi aşağıdan yukarıya okuyun: Adım -1'de graf girdiyi aldı (`kaynak=input`), adım 0'da `bir_ekle` çalışmaya hazırdı, adım 1'de `ikiyle_carp`, adım 2'de graf bitti. Her adımda durumun ne olduğunu ve sırada ne beklediğini görebiliyoruz. Bu, hata ayıklamak için bir hazinedir: Bir ajan beklenmedik bir şey yaptığında, adım adım geriye giderek nerede yanlış bir karar verdiğini bulabilirsiniz.

## 16.3 Zaman yolculuğu

Kontrol noktaları yalnızca geçmişe bakmak için değildir; geçmişe **dönmek** için de kullanılabilir. LangGraph buna **zaman yolculuğu** (time travel) der:

<<<kod: bolum16/zaman_yolculugu.py>>>

<<<cikti: bolum16/zaman_yolculugu.py>>>

Üç işlem yaptık:

1. **Geri dönmek.** Geçmişte, menü seçildikten hemen sonraki kontrol noktasını bulduk: Durumda yalnızca `yemek` var ve sırada `liste_cikar` bekliyor.
2. **Yeniden oynatmak** (replay). `graf.invoke(None, secim_sonrasi.config)`: Girdi olarak `None` verip bir kontrol noktasının yapılandırmasını gösterdiğimizde LangGraph, o noktadan itibaren grafı yeniden çalıştırır. Aynı yemekle aynı sonucu aldık.
3. **Çatallanmak** (fork). `graf.update_state(secim_sonrasi.config, {"yemek": "mercimek çorbası"})`: Geçmişteki o kontrol noktasının üzerine, durumu değiştiren **yeni** bir kontrol noktası ekler ve onun yapılandırmasını döndürür. Bu yeni noktadan devam ettiğimizde graf farklı bir yoldan ilerledi: Başka bir malzeme listesi ve başka bir maliyet.

Çatallanmanın geçmişi silmediğine dikkat edin. Toplam kontrol noktası sayısı 11'e çıktı; ilk çalıştırma, yeniden oynatma ve çatal, aynı thread'in geçmişinde yan yana duruyor. Thread'in "şu anki" durumu ise en son oluşturulan, yani çatallanmış daldır.

Zaman yolculuğunun pratik kullanımları çoktur: Bir ajanın yanlış bir karar verdiği noktaya dönüp durumu düzelterek devam etmek, "model burada farklı bir araç seçseydi ne olurdu?" sorusunu denemek, ya da bir kullanıcının "son mesajımı düzenle" isteğini karşılamak.

## 16.4 Kalıcı hafıza

`InMemorySaver` program kapanınca her şeyi unutur. Gerçek uygulamalarda kontrol noktalarının bir veritabanında saklanması gerekir. LangGraph'ın SQLite, PostgreSQL gibi veritabanları için checkpointer'ları vardır. SQLite, tek bir dosyada çalışan, kurulum gerektirmeyen bir veritabanıdır ve öğrenmek için mükemmeldir:

<<<kod: bolum16/kalici_hafiza.py>>>

<<<cikti: bolum16/kalici_hafiza.py>>>

`SqliteSaver.from_conn_string("hafiza.sqlite")` bir **bağlam yöneticisidir** (9. bölüm): `with` bloğuna girerken veritabanı bağlantısını açar, çıkarken kapatır. İkinci oturumda yepyeni bir bağlantı ve yepyeni bir graf nesnesi oluşturduk; tıpkı programı kapatıp yeniden açmışız gibi. Yine de graf, ziyaretçinin daha önce iki kez geldiğini hatırladı; çünkü durum `hafiza.sqlite` dosyasındaydı.

Bu checkpointer ayrı bir pakettedir (`langgraph-checkpoint-sqlite`); kendi projenizde `uv add langgraph-checkpoint-sqlite` ile eklersiniz. Asenkron graflar için aynı paketteki `AsyncSqliteSaver` kullanılır. Birden fazla sunucunun aynı anda eriştiği üretim ortamlarında ise genellikle PostgreSQL checkpointer'ı (`langgraph-checkpoint-postgres`) tercih edilir. Hangisini kullanırsanız kullanın, graf kodunuz değişmez; yalnızca `compile`'a verdiğiniz checkpointer değişir.

## 16.5 Hatadan sonra devam etmek

Kontrol noktalarının bir başka değerli yan etkisi daha var: Bir graf yarıda bir hatayla durursa, son başarılı adıma kadar yapılan iş kaybolmaz.

<<<kod: bolum16/hatadan_devam.py>>>

<<<cikti: bolum16/hatadan_devam.py>>>

`rapor_gonder` ilk denemede bir bağlantı hatası verdi ve graf durdu. `get_state` bize grafın `rapor_gonder`'de kaldığını söyledi. Aynı thread ile `invoke(None, ...)` çağırdığımızda graf **kaldığı yerden** devam etti: `veri_topla` tekrar çalışmadı (sonucu kontrol noktasında kayıtlıydı), yalnızca başarısız olan `rapor_gonder` yeniden denendi ve ardından `arsivle` çalıştı.

Bu, uzun süren ve pahalı adımlar içeren ajanlar için çok önemlidir. Beş dakikalık bir araştırmanın son adımında bir ağ hatası olduğunda her şeyi baştan yapmak istemezsiniz.

Ama bir şeye dikkat edin: Hatayı **biz** yakaladık ve grafı **biz** yeniden başlattık. Peki program o sırada tamamen çökseydi? Ya da sunucu yeniden başlatılsaydı? Birinin, yarıda kalan bütün thread'leri bulup onları devam ettirmesi gerekirdi. Hata geçici miydi, kaç kez yeniden denenmeli, denemeler arasında ne kadar beklenmeli? Bu soruların cevabı LangGraph'ın değil, kitabın Üçüncü Kısmı'nda tanışacağımız **Temporal**'ın uzmanlık alanı. Checkpointer'ın sağladığı "kaldığı yerden devam edebilme" yeteneği ile Temporal'ın "devam ettirmeyi garanti etme" yeteneği, Dördüncü Kısım'da bir araya gelecek.

## 16.6 Uzayan konuşmalar

Hafızalı bir sohbet büyüdükçe her model çağrısına giden mesaj sayısı da büyür. Bu hem maliyeti artırır hem de sonunda bağlam penceresini doldurur. Ayrıca çok uzun bağlamlarda modelin dikkati dağılabilir. İki temel çözüm vardır: kırpmak ve özetlemek.

### Kırpmak

<<<kod: bolum16/mesaj_kirpma.py>>>

<<<cikti: bolum16/mesaj_kirpma.py>>>

**Yöntem 1**, LangChain'in `trim_messages` fonksiyonuyla mesajları **modele göndermeden hemen önce** kırpar; durumdaki geçmiş olduğu gibi kalır. `max_tokens` sınırı, `token_counter` ise mesajların nasıl sayılacağını belirler. Örnekte her mesajı bir birim saydık (`len`); gerçek kullanımda `langchain_core.messages.utils` içindeki `count_tokens_approximately` gibi, token sayısını tahmin eden bir sayıcı verirsiniz. `start_on="human"` önemli bir ayrıntıdır: Kırpılmış geçmişin bir asistan mesajıyla ya da sonucu olmayan bir araç çağrısıyla başlamasını engeller.

**Yöntem 2**, 13. bölümde tanıştığımız `RemoveMessage` ile eski mesajları **durumdan siler**. `temizle` düğümü her turda son dört mesaj dışındakileri siliyor; tur 3'ten itibaren `mesaj 1`'in kaybolduğunu görüyorsunuz. Bu yöntem kalıcıdır: Silinen mesajlar bir daha geri gelmez (tabii zaman yolculuğuyla eski kontrol noktalarına dönmezseniz).

### Özetlemek

Kırpmanın bedeli, eski bilgilerin tamamen kaybolmasıdır. Kullanıcı konuşmanın başında adını söylediyse ve o mesaj kırpıldıysa, model artık adını bilmez. Daha akıllıca bir yol, eski mesajları silmeden önce onları bir **özete** dönüştürmektir:

<<<kod: bolum16/ozetleme.py>>>

<<<cikti: bolum16/ozetleme.py>>>

Graf şöyle çalışıyor: Mesaj sayısı eşiği aştığında koşullu kenar `ozetle` düğümüne gidiyor. Bu düğüm, modelden konuşmanın bir özetini istiyor, özeti durumdaki `ozet` alanına yazıyor ve son iki mesaj dışındaki bütün mesajları siliyor. `sohbet_et` düğümü ise her çağrıda (varsa) özeti sistem mesajına ekliyor.

Çıktıdaki parantez içi notları izleyin: Dördüncü turda mesaj sayısı eşiği geçti, eski mesajlar özetlenip silindi ve durumda yalnızca 2 mesaj kaldı. Son soruda model, adın ve bütçenin geçtiği mesajlar çoktan silinmiş olmasına rağmen ikisini de hatırladı; çünkü özette yer alıyorlardı.

İki yaklaşımın arasında bir yerde durmak da mümkündür: Son birkaç mesajı olduğu gibi tutup daha eskilerini özetlemek. Özetin kendisi de zamanla güncellenir; `ozetle` düğümünün önceki özeti yeni özete dahil ettiğine dikkat edin.

> **Not:** `add_conditional_edges`'e üçüncü argüman olarak bir liste (`["ozetle", END]`) verdik. Bu, yönlendirme fonksiyonunun dönüş tipini `Literal` ile yazmanın bir alternatifidir: LangGraph'a olası hedefleri bildirir.

## 16.7 Uzun süreli hafıza: Store

Checkpointer'lar **thread'e bağlı** hafızadır: Bir konuşmanın içinde olup biteni hatırlar. Ama bazı bilgiler bütün konuşmalarda geçerlidir. Kullanıcı pazartesi günü vejetaryen olduğunu söylediyse, cuma günü başlattığı yeni bir konuşmada bunu tekrar söylemek zorunda kalmamalı. Hasta dosyası benzetmemizde bu, her ziyaretin notlarından ayrı tutulan "kronik hastalıklar ve alerjiler" sayfasıdır.

LangGraph bunun için **Store** (depo) adlı ikinci bir hafıza türü sunar. Store, thread'lerden bağımsız bir anahtar-değer deposudur; bilgiler **ad alanları** (namespace) altında düzenlenir:

<<<kod: bolum16/uzun_sureli_hafiza.py>>>

<<<cikti: bolum16/uzun_sureli_hafiza.py>>>

Bu örnekte üç yeni kavram var.

**Store.** `InMemoryStore()` ile bir depo oluşturup grafı `compile(..., store=depo)` ile derledik. Depoya `put(ad_alani, anahtar, deger)` ile yazılır, `search(ad_alani)` ile o ad alanındaki bütün öğeler, `get(ad_alani, anahtar)` ile tek bir öğe okunur. Ad alanı bir demettir; burada `("kullanicilar", "kullanici-7")` kullandık, böylece her kullanıcının bilgileri kendi "klasöründe" duruyor.

**Çalışma bağlamı** (runtime context). Bir düğüm, hangi kullanıcı için çalıştığını nereden bilecek? Kullanıcı kimliği durumun bir parçası değil; çalıştırmaya özel bir bilgi. Bunun için grafa bir **bağlam şeması** verdik (`context_schema=Baglam`) ve her `invoke` çağrısında `context=baglam` ile bu bilgiyi geçtik. Bağlam, veritabanı bağlantısı, kullanıcı kimliği, dil tercihi gibi çalıştırma boyunca değişmeyen bilgiler için idealdir.

**`Runtime` parametresi.** Düğüm fonksiyonlarına ikinci bir parametre olarak `runtime: Runtime[Baglam]` ekledik. LangGraph bu parametreyi görünce düğüme bir `Runtime` nesnesi verir. `runtime.context` çalıştırma bağlamına, `runtime.store` ise depoya erişim sağlar.

Graf iki düğümden oluşuyor: `hatirla_ve_cevapla` depodaki bilgileri okuyup sistem mesajına ekliyor ve modeli çağırıyor; `ogren` ise kullanıcının son mesajından kalıcı bilgileri yapılandırılmış çıktıyla çıkarıp depoya yazıyor. Pazartesi konuşmasından sonra depoda iki bilgi vardı. Cuma günü **yepyeni bir thread** başlattık; konuşmada yalnızca iki mesaj vardı, ama model kullanıcının vejetaryen olduğunu ve nerede yaşadığını biliyordu.

`InMemoryStore` da `InMemorySaver` gibi geçicidir; üretimde PostgreSQL tabanlı bir store kullanılır. Store'lar anlamsal arama da destekleyebilir: Bilgileri anlamlarına göre arayıp ("yemek tercihleri" sorgusuyla "vejetaryen" bilgisini bulmak gibi) yalnızca ilgili olanları modele vermek. Bu, bilgi sayısı büyüdüğünde önem kazanır.

### Hangi hafıza, ne zaman?

| | Checkpointer | Store |
|---|---|---|
| Kapsam | Tek bir thread (konuşma) | Bütün thread'ler |
| Ne saklar? | Grafın tam durumu, her adımda | Sizin seçtiğiniz bilgiler |
| Kim yazar? | LangGraph, otomatik olarak | Sizin kodunuz, açıkça |
| Tipik kullanım | Sohbet geçmişi, yarıda kalan işler, zaman yolculuğu | Kullanıcı tercihleri, öğrenilmiş bilgiler |

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id, ...` | Checkpointer'lı graf, `thread_id` verilmeden çalıştırılmış | `{"configurable": {"thread_id": "..."}}` yapılandırmasını verin |
| Graf önceki konuşmayı hatırlamıyor | Graf checkpointer olmadan derlenmiş ya da her çağrıda farklı `thread_id` kullanılmış | `compile(checkpointer=...)`; aynı konuşma için aynı `thread_id` |
| Mesajlar iki kez görünüyor | Checkpointer varken geçmiş elle de gönderilmiş | Checkpointer'lı grafa yalnızca yeni mesajları gönderin |
| Program yeniden başlayınca hafıza kayboluyor | `InMemorySaver` kullanılıyor | `SqliteSaver` ya da PostgreSQL checkpointer'ı |
| Kırpılmış geçmiş API hatasına yol açıyor | Kırpma, bir araç çağrısını sonucundan ayırmış ya da geçmiş bir asistan mesajıyla başlıyor | `trim_messages(..., start_on="human")`; araç çağrısı ve sonucunu birlikte tutun |
| Düğümde `runtime.context` `None` | `invoke`'a `context=` verilmemiş ya da grafa `context_schema` tanımlanmamış | `StateGraph(..., context_schema=...)` ve `invoke(..., context=...)` |

## Özet

- **Checkpointer**, grafın durumunu her süper adımın sonunda bir **kontrol noktası** olarak kaydeder. Kontrol noktaları **thread**'ler altında tutulur; her `invoke` çağrısına `{"configurable": {"thread_id": ...}}` verilir. Checkpointer'lı bir grafa yalnızca yeni girdiyi gönderirsiniz.
- `get_state` son durumu (`values`, `next`, `metadata`, `config`), `get_state_history` bütün kontrol noktalarını verir.
- **Zaman yolculuğu**: `invoke(None, kontrol_noktasi.config)` o noktadan yeniden oynatır; `update_state` geçmişteki bir noktanın üzerine değiştirilmiş bir kontrol noktası ekleyerek çatallanmayı sağlar. Geçmiş silinmez.
- `InMemorySaver` geçicidir; `SqliteSaver` ve PostgreSQL checkpointer'ı kalıcıdır. Graf kodu değişmez.
- Bir hata sonrası `invoke(None, yapilandirma)` grafı kaldığı yerden sürdürür; başarılı adımlar tekrarlanmaz. Bunu otomatik ve garantili hâle getirmek Temporal'ın işidir.
- Uzun konuşmalar `trim_messages` ile modele gönderilmeden kırpılabilir, `RemoveMessage` ile durumdan silinebilir ya da **özetlenebilir**.
- **Store**, thread'lerden bağımsız uzun süreli hafızadır: `put`, `get`, `search`, ad alanlarıyla. Düğümler `runtime: Runtime[Baglam]` parametresiyle depoya (`runtime.store`) ve çalıştırma bağlamına (`runtime.context`) erişir.

## Alıştırmalar

1. **Kalıcı yapılacaklar listesi.** Durumunda `gorevler: Annotated[list[str], operator.add]` bulunan bir graf kurun. Graf, girdideki `yeni_gorev` alanını listeye eklesin. `SqliteSaver` ile iki ayrı `with` bloğunda (iki "oturum") farklı görevler ekleyin; ikinci oturumun sonunda bütün görevlerin listede olduğunu gösterin. Ardından aynı veritabanında farklı bir `thread_id` ile ayrı bir liste tuttuğunuzu gösterin.
2. **Geri al düğmesi.** 16.2'deki gibi bir sayaç grafını checkpointer ile üç kez çalıştırın (her seferinde sayıyı artırsın). Sonra `get_state_history` ile bir önceki çalıştırmanın sonundaki kontrol noktasını bulun ve `update_state` ile o değere "geri alın". Durumun gerçekten geri alındığını gösterin.
3. **Kırpmalı sohbet.** Hafızalı bir sohbet grafında, model düğümünün içinde `trim_messages` kullanarak modele en fazla son 4 mesajı gönderin (durumu değiştirmeden). Konuşmanın başında adınızı söyleyip birkaç tur sonra sorun. Model adınızı hatırlıyor mu? Durumda kaç mesaj var? Bu sonucu, 16.6'daki özetleme yaklaşımıyla karşılaştırın.
4. **Tercih hafızası.** 16.7'deki örneği genişletin: Kullanıcı "Artık vejetaryen değilim" dediğinde ilgili bilginin depodan silinmesini sağlayın. İpucu: Bilgi çıkarma şemasına `silinecekler: list[str]` alanını ekleyin ve depodaki mevcut bilgileri modele gösterin; depodan silmek için `store.delete(ad_alani, anahtar)` kullanılır.

Çözümler: `kod/cozumler/bolum16.py`
