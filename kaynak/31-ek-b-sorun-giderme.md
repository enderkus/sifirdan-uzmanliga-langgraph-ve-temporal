# Ek B: Sorun Giderme Rehberi

Bu ek, kitap boyunca karşılaştığımız en yaygın sorunları belirtilerine göre bir araya getiriyor. Her bölümün "Sık yapılan hatalar" tablosunda daha fazlası var; son sütun ilgili bölümü gösteriyor.

## B.1 Bir hatayla karşılaştığınızda

Belirli hatalara geçmeden önce, hemen her sorunda işe yarayan bir yöntem:

1. **Hata mesajını sonundan okuyun.** Python'un geri izlemesinde (1. bölüm) asıl hata en alttaki satırdadır: hatanın türü ve açıklaması. Hemen üstündeki satırlar, hatanın sizin kodunuzun hangi satırında başladığını gösterir. Kütüphane dosyalarının satırlarını, kendi dosyanızın adını görene kadar atlayabilirsiniz.
2. **"Altında"ki hatayı arayın.** Temporal ve LangGraph hataları çoğu zaman bir başka hatayı sarar. `Failed validating workflow` mesajının altındaki `The above exception was the direct cause...` satırından sonra gerçek sebep yazar. Temporal'da `ActivityError` ya da `WorkflowFailureError`'ın `cause` özelliği asıl hatayı taşır (23. bölüm).
3. **Sorunu küçültün.** Hatayı yeniden üreten en küçük programı yazın. Bir grafın tamamı yerine tek bir düğümü (`graf.nodes["ad"].invoke(durum)`, 20. bölüm), bir workflow yerine tek bir activity'yi (`ActivityEnvironment`, 26. bölüm) çalıştırın.
4. **Ne olduğunu görün, tahmin etmeyin.** LangGraph'ta `stream_mode="updates"` ya da `get_state_history` (16, 18. bölümler), Temporal'da web arayüzündeki olay geçmişi (21. bölüm) neyin gerçekten olduğunu adım adım gösterir.
5. **Sürümleri kontrol edin.** Bu kitaptaki kodlar belirli sürümlerle test edildi (Önsöz). Bir örnek sizde farklı davranıyorsa önce `uv pip list` ile sürümlere bakın ve kütüphanenin değişiklik notlarını (changelog) okuyun.

## B.2 Python ve kurulum

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `ModuleNotFoundError: No module named '...'` | Paket kurulmamış ya da program projenin sanal ortamı dışında çalışıyor | `uv add paket`; programı `uv run dosya.py` ile çalıştırın | 1, 6 |
| `command not found: uv` (ya da `python`) | Program kurulduktan sonra terminal yeniden açılmamış | Terminali kapatıp açın | 1 |
| Standart modül tuhaf davranıyor (`module 'random' has no attribute ...`) | Kendi dosyanıza standart modülle aynı adı vermişsiniz | Dosyanızın adını değiştirin | 6 |
| `IndentationError` | Blok satırından sonra girinti unutulmuş ya da sekme ve boşluk karışmış | Dört boşlukla girintileyin | 3 |
| Türkçe karakterler bozuk, `UnicodeDecodeError` | Dosya kodlaması belirtilmemiş | Her dosya işleminde `encoding="utf-8"` | 6 |
| `"İzmir".lower()` ile karşılaştırma tutmuyor | `str.lower()` Türkçe "İ" ve "I" harflerini Türkçe kurallarla küçültmüyor | Karşılaştırmadan önce `.replace("İ", "i").replace("I", "ı").lower()` gibi bir normalleştirme | 15, 18 |
| Önceki çağrıların değerleri "sızıyor" | Değiştirilebilir varsayılan değer (`liste=[]`) | `liste=None` verip içeride oluşturun; dataclass'ta `field(default_factory=list)` | 5, 7 |
| `RuntimeWarning: coroutine '...' was never awaited` | Eşyordam `await` olmadan çağrılmış | `await` ekleyin | 10 |
| Eşzamanlı olması gereken işler sırayla çalışıyor | Eşyordam içinde `time.sleep` ya da engelleyici bir çağrı | `await asyncio.sleep`; engelleyici kod için `asyncio.to_thread` | 10 |
| Program iptal edilemiyor | `CancelledError` yakalanıp yutulmuş | Temizlikten sonra `raise` | 10 |

