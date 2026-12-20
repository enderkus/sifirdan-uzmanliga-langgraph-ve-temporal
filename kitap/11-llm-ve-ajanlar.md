# Bölüm 11: Dil Modelleri ve Ajanlar

Birinci Kısım'ı bitirdiniz; artık Python konuşuyorsunuz. Bu bölümle birlikte kitabın asıl konusuna giriyoruz. Ama LangGraph'ın ilk satırını yazmadan önce, onun neyi yönettiğini iyice anlamamız gerekiyor: **büyük dil modellerini** ve onların etrafında kurulan **ajanları**.

Bu bölümde şunları öğreneceksiniz:

- Büyük dil modeli nedir, nasıl çalışır? Token, bağlam penceresi ve halüsinasyon
- Mesajlar ve roller; modelin "hafızasız" oluşu
- Araç kullanımı: Model nasıl eylemde bulunur?
- Ajan nedir, ne zaman gerekir? İş akışı ile ajan arasındaki fark
- LangChain, LangGraph ve LangSmith ekosistemi
- Claude'a erişim: hesap, kimlik doğrulama ve ilk çağrı
- Mesajlarla sohbet, akış, yapılandırılmış çıktı ve araç isteği

## 11.1 Büyük dil modeli nedir?

Telefonunuzun klavyesindeki kelime önerisini düşünün: "Yarın akşam" yazdığınızda "görüşürüz" ya da "yemekte" gibi öneriler çıkar. Klavye, yazdığınız metne bakarak **bir sonraki kelimenin ne olabileceğini** tahmin eder.

Bir **büyük dil modeli** (large language model, kısaca **LLM**) özünde aynı işi yapar, ama akıl almaz bir ölçekte. İnternetteki metinlerin, kitapların, kodların devasa bir kısmı üzerinde eğitilmiş, milyarlarca ayarlanabilir sayıdan (parametreden) oluşan bir yapay sinir ağıdır. Kendisine verilen metni okur ve devamında gelmesi en uygun olan parçayı üretir; sonra o parçayı da metne ekleyip bir sonrakini üretir; yanıt tamamlanana kadar böyle devam eder. Bu kadar basit görünen bir mekanizmanın, yeterince büyük ölçekte soru cevaplama, özetleme, çeviri, kod yazma ve akıl yürütme gibi yeteneklere dönüşmesi, son yılların en şaşırtıcı bilimsel gelişmelerinden biridir.

Bu kitapta **Claude**'u kullanacağız. Claude, Anthropic şirketinin geliştirdiği bir dil modeli ailesidir. Ailede farklı boyut ve hızlarda modeller bulunur; örneklerimizde ailenin en güncel ve yetenekli modellerinden **Claude Opus 5.5**'i (`claude-opus-5-5`) kullanacağız.

### Token

Dil modelleri metni harf harf ya da kelime kelime değil, **token** adı verilen parçalar hâlinde işler. Bir token bazen bir kelimenin tamamı, bazen bir eki, bazen tek bir noktalama işaretidir. "Kitaplarımızdan" gibi uzun bir Türkçe kelime birkaç tokene bölünebilir. Kabaca, yüz kelimelik bir metin yüz ile iki yüz token arasında tutar.

Token kavramı iki nedenle önemlidir:

1. **Ücretlendirme** token üzerinden yapılır: Modele gönderdiğiniz (girdi) ve modelin ürettiği (çıktı) her token için ödeme yaparsınız.
2. **Sınırlar** token üzerinden belirlenir: Modelin bir seferde okuyabileceği ve üretebileceği metin miktarı tokenle ölçülür.

### Bağlam penceresi

Modelin tek bir istekte görebildiği toplam metin miktarına **bağlam penceresi** (context window) denir. Bunu modelin "çalışma masası" gibi düşünebilirsiniz: Masaya sığan her şeyi aynı anda görebilir; sığmayanı göremez. Güncel Claude modellerinin bağlam penceresi bir milyon tokendir; bu, kalın birkaç romanı aynı anda masaya sermek demektir. Yine de sınırsız değildir ve masaya ne kadar çok şey koyarsanız istek o kadar pahalı ve yavaş olur. Uzun süren bir ajan sohbetinde geçmişi akıllıca kısaltmak bu yüzden önemlidir; 16. bölümde bunu yapacağız.

### Bilgi sınırı ve halüsinasyon

Bir model, eğitildiği verideki bilgileri bilir; eğitimden sonra olan olayları bilmez. Bu tarihe **bilgi kesim tarihi** (knowledge cutoff) denir. Ayrıca model bilgiyi bir veritabanından okumaz; öğrendiği kalıplardan yeniden üretir. Bu yüzden bazen kendinden son derece emin bir tavırla yanlış bilgi üretebilir. Buna **halüsinasyon** (hallucination) denir.

