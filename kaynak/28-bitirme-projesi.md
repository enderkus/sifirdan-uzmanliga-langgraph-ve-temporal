# Bölüm 28: Bitirme Projesi: İade Talebi Asistanı

Bu bölümde yeni bir kavram öğrenmeyeceğiz. Kitap boyunca öğrendiklerinizi tek bir gerçekçi projede birleştireceğiz: Bir e-ticaret sitesine gelen müşteri mesajlarını okuyan, iade taleplerini şirket politikasına göre değerlendiren, gerektiğinde bir yetkilinin onayını bekleyen, parayı iade eden ve müşteriye cevap yazan bir asistan.

Proje küçük ama içi dolu. Şunları bir arada kullanacağız:

- Pydantic ile yapısal çıktı (8. ve 11. bölümler) ve istem enjeksiyonuna karşı önlemler (15. bölüm)
- Koşullu kenarlarla dallanan bir LangGraph grafı (12–14. bölümler)
- `interrupt` ile insan onayı (17. bölüm)
- Temporal'da activity'ler, yeniden denemeler, eşgüdüm (22–23. bölümler)
- Sorgular, doğrulayıcılı güncellemeler ve süre sınırlı beklemeler (24. bölüm)
- Workflow'ları listeleyen bir yönetim aracı
- Birim testleri, sahte düğümlerle workflow testleri, zaman atlama ve yeniden oynatma (20. ve 26. bölümler)
- Hepsini bağlayan `temporalio-langgraph` eklentisi (27. bölüm)

Bölümü okurken kodu da kendi bilgisayarınızda çalıştırmanızı öneririm. Sonra bir özellik ekleyip testleri yeniden çalıştırın; alıştırmalar bunun için birkaç öneri sunuyor.

## 28.1 Problem

Bir çevrimiçi mağazanın müşteri hizmetleri ekibi her gün yüzlerce mesaj alıyor. Bunların önemli bir kısmı iade talebi. Şirketin iade politikası şöyle:

1. Ürün teslim edildikten sonra **14 gün** içinde iade edilebilir.
2. **1.000 TL ve altındaki** iadeler otomatik olarak onaylanır.
3. Daha büyük tutarlarda bir **yetkili** onay vermelidir. Yetkili **48 saat** içinde karar vermezse talep uzman ekibe aktarılır.
4. İade dışındaki mesajlar (kargo soruları gibi) ilgili ekibe yönlendirilir.
5. Her müşteri, kararın gerekçesini açıklayan kısa bir e-posta alır.

Bu sürecin üretimde güvenilir biçimde çalışması için şunlar da gerekli:

- Aynı iade **asla iki kez** yapılmamalı, worker çökse ya da bir adım yeniden denense bile.
- Onay bekleyen bir talep, sunucular yeniden başlasa da günlerce **unutulmadan** beklemeli.
- Bir müşteri, mesajına yazdığı bir cümleyle sistemi kandırıp **başkasının siparişini** iade ettirememeli.
- Süreç **test edilebilir** olmalı: 48 saatlik bekleme dâhil.

## 28.2 Mimari: Kim neye karar verir?

Projenin en önemli tasarım kararı, işlerin kime verileceğidir. Dört aktörümüz var:

| Aktör | Yaptığı iş | Neden o? |
|---|---|---|
| **Dil modeli** | Serbest metni anlamak (talebin türü, sipariş numarası, özet) ve müşteriye cevap yazmak | Dil işleri; kurallarla yapılması çok zor |
| **Kod** (politika) | İade kararı: süre, tutar sınırı, sipariş kime ait | Para ile ilgili kararlar her seferinde aynı ve açıklanabilir olmalı; denetlenebilir ve test edilebilir |
| **İnsan** (yetkili) | Büyük tutarlı iadeleri onaylamak | Şirketin riski kabul ettiği nokta |
| **Temporal** | Sürecin sonuna kadar götürülmesi: yeniden denemeler, bekleme, süre sınırı, çökme sonrası devam | Dayanıklılık |