## B.3 Dil modeli çağrıları

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `AuthenticationError` / `401` | Oturum açılmamış, anahtar yanlış ya da süresi dolmuş | `ant auth login` ya da `ANTHROPIC_API_KEY`'i kontrol edin | 11 |
| `print(yanit.content)` bir liste yazdırıyor | Yanıt birden fazla içerik bloğundan oluşuyor (düşünme blokları gibi) | `yanit.text` | 11, 18 |
| Yanıt yarıda kesilmiş, `stop_reason` = `max_tokens` | Çıktı sınırı düşük | `max_tokens`'ı artırın; üretimde bunu denetleyin | 11, 29 |
| Yanıt normal geldi ama içerik yok, `stop_reason` = `refusal` | Model isteği reddetti | Yedek model ayarını açın; `stop_reason`'ı denetleyin | 11, 29 |
| Model önceki mesajları "unutuyor" | Model hafızasızdır | Geçmişi her istekte gönderin ya da checkpointer kullanın | 11, 16 |
| Yapısal çıktıda yanlış ya da çelişkili değerler | Şema alanları belirsiz; karar alanı gerekçeden önce | `Field(description=...)`; gerekçe alanını şemada başa alın | 11, 20 |
| Model aracı hiç kullanmıyor ya da yanlış argümanla çağırıyor | Araç açıklaması ya da parametre adları yetersiz | Belgeleme dizesinde ne zaman kullanılacağını açıkça yazın | 15 |
| `429` / `529` hataları | Hız sınırı ya da aşırı yük | Eşzamanlı çağrıları sınırlayın; yeniden denemeyi tek katmanda (Temporal'da) yapın | 11, 23, 29 |
| Tek bir hata API'ye onlarca isteğe dönüşüyor | Hem `ChatAnthropic` hem Temporal yeniden deniyor | `ChatAnthropic(..., max_retries=0)` | 23 |
| Bir müşteri mesajındaki "talimat" sistemi yönlendirdi | İstem enjeksiyonu; modelin çıktısı doğrudan karar olarak kullanılmış | Kararı koda verin; model çıktısını güvenilir kaynaklarla doğrulayın; araçlara en az yetki | 15, 28 |

## B.4 LangGraph

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `'StateGraph' object has no attribute 'invoke'` | Kurucu derlenmemiş | `graf = kurucu.compile()` | 12 |
| `Graph must have an entrypoint` | `START`'tan çıkan kenar yok | `add_edge(START, "ilk_dugum")` | 12 |
| `InvalidUpdateError: Expected dict` | Düğüm sözlük döndürmüyor | Düğümler `{"alan": deger}` döndürmeli | 12 |
| Liste her adımda sıfırlanıyor | Alanın reducer'ı yok | `Annotated[list[...], operator.add]` ya da mesajlar için `add_messages` | 13 |
| `InvalidUpdateError: Can receive only one value per step` | Paralel düğümler reducer'sız bir alana aynı adımda yazdı | Reducer ekleyin | 13, 14 |
| `GraphRecursionError` | Döngünün çıkış koşulu sağlanmıyor | Çıkış koşulunu düzeltin; sayaçla mantıksal sınır koyun | 14 |
| `No synchronous function provided to "..."` | `async def` düğümlü graf `invoke` ile çalıştırılmış | `await graf.ainvoke(...)` | 29 |
| `Checkpointer requires ... thread_id` | Checkpointer'lı graf `thread_id` olmadan çalıştırılmış | `{"configurable": {"thread_id": "..."}}` | 16 |
| Mesajlar iki kez görünüyor | Checkpointer varken geçmiş elle de gönderilmiş | Yalnızca yeni mesajları gönderin | 16 |
| `interrupt` hata veriyor ya da graf sürdürülünce baştan başlıyor | Checkpointer yok, farklı `thread_id` ya da `Command(resume=...)` yerine yeni girdi | Checkpointer ve aynı yapılandırmayla `Command(resume=deger)` | 17 |
| Yan etki (e-posta) iki kez gerçekleşiyor | İşlem `interrupt`'tan önce yapılmış; sürdürmede düğüm baştan çalıştı | Yan etkiyi `interrupt`'tan sonraya ya da ayrı bir düğüme taşıyın | 17 |
| Tokenlar akmıyor | `messages` akış modu kullanılmamış | `stream_mode="messages"` | 18 |
| `Send` ile gönderilen işçi `KeyError` veriyor | İşçi yalnızca `Send` ile verilen durumu alır | İhtiyaç duyduğu her şeyi `Send`'in durumuna koyun | 19 |
| Araç içindeki istisna grafı çökertiyor | `ToolNode` varsayılan olarak her hatayı modele iletmez | `ToolNode(araclar, handle_tool_errors=True)` ya da araçta hata metni döndürün | 15 |

## B.5 Temporal

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `Failed client connect: ... Connection refused` | Sunucu çalışmıyor ya da adres yanlış | `temporal server start-dev`; `TEMPORAL_ADDRESS`'i kontrol edin | 21, 29 |
| `execute_workflow` sonsuza kadar bekliyor | O kuyruğu dinleyen worker yok ya da kuyruk adları farklı | Worker'ı başlatın; `task_queue` adlarını karşılaştırın | 21 |
| `Failed validating workflow X` | Workflow dosyasında korumasız üst düzey kod ya da kum havuzunun izin vermediği bir içe aktarma | Çalıştırma kodunu `if __name__ == "__main__":` altına; üçüncü taraf paketleri `imports_passed_through()` içine alın | 21, 22, 27, 29 |
| `Cannot access datetime.datetime.now.__call__ from inside a workflow` | Workflow içinde belirlenimsiz bir çağrı | `workflow.now()`, `workflow.random()`, `workflow.uuid4()` ya da bir activity | 22 |
| Workflow `RUNNING`'de takılı, worker'da `Failing workflow task` uyarıları | Workflow kodunda bir istisna | Uyarıdaki hatayı düzeltip worker'ı yeniden başlatın; workflow kaldığı yerden devam eder | 22 |
| `Activity must have start_to_close_timeout or schedule_to_close_timeout` | Activity zaman aşımı verilmemiş | `start_to_close_timeout=timedelta(...)` | 21 |
| Activity hiç çalışmıyor | Activity worker'ın `activities` listesinde değil | Listeye ekleyin | 22 |
| `Object of type ... is not JSON serializable` | Varsayılan dönüştürücünün tanımadığı bir nesne (`timedelta`, özel sınıf) | Dataclass ve temel tipler kullanın; süreleri saniye olarak taşıyın; Pydantic için `pydantic_data_converter` | 22, 24 |
| Sonuç bir dataclass yerine sözlük olarak geliyor | Tutamaç sonucun tipini bilmiyor | `get_workflow_handle_for(Akis.run, kimlik)` | 28 |
| `WorkflowAlreadyStartedError` | Aynı kimlikle bir workflow zaten var | Kimliği değiştirin ya da `id_conflict_policy` / `id_reuse_policy`'yi bilerek seçin | 22 |
| Bir çökmeden sonra bir işlem iki kez yapıldı | Activity'ler en az bir kez çalışır | Activity'leri eşgüdümlü yazın (eşgüdüm anahtarı) | 22 |
| Hatalı bir activity saatlerdir yeniden deneniyor | Varsayılan politika sınırsız; hata kalıcı | `ApplicationError(non_retryable=True)` ya da `non_retryable_error_types`; `maximum_attempts` | 23 |
| Workflow içinde `except ConnectionError` çalışmıyor | Activity hataları workflow'a `ActivityError` olarak gelir | `except ActivityError as e:` ve `e.cause` | 23 |
| Ölen bir worker'daki uzun iş geç fark ediliyor | Kalp atışı yok | `activity.heartbeat(...)` ve `heartbeat_timeout` | 23 |
| Sinyalle değişen değer workflow'da görünmüyor | Değer `run` içinde yerel değişkende | Durumu `self.` özelliklerinde tutun | 24 |
| Reddedilen güncelleme durumu yarı değiştirmiş | Kontrol işleyicinin içinde yapılmış | Kontrolleri doğrulayıcıya (`@x.validator`) taşıyın | 24 |
| İptal edilen workflow devam ediyor | `CancelledError` yutulmuş | Temizlikten sonra `raise` | 24 |
| `[TMPRL1100] Nondeterminism error` | Çalışan workflow'ların geçmişiyle çelişen kod değişikliği | `workflow.patched(...)` ya da worker sürümleme; yeniden oynatma testleri | 25, 26 |
| Geçmiş boyutu uyarıları, workflow sonlandırıldı | Tek workflow'da çok fazla olay | Alt workflow'lar ya da continue-as-new | 25 |

## B.6 LangGraph ve Temporal birlikte

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `Node ... is missing required 'execute_in' in metadata` | Düğüme çalışma yeri etiketi verilmemiş | `metadata={"execute_in": "activity"}` ya da `"workflow"` | 27 |
| Eklenti düğüm fonksiyonlarını reddediyor | Düğümler doğrudan çalıştırılan dosyada (`__main__`) tanımlı | Grafı içe aktarılabilir bir modüle taşıyın | 27 |
| `NotImplementedError: StructuredTool does not support sync invocation` | `ToolNode` doğrudan activity düğümü yapılmış, asenkron araç var | `ToolNode`'u `async def` bir düğümde `ainvoke` ile çağırın | 27 |
| Yeniden oynatmadan sonra mesaj kimliğine dayalı işlemler bozuluyor | Mesajlar workflow içinde rastgele kimlik aldı | Workflow'da `workflow.uuid4()`, activity'de `uuid4()` ile kimlik verin | 27 |
| Çökmeden sonra bir araç iki kez çalıştı | Dayanıklılığın birimi düğümdür | Araçları eşgüdümlü yazın; yan etkili işleri ayrı düğümlere ya da `Send` ile ayrı çalıştırmalara bölün | 27 |
| Elle yaklaşımda mesajlar activity'nin öbür tarafında sözlük olarak geliyor | Varsayılan dönüştürücü mesaj sınıfını saklamıyor | `messages_to_dict` / `messages_from_dict` | 27 |
| `Context type ... is not registered` | Çalışma bağlamının sınıfı `context_schema` olarak bildirilmemiş ya da çalıştırılan dosyada tanımlı | `StateGraph(..., context_schema=Sinif)`; sınıfı içe aktarılabilir bir modüle koyun | 27 |

## B.7 Testler

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `no tests ran` | Dosya ya da fonksiyon adı `test_` ile başlamıyor | `test_*.py` ve `test_*` adları | 20 |
| `PytestReturnNotNoneWarning` | Yardımcı fonksiyonun adı `test_` ile başlıyor, pytest onu test sanıyor | Yardımcı fonksiyonlara başka ad verin | 27 |
| `async def` test çalışmıyor | pytest-asyncio yok ya da test işaretlenmemiş | `uv add --dev pytest-asyncio`; `@pytest.mark.asyncio` | 26 |
| Testler gerçek API'ye istek atıyor | Model ya da düğüm kodun içinde sabit | Modeli/düğümleri dışarıdan alın (bağımlılık enjeksiyonu) | 20, 28 |
| Sahte modelle `NotImplementedError` ya da `StopIteration` | Sahte model araç bağlamayı desteklemiyor ya da cevapları tükendi | Alt sınıfta `bind_tools`; cevap sayısını kontrol edin | 20 |
| Testler gerçek dosyaları değiştiriyor | Dosya yolları sabit | `tmp_path` ve `monkeypatch.setattr` | 28 |
| Zamanlayıcılı test gerçek zamanda bekliyor | `start_local()` kullanılıyor | `WorkflowEnvironment.start_time_skipping()`; gerekirse `ortam.sleep(...)` | 26 |
| Sahte activity çağrılmıyor | Farklı adla kaydedilmiş | `@activity.defn(name="gercek_ad")` | 26 |

## B.8 İzleme: Langfuse ve Docker

| Belirti | Neden | Çözüm | Bölüm |
|---|---|---|---|
| `docker: command not found` ya da `docker compose` tanınmıyor | Docker ya da Compose eklentisi kurulu değil | Docker Desktop'ı (Windows, macOS) ya da Docker Engine ve Compose eklentisini (Linux) kurun | 20 |
| `Cannot connect to the Docker daemon` | Docker çalışmıyor | Docker Desktop'ı açın; Linux'ta `sudo systemctl start docker` | 20 |
| `permission denied ... docker.sock` (Linux) | Kullanıcınız `docker` grubunda değil | `sudo usermod -aG docker $USER`, ardından oturumu kapatıp açın | 20 |
| `required variable ... is missing a value: .env dosyası eksik` | `.env` yok ya da komut başka klasörde çalıştırıldı | `ayarlari_olustur.py`'yi ve Compose komutlarını `docker-compose.yml` ile aynı klasörde çalıştırın | 20 |
| `port is already allocated` ya da `address already in use` | 3000 ya da 9090 numaralı portu başka bir program kullanıyor | O programı kapatın ya da `ports` satırındaki ilk numarayı değiştirin (`127.0.0.1:3001:3000`); 3000'i değiştirirseniz `NEXTAUTH_URL`'yi ve `LANGFUSE_BASE_URL`'yi de güncelleyin | 20 |
| `docker compose up --wait` bir servis sağlıksız diye duruyor | Servis başlarken hata verdi (çoğunlukla parola uyuşmazlığı ya da yetersiz bellek) | `docker compose logs <servis>` ile nedenini okuyun; `.env` değiştiyse eskisini geri getirin ya da `docker compose down -v` ile baştan kurun | 20 |
| Arayüze giriş yapılamıyor | Yanlış parola ya da hesap ilk açılıştan sonra değişmiş | Parola `.env` dosyasında, `LANGFUSE_INIT_USER_PASSWORD` satırında | 20 |
| `auth_check()` `False` döndürüyor | `LANGFUSE_*` ortam değişkenleri o terminalde tanımlı değil ya da yanlış | `ayarlari_olustur.py`'nin yazdığı üç değişkeni örneği çalıştırdığınız terminalde tanımlayın | 20 |
| İz arayüzde görünmüyor | Kayıtlar henüz işlenmedi ya da program `flush()` çağırmadan sonlandırıldı | Birkaç saniye bekleyip yenileyin; kısa programların sonunda `flush()` | 20 |
| Her model çağrısı iki kez görünüyor | Anthropic kütüphanesinin kendi OpenTelemetry kayıtları da gönderiliyor | `Langfuse(should_export_span=is_langfuse_span)` | 20 |
| Bir workflow'un denemeleri ayrı izlere dağılıyor | Her activity kendi izini açıyor | İz kimliğini `Langfuse.create_trace_id(seed=...)` ile workflow ve çalıştırma kimliğinden türetin | 29 |

## B.9 Kitabın örnekleri sizde farklı çıktı veriyorsa

- **Dil modeli çıktıları her çalıştırmada değişir.** Kitaptaki model cevapları, Önsöz'de anlattığım gibi, test için kullandığım yerel bir modelden geldi. Sizin Claude ile alacağınız cümleler farklı olacaktır; akış ve yapı aynıdır.
- **Süreler ve kimlikler farklıdır.** Çalışma süreleri, rastgele kimlikler, şifreli baytlar ve tarihler her çalıştırmada değişir.
- **Temporal sunucusunda eski workflow'lar olabilir.** Bazı örnekler sabit workflow kimlikleri kullanır. Bir örneği ikinci kez çalıştırdığınızda sonuç farklıysa (özellikle 22. bölümdeki `ayni_siparis.py` gibi kimlik politikalarını gösteren örneklerde), geliştirme sunucusunu kapatıp açarak temiz bir başlangıç yapın.
- **Sürümler farklıdır.** Kütüphanelerin yeni sürümleri davranış değiştirebilir. Önsöz'deki sürümleri `uv add paket==surum` ile kurarak kitabın ortamını birebir oluşturabilirsiniz.