Bu iki sınırlamanın ortak çözümü, modele **araçlar** vermektir: Güncel bilgi için bir arama aracı, kesin hesap için bir hesap makinesi, şirket verisi için bir veritabanı sorgusu. Model bilmediği ya da emin olmadığı şeyi tahmin etmek yerine araca sorar. Bu fikir, ajanların temelidir.

## 11.2 Mesajlar ve roller

Bir dil modeliyle konuşma, **mesajlardan** oluşur. 4. bölümde bir sohbeti sözlüklerden oluşan bir liste olarak temsil etmiştik; her mesajın bir rolü ve içeriği vardı. Gerçek dil modeli API'leri de tam olarak böyle çalışır. Temel roller şunlardır:

- **Sistem** (system): Modelin nasıl davranacağını belirleyen talimatlar. "Sen bir Türk mutfağı uzmanısın. Kısa yanıtlar ver." Kullanıcı bu mesajı genellikle görmez; uygulamayı yazan siz belirlersiniz.
- **Kullanıcı** (user / human): Kullanıcının yazdıkları.
- **Asistan** (assistant / AI): Modelin yanıtları.
- **Araç** (tool): Modelin çağırdığı bir aracın sonucu.

Modele gönderilen bu talimat ve mesajların tamamına genel olarak **istem** (prompt) denir. İstemi iyi yazmak, yani modele ne istediğinizi açık, bağlamıyla ve örneklerle anlatmak, iyi sonuç almanın en önemli koşuludur. Buna **istem mühendisliği** (prompt engineering) denir.

### Model hafızasızdır

Burada yeni başlayanları çok şaşırtan bir gerçek var: **Dil modelinin kendi hafızası yoktur.** Her istek bağımsızdır. Modelle "sohbet ediyormuş" gibi görünen her uygulama, aslında her yeni mesajda **sohbetin tamamını baştan** modele gönderir. Model önceki konuşmayı "hatırlamaz"; ona her seferinde yeniden okutulur.

Bu yüzden bir yapay zekâ uygulamasında hafıza, sizin sorumluluğunuzdadır: Konuşma geçmişini saklamak, her istekte göndermek, çok uzadığında kısaltmak... LangGraph'ın en değerli özelliklerinden biri, bu işi (ve çok daha fazlasını) sizin için düzenli biçimde yapmasıdır.

## 11.3 Araç kullanımı

Bir dil modeli tek başına yalnızca metin üretebilir. Hava durumunu öğrenemez, e-posta gönderemez, veritabanına yazamaz. Ama ona **araç kullanma** (tool use, ya da function calling) yeteneği verebilirsiniz. Süreç şöyle işler:

1. Modele, sorunun yanında kullanabileceği araçların **tanımlarını** gönderirsiniz: aracın adı, ne işe yaradığı ve hangi parametreleri aldığı. 8. bölümde gördüğünüz JSON şemaları tam olarak bu iş içindir.
2. Model, soruyu yanıtlamak için bir araca ihtiyaç duyarsa normal bir metin yerine bir **araç çağrısı isteği** üretir: "`hava_durumu` aracını `{"sehir": "İzmir"}` argümanıyla çağırmak istiyorum."
3. **Aracı model çalıştırmaz, siz çalıştırırsınız.** Kodunuz bu isteği okur, ilgili Python fonksiyonunu çağırır ve sonucu bir araç mesajı olarak sohbete ekler.
4. Sohbeti (araç sonucuyla birlikte) modele tekrar gönderirsiniz. Model sonucu okur ve ya kullanıcıya yanıt verir ya da başka bir araç ister.

Üçüncü madde çok önemli: Model yalnızca *ister*; dünyada bir şey yapma yetkisi her zaman sizin kodunuzdadır. Hangi araçların var olduğuna, bir aracın hangi koşullarda çalışacağına, gerekirse bir insanın onayının alınacağına siz karar verirsiniz. 9. bölümdeki araç kayıt defteri örneği, bu sürecin küçük bir provasıydı.

## 11.4 Ajan nedir?

Araç kullanımının dört adımlık süreci bir **döngüye** dönüştüğünde bir **ajan** (agent) elde edersiniz. 3. bölümün sonunda gördüğümüz şemayı hatırlayın:

```text
while görev bitmedi:
    model durumu değerlendirir ve bir eylem seçer
    seçilen araç çalıştırılır
    sonuç modele geri verilir
```

Bir ajan; bir **dil modeli** (karar verici), **araçlar** (eylem yetenekleri), bir **döngü** (görev bitene kadar devam etme) ve bir **hafızadan** (o ana kadar olanlar) oluşur. Bir ajanın en ayırt edici özelliği, **hangi adımları hangi sırayla atacağına modelin kendisinin karar vermesidir**. Bu yaygın ajan kalıbına **ReAct** (Reasoning + Acting, "akıl yürüt ve eyle") adı da verilir.