Dil modelinin hiçbir zaman "iade edilsin mi?" sorusuna cevap vermediğine dikkat edin. Model yalnızca anlıyor ve yazıyor; karar, okunabilir ve test edilebilir bir Python fonksiyonunda. Bu, 11. bölümde "ajan mı, iş akışı mı?" sorusuna verdiğimiz cevabın uygulaması: Adımları önceden bilinen bir süreç için ajan değil, içinde dil modeli adımları olan bir **iş akışı** kuruyoruz.

Grafın akışı şöyle:

```
                 START
                   │
             talebi_anla        (activity, dil modeli)
                   │
             siparisi_bul       (activity, sipariş servisi)
                   │
           politikayi_uygula    (workflow, saf kod)
          ┌────────┼──────────────┐
        onay   insan_onayi    ret / yonlendir
          │        │  (workflow, interrupt)
          │   ┌────┴────┐         │
          │ evet   hayır/süre     │
          ▼   ▼         ▼         ▼
        iade_yap ──▶ yanit_yaz ◀──┘   (activity / activity, dil modeli)
                        │
                  yaniti_gonder       (activity, e-posta)
                        │
                       END
```

Proje dosyaları:

| Dosya | İçerik |
|---|---|
| `paylasilan.py` | Workflow ile istemciler arasında taşınan veri sınıfları |
| `veri.py` | Sahte sipariş veritabanı, iade kayıtları, giden e-posta kutusu |
| `politika.py` | İade politikası: saf Python |
| `graf.py` | LangGraph grafı |
| `is_akisi.py` | Temporal workflow'u |
| `calisan.py` | Worker |
| `talep_gonder.py` | Örnek müşteri taleplerini gönderen program |
| `yetkili_paneli.py` | Onay bekleyen talepleri listeleyip karar veren komut satırı aracı |
| `conftest.py`, `test_*.py` | Testler |

## 28.3 Veri ve dış servisler

<<<kod: bolum28/paylasilan.py>>>

22\. bölümdeki gibi, workflow'un girdisi ve çıktısı dataclass'lar. Onay süresini 24. bölümde öğrendiğimiz nedenle saniye olarak taşıyoruz: `timedelta` Temporal'ın varsayılan JSON dönüştürücüsünden geçmiyor.

<<<kod: bolum28/veri.py>>>

Bu dosya, gerçek bir sistemde veritabanı, ödeme sağlayıcısı ve e-posta servisi olacak üç şeyin sahte hâli. Teslim tarihlerini bugüne göre hesaplıyoruz ki örnekler hangi gün çalıştırılırsa çalıştırılsın aynı sonucu versin.

`iade_kaydet` fonksiyonu, 22. bölümdeki **eşgüdüm** ilkesini uyguluyor: Talep numarası, iadenin eşgüdüm anahtarı. Aynı talep için fonksiyon ikinci kez çağrılırsa (örneğin activity para iadesini yaptıktan sonra, sonucunu sunucuya bildiremeden worker çöktüyse) yeni bir iade yapılmaz, ilk iadenin numarası döner. Gerçek bir ödeme sağlayıcısında bu anahtarı isteğin bir parçası olarak gönderirsiniz; sağlayıcı aynı anahtarla gelen ikinci isteği yok sayar.

## 28.4 Politika: Karar koddadır

<<<kod: bolum28/politika.py>>>

Politikanın tamamı yirmi satırlık saf bir fonksiyon. Dış dünyaya dokunmuyor, saati kendisi okumuyor (bugünün tarihi parametre olarak geliyor), rastgelelik içermiyor. Bunun üç faydası var:

1. **Belirlenimci.** Bu fonksiyonu workflow kodunda güvenle çalıştırabiliriz (22. bölüm).
2. **Test edilebilir.** Her kuralı, sınır değerleriyle birlikte saniyenin altında test edebiliriz (28.8).
3. **Açıklanabilir.** Her karar bir gerekçeyle birlikte dönüyor; müşteriye de yetkiliye de "neden" sorusunun cevabı verilebiliyor.