### İş akışı mı, ajan mı?

Her yapay zekâ uygulaması bir ajan olmak zorunda değildir. Anthropic'in ajan tasarımı üzerine yaptığı yaygın kabul gören ayrım şöyledir:

- **İş akışı** (workflow): Adımları ve sırası **önceden, kodla** belirlenmiş sistemler. "Önce e-postayı sınıflandır; kategori 'iade' ise iade politikasını getir ve bir yanıt taslağı yaz; 'teknik' ise destek ekibine yönlendir." Model her adımda bir iş yapar, ama yolu siz çizersiniz.
- **Ajan** (agent): Yolu **modelin dinamik olarak çizdiği** sistemler. "Kullanıcının sorununu çöz" dersiniz; model hangi araçları, kaç kez, hangi sırayla kullanacağına kendisi karar verir.

İş akışları daha öngörülebilir, daha ucuz ve test etmesi daha kolaydır. Ajanlar daha esnektir, ama daha pahalı ve daha az öngörülebilirdir. İyi bir kural şudur: **Problemi çözen en basit yapıyla başlayın.** Tek bir model çağrısı yetiyorsa iş akışı kurmayın; bir iş akışı yetiyorsa ajan kurmayın. Ajanları, adımları önceden kestirilemeyen, açık uçlu görevler için saklayın.

LangGraph'ın güzelliği, bu yelpazenin tamamını aynı araçla kurabilmenizdir: Tamamen sabit bir iş akışı, tamamen serbest bir ajan ya da (gerçek dünyada en sık rastlanan) ikisinin bir karışımı.

## 11.5 Ekosistem: LangChain, LangGraph, LangSmith

Bu kitapta kullanacağımız kütüphaneler aynı ailenin üyeleridir ve isimleri birbirine çok benzediği için karıştırılabilir:

| Ad | Ne işe yarar? | Bu kitapta |
|---|---|---|
| **LangChain** (`langchain-core`, `langchain`) | Dil modelleri, mesajlar, araçlar için ortak yapı taşları; modeller arasında ortak bir arayüz | Mesaj nesneleri, `@tool`, model çağrıları, `create_agent` |
| **langchain-anthropic** | LangChain'in Claude bağlantısı | `ChatAnthropic` |
| **LangGraph** | Durumlu, çok adımlı, döngüsel uygulamaları graf olarak kurma ve çalıştırma çerçevesi | Kitabın İkinci Kısmı'nın tamamı |
| **LangSmith** | Uygulamaları izleme, hata ayıklama ve değerlendirme platformu (ayrı, isteğe bağlı bir hizmet) | 20. bölümde kısaca |

Kısacası: LangChain parçaları verir, LangGraph bu parçaları bir grafa dizip yönetir, LangSmith ise olup biteni gözlemlemenizi sağlar. Aynı işi gören açık kaynaklı bir platform olan Langfuse'u da 20. bölümde kendi bilgisayarımıza kurup kullanacağız.

> **Neden graf?** 5. bölümün sonunda adımları bir listeye dizip sırayla çalıştırmıştık. Ama gerçek ajanlar düz bir çizgide ilerlemez: Koşullara göre dallanır ("araç gerekiyor mu?"), döngüye girer ("görev bitene kadar tekrarla"), paralel kollara ayrılır ve tekrar birleşir. Bu tür akışları ifade etmenin en doğal yolu bir **graftır**: adımlar **düğüm**, aralarındaki geçişler **kenar**. LangGraph'ın adı buradan gelir.

## 11.6 Claude'a erişim

Claude'u kendi kodunuzdan kullanmak için bir **Claude Console** hesabına ihtiyacınız var. Console, Anthropic'in geliştiriciler için sunduğu yönetim panelidir; API kullanımınızı, faturalarınızı ve anahtarlarınızı buradan yönetirsiniz. claude.ai'deki sohbet hesabından ayrı bir hesaptır. API kullanımı token başına ücretlendirilir ve kitaptaki örneklerin maliyeti çok düşüktür.

Kodunuzun Claude'a "ben yetkiliyim" diyebilmesi için bir **kimlik bilgisine** (credential) ihtiyacı vardır. İki yol var.

### Yol 1: `ant` ile tarayıcıdan oturum açmak (önerilen)

Anthropic'in komut satırı aracı **`ant`**, tarayıcı üzerinden oturum açmanızı sağlar; bir anahtar oluşturup saklamanız gerekmez. Kurmak için:

```bash
$ curl -fsSL https://platform.claude.com/install/ant.sh | sh     # macOS, Linux, Windows'ta WSL
$ brew install anthropics/tap/ant                                 # ya da macOS'ta Homebrew ile
```

Kurulumdan sonra oturum açın:

```bash
$ ant auth login
```

Komut bir tarayıcı sekmesi açar; Claude Console hesabınızla giriş yapıp (hesabınız yoksa orada oluşturabilirsiniz) bir çalışma alanı seçersiniz. Kimlik bilgileri bilgisayarınızda saklanır ve kodunuz onları otomatik olarak bulur.

### Yol 2: API anahtarı

Alternatif olarak bir **API anahtarı** (API key) oluşturabilirsiniz. API anahtarı, kodunuzun kimliğini kanıtlayan gizli bir metindir:

1. Claude Console'a (platform.claude.com) giriş yapın.
2. **API keys** sayfasını açın ve **Create key** düğmesine tıklayın.
3. Anahtarı kopyalayın. Console onu yalnızca bir kez gösterir.
4. Anahtarı bir **ortam değişkenine** atayın. Ortam değişkenleri, işletim sisteminin programlara aktardığı adlandırılmış ayarlardır:

```bash
$ export ANTHROPIC_API_KEY="sk-ant-..."          # macOS / Linux
$ $env:ANTHROPIC_API_KEY = "sk-ant-..."          # Windows PowerShell
```

Bu komut yalnızca o terminal penceresi için geçerlidir. Kalıcı hâle getirmek için kabuğunuzun başlangıç dosyasına (`~/.zshrc`, `~/.bashrc`) ya da Windows'un "Ortam Değişkenleri" ayarlarına ekleyebilirsiniz.

> **Güvenlik uyarısı:** API anahtarınızı **asla** kodun içine yazmayın, ekran görüntüsünde paylaşmayın ya da bir kod deposuna (GitHub gibi) göndermeyin. Anahtarınızı ele geçiren biri, sizin hesabınızdan harcama yapabilir. Anahtarı her zaman ortam değişkeninden okutun. Bir anahtarın sızdığından şüphelenirseniz Console'dan hemen iptal edin.

### Kurulum

Kitabın kod deposunu `uv sync` ile kurduysanız gerekli paketler hazırdır. Kendi projenizde ise şu iki paketi eklemeniz yeterli:

```bash
$ uv add langchain-anthropic langgraph
```

## 11.7 İlk çağrı

**Dosya:** `kod/bolum11/ilk_cagri.py`

```python
from langchain_anthropic import ChatAnthropic

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

yanit = model.invoke("Python'u bir cümleyle, bir çocuğa anlatır gibi tanıt.")

print(yanit.text)
print("---")
print(f"Yanıtın tipi: {type(yanit).__name__}")
print(f"Kullanılan token: {yanit.usage_metadata['input_tokens']} girdi, "
      f"{yanit.usage_metadata['output_tokens']} çıktı")
print(f"Durma sebebi: {yanit.response_metadata['stop_reason']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Python, bilgisayarına konuşmak için öğretilen, adını bir yılandan alan ve istediğin şeyi adım adım anlatmanı isteyen çok sabırlı bir sihirli dildir.
---
Yanıtın tipi: AIMessage
Kullanılan token: 40 girdi, 42 çıktı
Durma sebebi: end_turn
```

Sadece üç satırlık bir kod, ama perde arkasında çok şey oluyor:

- **`ChatAnthropic(...)`** Claude'a bağlanan bir model nesnesi oluşturur. `model` hangi Claude modelinin kullanılacağını, `max_tokens` ise yanıtın en fazla kaç token olabileceğini belirler. Bu sınır bir güvenlik önlemidir; yanıt bu sınıra ulaşırsa yarıda kesilir. Kimlik bilginizi parametre olarak vermediğimize dikkat edin: `ChatAnthropic`, `ant auth login` ile açtığınız oturumu ya da `ANTHROPIC_API_KEY` ortam değişkenini kendisi bulur.
- **`model.invoke(...)`** modele bir istek gönderir ve yanıtı bekler. "Invoke", "çağırmak" demektir; LangChain ve LangGraph'taki hemen her nesnenin bir `invoke` metodu vardır. Burada düz bir metin verdik; LangChain onu bir kullanıcı mesajına çevirdi.
- Yanıt, bir **`AIMessage`** nesnesidir: modelin ürettiği asistan mesajı. Yanıtın metnine **`.text`** ile ulaşırız.
- **`usage_metadata`** kaç token harcandığını, **`response_metadata`** ise yanıtla ilgili diğer bilgileri içerir. `stop_reason` (durma sebebi) önemlidir: `end_turn` modelin yanıtını doğal olarak bitirdiği, `max_tokens` sınıra takılıp kesildiği, `tool_use` bir araç istediği anlamına gelir.

> **`.text` ile `.content` farkı:** Bir `AIMessage`'ın `.content` özelliği her zaman düz bir metin olmayabilir. Claude Opus 5.5 gibi modeller yanıt vermeden önce "düşünür" (adaptive thinking) ve yanıtları metin, düşünce ve araç çağrısı gibi farklı türde **içerik bloklarından** oluşan bir liste olabilir. `.text` özelliği bu blokların içinden yalnızca metin kısımlarını birleştirip size verir. Yanıtın metnine ihtiyacınız olduğunda her zaman `.text` kullanın.