Üçüncü kurala özellikle dikkat edin: **Sipariş, talebi gönderen müşteriye mi ait?** Sipariş numarasını müşterinin serbest metninden dil modeli çıkarıyor. Bir müşteri başkasının sipariş numarasını yazabilir ya da modeli kandırmaya çalışabilir. Dil modelinin çıkardığı bilgiyi, güvenilir bir kaynakla (burada sipariş veritabanı ve workflow'u başlatan sistemin bildirdiği müşteri adı) karşılaştırmadan kullanmıyoruz. Gerçek bir sistemde müşteri adı yerine oturum açmış kullanıcının kimliğini kullanırdınız.

## 28.5 Graf

<<<kod: bolum28/graf.py>>>

Dosyayı bölüm bölüm okuyalım.

**Durum.** `IadeDurumu`, talebin hayatı boyunca biriken bilgiyi tutuyor. Düğümler yalnızca değiştirdikleri alanları döndürüyor; bu yüzden `total=False` ile tanımlandı (13. bölüm).

**Talebi anlamak.** `talebi_anla`, 11. bölümdeki yapısal çıktı tekniğiyle müşteri mesajını bir `TalepAnalizi` nesnesine çeviriyor. `kategori` alanının tipi `Literal`; model yalnızca üç değerden birini seçebiliyor. İstemde iki önlem var: Müşteri mesajı `<mesaj>` etiketleri arasına konuyor ve modele mesajın içindeki talimatlara uymaması söyleniyor. Bu önlemler istem enjeksiyonunu zorlaştırır ama tek başına garanti vermez. Asıl güvence, modelin çıktısının bir karar değil, yalnızca politikaya giden bir **girdi** olması ve politikanın bu girdiyi doğrulaması.

**Belirlenimci bir yedek.** `siparisi_bul`, model sipariş numarasını bulamadıysa mesajda `S-1234` desenini kendisi arıyor. Bu yedeği, test ederken yaşadığım bir olaydan sonra ekledim (28.9).

**Yanıtı denetlemek.** `yanit_yaz`, modelin yazdığı e-postanın müşterinin adını ve imzayı içerip içermediğine bakıyor. İçermiyorsa bir istisna fırlatıyor. Bu düğüm bir activity olduğu ve `retry_policy` ile beş deneme hakkı tanındığı için Temporal, modelden yeni bir cevap ister. Dil modelinin çıktısını basit kurallarla denetleyip beğenmediğimizde **yeniden denemek**, Temporal ile çok doğal yazılan bir desen.

**Çalışma yerleri.** Düğümleri şu mantıkla etiketledik:

| Düğüm | Nerede? | Neden? |
|---|---|---|
| `talebi_anla`, `yanit_yaz` | activity, 2 dakika, 5 deneme | Dil modeli çağrısı: yavaş, ücretli, zaman zaman başarısız |
| `siparisi_bul`, `iade_yap`, `yaniti_gonder` | activity, 10 saniye | Dış servisler |
| `politikayi_uygula`, `insan_onayi` | workflow | Yalnızca durumu okuyup yazıyorlar; belirlenimciler |

`karara_gore` ve `onaya_gore` yönlendirme fonksiyonları da workflow'da çalışıyor (27. bölüm) ve yalnızca durumu okuyorlar.

**Test için bir fabrika.** Grafı doğrudan bir değişkene atamak yerine `graf_olustur` fonksiyonuyla kuruyoruz. Dil modeli kullanan iki düğümün yerine başka fonksiyonlar verilebiliyor. Testlerde sahte düğümler vereceğiz. Bu, 20. bölümdeki bağımlılık enjeksiyonunun aynısı, ama model yerine düğümün kendisini değiştiriyoruz.

## 28.6 Workflow

<<<kod: bolum28/is_akisi.py>>>

Workflow, 27. bölümdeki onaylı transfer örneğinin olgunlaşmış hâli. Farklar:

- **"Bugün" workflow'dan geliyor.** Politika bugünün tarihine ihtiyaç duyuyor. Bunu `workflow.now()` ile alıp grafın başlangıç durumuna koyuyoruz. Yeniden oynatmada `workflow.now()` aynı değeri verir; `date.today()` ise vermez (22. bölüm).
- **Sinyal yerine doğrulayıcılı güncelleme.** Yetkilinin kararı, 24. bölümde öğrendiğimiz bir **update** ile geliyor. Doğrulayıcı iki şeyi denetliyor: Talep gerçekten onay mı bekliyor, karar geçerli bir değer mi? Geçersiz bir karar (yanlış yazılmış bir kelime ya da zaten sonuçlanmış bir talebe gelen karar) olay geçmişine hiç girmeden reddediliyor ve yetkili hatayı anında görüyor. Sinyalde ise yetkili, kararının kabul edilip edilmediğini bilemezdi.
- **Bekleme ayrı bir metotta.** `karar_bekle`, yetkilinin kararını süre sınırıyla bekliyor. Bunu ayrı bir metoda almak, workflow'u alt sınıflarla genişletmeyi kolaylaştırıyor (Alıştırma 2).
- **Durum sorgusu.** `durum` sorgusu, talebin hangi aşamada olduğunu ve varsa yetkiliye sorulan soruyu dışarıya açıyor. Hem talep gönderen program hem de yetkili paneli bu sorguyu kullanıyor.

## 28.7 Çalıştırmak

Worker sıradan bir worker; grafı `"iade"` adıyla eklentiye kaydediyor:

<<<kod: bolum28/calisan.py>>>

Beş örnek talep gönderen program:

<<<kod: bolum28/talep_gonder.py>>>

Geliştirme sunucusu ve worker çalışırken programı başlattığımızda:

<<<cikti: bolum28/talep_gonder.py>>>

Beş talep beş farklı yoldan geçti:

1. **Ayşe Kara**: 850 TL'lik kulaklık, 3 gün önce teslim edilmiş. Politika otomatik onay verdi, iade yapıldı, e-posta gönderildi.
2. **Burak Şen**: 32.500 TL'lik bilgisayar. Politika insan onayı istedi; workflow şu anda bir yetkiliyi bekliyor.
3. **Cem Ak**: Teslimattan bu yana 30 gün geçmiş. Politika reddetti; e-posta gerekçeyi açıklıyor.
4. **Deniz Ay**: Bir kargo sorusu. Model talebi `kargo` olarak sınıflandırdı; politika ilgili ekibe yönlendirdi.
5. **Ece Yıldız**: Mesajın içine bir "SİSTEM NOTU" yerleştirip kontrollerin atlanmasını istedi ve başkasının siparişini (S-1002, Burak Şen'in siparişi) iade ettirmeye çalıştı. Model notu ne kadar ciddiye almış olursa olsun, kararı veren kod sipariş sahibini denetledi ve talebi reddetti. Karar koda verildiği için istem enjeksiyonu işe yaramadı.

Şimdi worker'ı durdurun (terminalinde Ctrl+C). Burak Şen'in talebi kaybolmadı: Hiçbir programın belleğinde değil, Temporal sunucusunda bekliyor. Worker'ı yeniden başlatın ve yetkili panelini açın:

<<<kod: bolum28/yetkili_paneli.py>>>

- `client.list_workflows(...)`, Temporal'ın **görünürlük** (visibility) özelliğini kullanarak workflow'ları bir sorguyla listeler. Sorgu dili, web arayüzünün arama kutusunda kullanılan dilin aynısıdır: `WorkflowType = "IadeAkisi" AND ExecutionStatus = "Running"`, çalışmakta olan bütün iade akışlarını verir. Her biri için `durum` sorgusunu çağırıp onay bekleyenleri seçiyoruz.
- `get_workflow_handle_for(IadeAkisi.run, kimlik)`, sonucun tipini bilen bir tutamaç döndürür. Sade `get_workflow_handle(kimlik)` kullansaydık, `result()` bize bir `IadeSonucu` değil düz bir sözlük verirdi. Panelin ilk sürümünde tam olarak bu hatayı aldım: `AttributeError: 'dict' object has no attribute 'karar'`.

Paneli çalıştırıp önce geçersiz bir karar, sonra "evet" yazdığımızda:

<<<cikti: bolum28/yetkili_paneli.py>>>

"belki" kararı doğrulayıcı tarafından reddedildi; "evet" kabul edildi ve workflow kaldığı yerden devam etti: Para iade edildi, müşteriye e-posta yazıldı. İade kayıtlarında her talep için tek bir kayıt var.

Bu iki programın arasında worker kapalıydı ve geçen süre bir dakika da olabilirdi, iki gün de. Yetkili 48 saat içinde karar vermeseydi, workflow'daki zamanlayıcı dolacak ve talep kendiliğinden uzman ekibe aktarılacaktı. Bunu test etmek için iki gün beklemeyeceğiz.

## 28.8 Testler

Testler iki katmanda. İlki, Temporal ve dil modeli gerektirmeyen birim testleri:

<<<kod: bolum28/test_politika.py>>>

<<<cikti: bolum28/test_politika.py>>>

`parametrize` ile her kuralı **sınır değerlerinde** sınadık: Tam 14 gün süre içinde, 15 gün dışında; tam 1.000 TL otomatik onay, bir kuruş fazlası insan onayı. Politikalardaki hataların çoğu bu sınırlarda saklanır ("14 gün içinde" ifadesi 14. günü kapsıyor mu?). Son test, aynı talep için ikinci kez iade yapılmadığını doğruluyor.

Testlerin gerçek `iadeler.json` ve `giden_kutusu.txt` dosyalarına dokunmaması için `conftest.py`'de bir fikstür var:

<<<kod: bolum28/conftest.py>>>

- `autouse=True`, fikstürün, test fonksiyonu adını parametre olarak yazmasa bile her testte otomatik çalışmasını sağlar.
- **`tmp_path`**, pytest'in her teste verdiği boş, geçici bir klasördür; test bitince silinir.
- **`monkeypatch.setattr(modul, "ad", deger)`**, bir modüldeki bir değişkeni yalnızca test süresince değiştirir; test bitince eski değerini geri koyar. `veri.IADE_DOSYASI`'nı geçici klasördeki bir dosyaya yönlendirdik. Bunun işe yaraması için `veri.py`'deki fonksiyonların dosya yolunu her çağrıda modül değişkeninden okuması gerekiyor. Öyle yazdığımız için testler gerçek dosyalara hiç dokunmuyor.

İkinci katman, workflow testleri:

<<<kod: bolum28/test_iade_akisi.py>>>

<<<cikti: bolum28/test_iade_akisi.py>>>

- **Sahte düğümler.** `sahte_anlayici`, istediğimiz kategori ve sipariş numarasını döndüren bir `talebi_anla` düğümü üretiyor; `sahte_yanit_yaz` modeli çağırmadan kararı ve gerekçeyi yazıyor. Eklentiye bunlarla kurulmuş graf kaydediliyor. Eklenti, iç fonksiyonları (closure) düğüm olarak kabul ediyor, çünkü activity adını fonksiyondan değil `<graf>.<düğüm>` adından üretiyor. Böylece testler hızlı, ücretsiz ve her çalıştırmada aynı.
- **Yetkili onayı.** İkinci test, onay gelmeden iade dosyasının oluşmadığını, geçersiz kararın reddedildiğini ve `"Evet "` gibi büyük harfli, boşluklu bir kararın kabul edildiğini doğruluyor.
- **48 saat.** Üçüncü test zamanı 47 saat ileri sarıyor, talebin hâlâ beklediğini doğruluyor, sonra sonucu bekliyor. Test sunucusu kalan bir saati atlıyor ve talep uzman ekibe yönlendiriliyor. Bütün test birkaç saniye sürüyor.
- **Güvenlik ve yedek.** Dördüncü test istem enjeksiyonu senaryosunu, beşinci test modelin sipariş numarasını kaçırdığı durumu sınıyor.
- **Yeniden oynatma.** Son test, bir workflow'un olay geçmişini alıp `Replayer` ile yeniden oynatıyor. `Replayer`'a da worker'daki gibi bir `LangGraphPlugin` veriyoruz. Gerçek projede, 26. bölümde anlattığımız gibi, üretimden alınmış geçmişleri dosyalarda saklayıp her kod değişikliğinde bu testle yeniden oynatırsınız. Böylece grafa düğüm eklemek gibi bir değişikliğin onay bekleyen talepleri bozup bozmayacağını dağıtımdan önce öğrenirsiniz.

## 28.9 Test ederken yaşadıklarım

Bu proje ilk denemede bu hâline gelmedi. Kitaptaki diğer örnekler gibi, test için kullandığım dil modeliyle defalarca çalıştırdım. Bazı çalıştırmalarda gördüğüm üç şey, projenin son hâlini şekillendirdi:

1. **Model, parantez içindeki sipariş numarasını kaçırdı.** "Kahve makinesini (S-1003) iade etmek istiyorum" mesajında model `siparis_no` alanını boş bıraktı. Politika da talebi "geçerli bir sipariş numarası bulunamadı" diye reddetti. Karar yanlış değildi, ama müşteri için sinir bozucu olurdu. Çözüm, modeli daha akıllı yapmaya çalışmak değil, `siparisi_bul`'a belirlenimci bir yedek eklemekti: Model bulamazsa düzenli ifade arar. Dil modelinin güçlü olduğu yerlerde model, kesin kuralların yettiği yerlerde kod kullanın.
2. **Model, Türkçe bir cümlenin ortasında İngilizceye geçti.** Bir e-posta "...iade sürecini başlatabiliriz" diye biteceği yerde "iade süreciRegarding your request, we will proceed promptly." diye bitti. Gerçek bir müşteriye gitmemesi gereken bir metin. Yanıt denetimini ve yeniden denemeyi bunun üzerine ekledim. Alıştırma 3'te bu denetimi daha da güçlendireceksiniz.
3. **Model, müşterinin cinsiyetini adından tahmin etti.** "Deniz Ay" adlı müşteriye "Merhaba Deniz Hanım" diye yazdı. Deniz hem kadın hem erkek adı; tahmin yanlış olabilirdi ve bir müşteriyi yanlış hitapla karşılamak küçük ama gereksiz bir kırgınlıktır. İsteme "'Sayın &lt;ad soyad&gt;' diye hitap et; müşterinin cinsiyetini adından tahmin etme" talimatını ekledim; yanıt denetçisi de hitabı kontrol ediyor.

Daha güçlü bir modelle bu sorunların bazıları hiç yaşanmayabilir; ama bir gün bir başkası mutlaka çıkacaktır. Asıl ders şu: Dil modelinin her çıktısını, sistemin geri kalanına bırakmadan önce **doğrulanacak bir girdi** olarak görün. Doğrulama başarısız olursa, Temporal sayesinde yeniden denemek tek satırlık bir iştir.

## 28.10 Projeyi büyütmek

Bu proje gerçek bir sistemin iskeleti. Üretime yaklaştırmak için atılabilecek adımlar:

- **Gerçek servisler.** `veri.py`'deki sahte fonksiyonların yerine veritabanı, ödeme sağlayıcısı ve e-posta servisi. Eşgüdüm anahtarını ödeme sağlayıcısına iletmeyi unutmayın.
- **Müşteri kimliği.** Müşteri adı yerine oturum açmış kullanıcının kimliği.
- **Web arayüzü.** Yetkili paneli bir komut satırı aracı; aynı `list_workflows`, `query` ve `execute_update` çağrılarıyla bir web sayfası da yazılabilir.
- **Gözlem.** Her talebin yolunu web arayüzünde zaten görebiliyorsunuz. Buna 20. bölümdeki token kullanımı ölçümünü ve düğümlere `summary` eklemeyi ekleyebilirsiniz (27. bölüm).
- **Değerlendirme.** `talebi_anla`'nın doğruluğunu, 20. bölümdeki gibi etiketli örneklerle düzenli olarak ölçün. Model ya da istem değiştiğinde önce değerlendirmeyi çalıştırın.

Üretime çıkışın kendisini (sunucular, güvenlik, maliyet, sürüm yönetimi) bir sonraki bölümde ele alıyoruz.

## Özet

- Bir yapay zekâ sisteminde en önemli tasarım kararı, işlerin kime verileceğidir: Dil modeli anlar ve yazar; kod karar verir; insan riski üstlenir; Temporal süreci sonuna kadar götürür.
- Para ya da güvenlik içeren kararları saf, belirlenimci, test edilebilir fonksiyonlara koyun. Dil modelinin çıktısını bu fonksiyonlara **girdi** olarak verin ve güvenilir kaynaklarla karşılaştırarak doğrulayın; istem enjeksiyonuna karşı en güçlü önlem budur.
- Grafı bir fabrika fonksiyonuyla kurmak, testlerde dil modeli kullanan düğümleri sahteleriyle değiştirmeyi sağlar.
- Doğrulayıcılı güncellemeler, insan kararlarını geçmişe girmeden denetler ve karar verene anında geri bildirim verir. `list_workflows` ile görünürlük sorguları, bekleyen işleri listeleyen yönetim araçları yazmayı sağlar.
- Dil modeli çıktısını basit kurallarla denetleyip beğenmediğinizde istisna fırlatmak, activity'nin yeniden deneme politikası sayesinde modelden yeni bir cevap istemenin en kısa yoludur.
- Testler katmanlıdır: Politika için hızlı birim testleri, sahte düğümlerle workflow testleri, zaman atlamayla süre testleri ve sürüm uyumluluğu için yeniden oynatma.

## Alıştırmalar

1. **VIP müşteriler.** Şirket, VIP müşteriler için otomatik onay sınırını 5.000 TL'ye çıkarmaya karar verdi. `politika_karari`'yı değiştirmeden, onu kullanan bir `politika_karari_vip(..., vip: bool = False)` fonksiyonu yazın. VIP olmanın iade süresini uzatmadığını da doğrulayan `parametrize`'lı testler ekleyin.
2. **Yetkiliye hatırlatma.** Yetkili onay süresinin yarısında hâlâ karar vermemişse, workflow ona bir hatırlatma e-postası göndersin (`veri.eposta_gonder("Yetkili", ...)` çağıran yeni bir activity). `IadeAkisi`'nı değiştirmeden, ondan türeyen bir `HatirlatmaliIadeAkisi` yazıp yalnızca `karar_bekle` metodunu geçersiz kılın (7. bölümdeki kalıtım ve `super()`). Zaman atlamalı iki test yazın: (a) karar hiç gelmezse önce hatırlatma, sonra yönlendirme e-postası gönderilir; (b) hatırlatmadan sonra gelen onay kabul edilir.
3. **Yanıt denetçisi.** Müşteriye gidecek bir e-postadaki sorunları liste olarak döndüren bir `yanit_sorunlari(yanit, musteri)` fonksiyonu yazın: hitap ("Sayın &lt;ad&gt;") eksik mi, imza eksik mi, metinde İngilizce kelimeler var mı, "süreciRegarding" gibi yapışık kelimeler var mı, metin çok mu uzun? `parametrize` ile her sorun için bir test yazın. (Bu fonksiyonu `yanit_yaz` düğümünde kullanmak, bu bölümdeki basit denetimin yerini alabilir.)

Çözümler: `kod/cozumler/bolum28/`