## 11.8 Mesajlarla sohbet

LangChain'de her mesaj rolü bir sınıfla temsil edilir: `SystemMessage`, `HumanMessage` (kullanıcı), `AIMessage` (asistan) ve birazdan göreceğimiz `ToolMessage` (araç sonucu). Hepsi ortak bir `BaseMessage` sınıfından türer (7. bölümdeki kalıtımı hatırlayın). Bir sohbet, bu nesnelerden oluşan bir listedir:

**Dosya:** `kod/bolum11/mesajlar.py`

```python
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

sistem = SystemMessage(
    "Sen bir Türk mutfağı uzmanısın. Yanıtların en fazla iki cümle olsun."
)

# 1) Tek bir soru
sohbet = [sistem, HumanMessage("Benim adım Elif. Menemen için ne gerekir?")]
yanit1 = model.invoke(sohbet)
print(f"Asistan: {yanit1.text}\n")

# 2) Modelin yanıtını sohbete ekleyip devam ediyoruz
sohbet.append(yanit1)
sohbet.append(HumanMessage("Peki soğan koymalı mıyım? Ayrıca adımı hatırlıyor musun?"))
yanit2 = model.invoke(sohbet)
print(f"Asistan: {yanit2.text}\n")

# 3) Geçmişi göndermezsek model hiçbir şey hatırlamaz
yanit3 = model.invoke([sistem, HumanMessage("Adımı hatırlıyor musun?")])
print(f"Asistan (geçmişsiz): {yanit3.text}\n")

print(f"Sohbette {len(sohbet)} mesaj var: {[type(m).__name__ for m in sohbet]}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Asistan: Merhaba Elif! Menemen için yumurta, domates, yeşil biber, sıvı yağ, tuz ve isteğe bağlı beyaz peynir gerekir. İstersen sana adım adım tarifi de anlatabilirim.

Asistan: Evet, Elif; geleneksel İzmir menemenine soğan konur ama bazı yörelerde soğanlı, bazılarında soğansız yapılır — damak zevkine kalmış. Evet, adını hatırlıyorum: Elif! 😊

Asistan (geçmişsiz): Merhaba! Daha önce konuştuğumuz bir sohbet geçmişimiz yok, bu yüzden adınızı henüz bilmiyorum. Ama söylerseniz memnuniyetle hatırlarım! 😊

Sohbette 4 mesaj var: ['SystemMessage', 'HumanMessage', 'AIMessage', 'HumanMessage']
```

Bu örnek, 11.2'de anlattığımız "model hafızasızdır" ilkesini gözler önüne seriyor:

- İkinci soruda model adınızı hatırladı. Ama bu bir hafıza değil: `sohbet` listesine önceki soruyu ve modelin yanıtını (`yanit1`) ekleyip **listenin tamamını** tekrar gönderdik. Model adı, kendisine okutulan geçmişten okudu.
- Üçüncü çağrıda geçmişi göndermedik. Model adınızı bilmiyordu; çünkü onun açısından bu, yepyeni bir konuşmaydı.
- Sistem mesajı her istekte başa konuyor ve modelin davranışını belirliyor (kısa yanıtlar, mutfak uzmanı).

Bu "listeye ekle ve tamamını gönder" işini her seferinde elle yapmak, uygulama büyüdükçe karmaşıklaşır. 13. bölümde LangGraph'ın bunu sizin yerinize nasıl yaptığını göreceğiz.

> **Kısayol:** LangChain, mesajları `("system", "...")`, `("human", "...")` gibi demetler olarak yazmanıza da izin verir: `model.invoke([("system", "Kısa yanıt ver."), ("human", "Merhaba")])`. Belgelerde ve örneklerde bu yazımı sık göreceksiniz.

## 11.9 Akış

9\. bölümde akışın kullanıcı deneyimi için önemini konuşmuştuk. Bir modelin yanıtını parça parça almak için `invoke` yerine `stream` kullanırsınız. `stream` bir üreteç döndürür; her parça bir mesaj parçasıdır (`AIMessageChunk`):

**Dosya:** `kod/bolum11/akis.py`

```python
from langchain_anthropic import ChatAnthropic

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

parca_sayisi = 0
for parca in model.stream("Sonbaharı anlatan üç dizelik kısa bir şiir yaz."):
    print(parca.text, end="", flush=True)
    parca_sayisi += 1
print()
print(f"({parca_sayisi} parça hâlinde geldi)")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Yapraklar sarıya bürünüp dökülür dalından,
Rüzgâr eserken taşınrak bir melodiyle yoldan,
Toprak soğur, güneş uzaktan bakar eksik bir dualdan.
(57 parça hâlinde geldi)
```

Kendi bilgisayarınızda çalıştırdığınızda şiirin ekranda dizeler hâlinde belirdiğini göreceksiniz. Asenkron kodda aynı işi `async for parca in model.astream(...)` ile yaparsınız.

## 11.10 Yapılandırılmış çıktı

Bir modelin serbest metin yanıtı insanlar için idealdir, ama programlar için zahmetlidir. Bir müşteri e-postasının kategorisini öğrenmek istiyorsanız, "Bu e-posta büyük ihtimalle bir iade talebi gibi görünüyor..." diye başlayan bir paragraf yerine doğrudan `"iade"` değerini almak istersiniz. 8. bölümde öğrendiğiniz Pydantic modelleri burada devreye girer:

**Dosya:** `kod/bolum11/yapisal_cikti.py`

```python
from typing import Literal

from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field


class EpostaAnalizi(BaseModel):
    """Bir müşteri e-postasının yapılandırılmış özeti."""

    konu: str = Field(description="E-postanın konusu, en fazla 6 kelime")
    kategori: Literal["fatura", "teknik", "iade", "diğer"] = Field(
        description="iade: ürün iadesi ya da değişim talepleri; teknik: kurulum ve kullanım sorunları"
    )
    aciliyet: int = Field(ge=1, le=5, description="1 (düşük) ile 5 (çok acil) arası")
    musteri_adi: str | None = Field(description="Metinde geçiyorsa müşterinin adı")


model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
analizci = model.with_structured_output(EpostaAnalizi, method="json_schema")

eposta = """Merhaba, ben Kemal Arslan. Dün aldığım kulaklığın sol tarafı hiç ses
vermiyor. Yarın yurt dışına çıkacağım ve kulaklığa çok ihtiyacım var. Bugün içinde
değişim ya da iade yapabilir misiniz? Acil dönüş bekliyorum."""

analiz = analizci.invoke(f"Şu e-postayı analiz et:\n\n{eposta}")

print(type(analiz).__name__)
print(f"Konu     : {analiz.konu}")
print(f"Kategori : {analiz.kategori}")
print(f"Aciliyet : {analiz.aciliyet}/5")
print(f"Müşteri  : {analiz.musteri_adi}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
EpostaAnalizi
Konu     : Ürün Arızası / Değişim Talebi
Kategori : iade
Aciliyet : 5/5
Müşteri  : Kemal Arslan
```

`model.with_structured_output(EpostaAnalizi, method="json_schema")`, modeli öyle bir şekilde sarar ki yanıt her zaman bu şemaya uyan bir JSON olur ve size doğrulanmış bir `EpostaAnalizi` nesnesi olarak döner. `method="json_schema"`, Claude'un yerleşik **yapılandırılmış çıktı** özelliğini kullanır: Model, şemanın dışına çıkan bir yanıt üretemez.

Burada istem mühendisliğinin ince bir dersi saklı. Bu örneği ilk yazdığımda `kategori` alanının açıklaması yoktu ve model, bir değişim talebini "diğer" olarak sınıflandırdı. Çünkü "iade" kelimesinin değişim taleplerini de kapsayıp kapsamadığını bilmiyordu. `Field(description="iade: ürün iadesi ya da değişim talepleri; ...")` açıklamasını ekleyince doğru kategoriyi seçti. **Şemadaki alan açıklamaları, modele verdiğiniz talimatlardır.** Bir insana anlatır gibi açık yazın.

> **Not:** `with_structured_output`'ın varsayılan yöntemi, yanıtı bir araç çağrısı olarak zorlamaya dayanır. Claude Opus 5.5 gibi yeni modeller zorunlu araç çağrısını desteklemediği için bu kitapta her zaman `method="json_schema"` kullanacağız.

## 11.11 Araç isteği

Son olarak, modele bir araç verip ne yaptığına bakalım. Henüz aracı çalıştırmayacağız; yalnızca modelin isteğini inceleyeceğiz:

**Dosya:** `kod/bolum11/arac_istegi.py`

```python
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool


@tool
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin anlık hava durumunu döndürür."""
    return f"{sehir}: 18°C, parçalı bulutlu"


model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
araclarla_model = model.bind_tools([hava_durumu])

yanit = araclarla_model.invoke("Bugün İzmir'de şemsiye almalı mıyım?")

print(f"Metin: {yanit.text!r}")
print(f"Araç çağrıları: {len(yanit.tool_calls)}")
for cagri in yanit.tool_calls:
    print(f"  ad        : {cagri['name']}")
    print(f"  argümanlar: {cagri['args']}")
    print(f"  kimlik    : {'(var)' if cagri['id'] else '(yok)'}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Metin: ''
Araç çağrıları: 1
  ad        : hava_durumu
  argümanlar: {'sehir': 'İzmir'}
  kimlik    : (var)
```

- `@tool` dekoratörü (LangChain'den gelir), sıradan bir Python fonksiyonunu araca dönüştürür. Fonksiyonun adını, belgeleme dizesini ve tip ipuçlarını okuyarak modele gönderilecek tanımı oluşturur. 9. bölümdeki kayıt defteri örneğimizin profesyonel hâli.
- `model.bind_tools([hava_durumu])`, bu araç tanımlarını her isteğe ekleyen yeni bir model nesnesi döndürür.
- Model "İzmir'de şemsiye almalı mıyım?" sorusunu yanıtlamak için hava durumunu bilmesi gerektiğine karar verdi ve bir araç çağrısı istedi. Yanıtın metni boş (ya da kısa bir açıklama), asıl bilgi `tool_calls` listesinde: aracın adı, modelin şemaya uygun olarak ürettiği argümanlar ve bu çağrıya verilmiş benzersiz bir kimlik. Bu kimlik, aracın sonucunu modele geri verirken "bu sonuç, şu isteğin cevabıdır" demek için kullanılır.

Fark ettiyseniz, şemsiye sorusunun cevabını henüz alamadık. Model bir istekte bulundu ve durdu; çünkü aracı çalıştırmak ve sonucu geri vermek **bizim** işimiz. Bu "iste → çalıştır → sonucu ver → tekrar sor" döngüsünü kurmak ise tam olarak LangGraph'ın işi. 15. bölümde bu döngüyü önce elle, sonra hazır araçlarla kuracağız.

## 11.12 Hatalar, sınırlar ve maliyet

Gerçek bir servisle konuşan her program gibi, model çağrıları da başarısız olabilir. Bilmeniz gereken birkaç durum:

- **Geçici hatalar.** Servis anlık olarak yoğun olabilir (`429` hız sınırı ya da `529` aşırı yük hataları) ya da ağ bağlantısı kopabilir. `ChatAnthropic` bu tür hatalarda isteği kendiliğinden birkaç kez yeniden dener (`max_retries` parametresi, varsayılanı 2). Daha uzun soluklu ve çökmelere dayanıklı yeniden deneme için Temporal'ı kullanacağız.
- **Kimlik hataları.** `401` hatası kimlik bilginizin geçersiz ya da süresinin dolmuş olduğunu gösterir. `ant auth login` ile yeniden oturum açın ya da anahtarınızı kontrol edin.
- **Reddetme.** Model, güvenlik sınıflandırıcılarının uygunsuz bulduğu bir isteği reddedebilir. Bu durumda bir hata fırlatılmaz; yanıt normal gelir ama `stop_reason` değeri `refusal` olur. Bu yüzden önemli işlerde `stop_reason`'ı kontrol etmek iyi bir alışkanlıktır. Claude API, böyle bir durumda isteği sunucu tarafında otomatik olarak uygun bir **yedek modelle** (fallback) yeniden yanıtlayan bir özellik sunar. Açmak için iki ayar yeterli:

**Dosya:** `kod/bolum11/yedek_model.py`

```python
from langchain_anthropic import ChatAnthropic

# Güvenlik sınıflandırıcıları bir isteği reddederse, Claude API isteği
# otomatik olarak uygun bir yedek modelle yeniden yanıtlar.
model = ChatAnthropic(
    model="claude-opus-5-5",
    max_tokens=16000,
    betas=["server-side-fallback-2026-07-01"],
    model_kwargs={"fallbacks": "default"},
)

yanit = model.invoke("Fotosentezi tek cümleyle açıkla.")
print(yanit.text)
print(f"Durma sebebi: {yanit.response_metadata['stop_reason']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Fotosentez, bitkilerin ve bazı mikroorganizmaların güneş ışığını kullanarak karbondioksit ile suyu glikoz (şeker) ve oksijene dönüştürdüğü, ışık enerjisinin kimyasal enerjiye çevrildiği hayati bir süreçtir.
Durma sebebi: end_turn
```

`betas` listesi, henüz deneme aşamasındaki (beta) bir özelliği kullanmak istediğinizi bildirir; `model_kwargs` ise `ChatAnthropic`'in kendi parametresi olmayan ayarları API'ye olduğu gibi iletir. `"default"` değeri, yedek modelin seçimini Claude API'ye bırakır. Bölümlerin geri kalanında örnekleri sade tutmak için bu iki satırı yazmayacağım; ama gerçek kullanıcılara hizmet veren uygulamalarınızda açmanızı öneririm. 29. bölümde üretim ayarlarının arasında tekrar karşımıza çıkacak.
- **Maliyet.** Her çağrı token harcar. Ajan döngüleri, kontrolsüz bırakılırsa çok sayıda çağrı yapabilir. LangGraph'ta bir grafın en fazla kaç adım çalışacağını sınırlayan bir ayar vardır (`recursion_limit`); 14. bölümde göreceğiz. Geliştirme sırasında `usage_metadata` ile harcamanızı takip etmek iyi bir alışkanlıktır.

> **Kitabın örnekleri hakkında:** Önsöz'de belirttiğim gibi, bu kitaptaki model çağrıları test edilirken kod hiç değiştirilmeden, `ANTHROPIC_BASE_URL` ortam değişkeniyle Claude'un API biçimini konuşan yerel bir modele yönlendirildi. `ChatAnthropic` bu değişkeni okur ve istekleri o adrese gönderir. Bu yüzden kitaptaki örnek çıktılardaki cümleler, sizin Claude ile alacağınız cümlelerden farklı olacaktır; akış ve yapı ise aynıdır.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `AuthenticationError` / `401` | Oturum açılmamış, anahtar yanlış ya da süresi dolmuş | `ant auth login` çalıştırın ya da `ANTHROPIC_API_KEY`'i kontrol edin |
| `ModuleNotFoundError: No module named 'langchain_anthropic'` | Paket kurulmamış | `uv add langchain-anthropic`; programı `uv run` ile çalıştırın |
| `print(yanit.content)` bir liste yazdırıyor | Yanıt birden fazla içerik bloğundan oluşuyor | `yanit.text` kullanın |
| Model önceki mesajları "unutuyor" | Model hafızasızdır; geçmiş gönderilmemiş | Sohbet geçmişini her istekte gönderin (ya da LangGraph'ın hafızasını kullanın, 16. bölüm) |
| Yanıt yarıda kesilmiş, `stop_reason` = `max_tokens` | `max_tokens` sınırı düşük | Sınırı artırın |
| Yapısal çıktıda yanlış değerler | Şemadaki alanlar belirsiz | `Field(description=...)` ile alanları açıkça tarif edin |

## Özet

- **Büyük dil modeli** (LLM), metnin devamını token token üreten devasa bir sinir ağıdır. Metni **token**'lar hâlinde işler; bir seferde görebildiği metin **bağlam penceresi** ile sınırlıdır. Bilgisi eğitim verisiyle sınırlıdır ve **halüsinasyon** görebilir.
- Konuşmalar **mesajlardan** oluşur: sistem, kullanıcı, asistan, araç. **Model hafızasızdır**; geçmiş her istekte yeniden gönderilir.
- **Araç kullanımında** model yalnızca *ister*; aracı sizin kodunuz çalıştırır ve sonucu geri verir.
- **Ajan** = model + araçlar + döngü + hafıza; yolu model çizer. **İş akışında** yolu kod çizer. En basit çözümle başlayın.
- **LangChain** yapı taşlarını, **LangGraph** bunları graf olarak yönetmeyi, **LangSmith** gözlemlemeyi sağlar.
- Claude'a erişmek için önce `ant auth login` (önerilen) ya da Console'dan bir API anahtarı ve `ANTHROPIC_API_KEY`. Anahtarları asla koda yazmayın.
- `ChatAnthropic(...).invoke(...)` bir `AIMessage` döndürür; metin için `.text`. `stream` yanıtı parça parça verir. `with_structured_output(Model, method="json_schema")` doğrulanmış Pydantic nesneleri döndürür. `bind_tools` modele araç tanıtır; isteği `tool_calls`'ta bulunur.

## Alıştırmalar

1. **Kişilik değiştirme.** Aynı soruyu ("Yapay zekâ nedir?") üç farklı sistem mesajıyla sorun: bir ilkokul öğretmeni, bir şair ve bir hukukçu. Yanıtları karşılaştırın. Sistem mesajının etkisi hakkında ne gözlemliyorsunuz?
2. **Basit sohbet döngüsü.** 3. bölümdeki komut döngüsünü temel alarak, kullanıcı "çıkış" yazana kadar devam eden bir sohbet programı yazın. Her turda kullanıcının mesajını ve modelin yanıtını bir listeye ekleyin, böylece model konuşmanın geçmişini bilsin. Her turdan sonra o ana kadar harcanan toplam token sayısını yazdırın.
3. **Tarif çıkarıcı.** Serbest metinle yazılmış bir yemek tarifinden yapılandırılmış veri çıkaran bir program yazın: yemeğin adı, kişi sayısı, malzemeler (her biri ad ve miktar içeren bir liste) ve adımlar. İç içe Pydantic modelleri kullanın.
4. **Hangi araç?** Modele üç araç tanıtın: `hava_durumu(sehir)`, `doviz_kuru(para_birimi)` ve `saat_kac(sehir)`. Farklı sorular sorup (ör. "Londra'da saat kaç?", "100 doları liraya çevir") modelin her seferinde hangi aracı hangi argümanlarla istediğini yazdırın. Hiçbir araç gerektirmeyen bir soru sorduğunuzda ne oluyor?

Çözümler: `kod/cozumler/bolum11.py`
