# Önsöz

Bir yapay zekâ asistanına "bana gelecek haftanın toplantılarını özetle, çakışanları bul ve katılımcılara yeni bir saat öner" dediğinizi düşünün. Bu cümlenin arkasında tek bir soru-cevap yoktur. Asistan önce takviminizi okur, sonra her toplantıyı inceler, çakışmaları hesaplar, uygun saatleri arar, bir taslak hazırlar, belki sizden onay ister ve en sonunda e-postaları gönderir. Bu adımlardan biri yarıda kesilirse (internet bağlantısı kopar, sunucu yeniden başlar, bir servis yanıt vermez) ne olur? Asistan her şeye baştan mı başlar? Aynı e-postayı iki kez mi gönderir? Sizin "onaylıyorum" yanıtınızı unutur mu?

Bu kitap tam olarak bu sorulara cevap veren iki aracı anlatıyor:

- **LangGraph**, bir yapay zekâ ajanının *ne yapacağını* tarif etmenizi sağlar: hangi adımlar var, hangi sırayla çalışıyorlar, hangi durumda hangi yola sapılıyor, ajan neyi hatırlıyor.
- **Temporal**, bu adımların *ne olursa olsun tamamlanmasını* sağlar: bilgisayar çökse de, ağ kopsa da, işlem günlerce sürse de kaldığı yerden devam eder.

İkisi birlikte, gerçek dünyada güvenle çalıştırabileceğiniz yapay zekâ uygulamalarının temelini oluşturur.

## Bu kitap kimin için?

Bu kitabı, **hiç programlama bilmeyen** ama bu alanı öğrenmeye kararlı biri için yazdım. Python'un ne olduğunu bilmiyorsanız sorun değil; ilk bölümde bilgisayarınıza Python kurmakla başlayacağız. Programlama biliyor ama Python bilmiyorsanız ilk kısmı hızlıca gözden geçirip ilerleyebilirsiniz. Python biliyorsanız doğrudan İkinci Kısım'dan başlayabilirsiniz; yalnızca 8, 9 ve 10. bölümlere (tip ipuçları, dekoratörler, asenkron programlama) göz atmanızı öneririm, çünkü LangGraph ve Temporal bu konulara yoğun biçimde dayanır.

Kitabın sonunda şunları yapabiliyor olacaksınız:

- Python ile rahatça program yazmak, hata mesajlarını okuyup sorunları çözmek.
- LangGraph ile araç kullanan, hafızası olan, insandan onay isteyebilen, birden fazla ajanın birlikte çalıştığı sistemler kurmak.
- Temporal ile çökmelere dayanıklı, saatler ya da günler süren iş akışları yazmak ve bunları test etmek.
- İkisini birleştirerek üretime hazır, dayanıklı bir yapay zekâ ajanı geliştirmek.

## Yolculuğun haritası

Kitap dört kısımdan oluşuyor:

| Kısım | Konu | Ne kazanacaksınız? |
|---|---|---|
| I. Python Temelleri | Bölüm 1–10 | Sıfırdan Python; LangGraph ve Temporal'ın ihtiyaç duyduğu ileri konular dahil |
| II. LangGraph | Bölüm 11–20 | Grafik tabanlı yapay zekâ ajanları kurmak, test etmek, izlemek |
| III. Temporal | Bölüm 21–26 | Dayanıklı iş akışları yazmak, test etmek |
| IV. Birlikte | Bölüm 27–29 | İkisini birleştirmek, bitirme projesi, üretime çıkış |

Sonda üç ek var: bir **terimler sözlüğü**, sık karşılaşılan sorunlar için bir **sorun giderme rehberi** ve öğrenmeye devam etmek için **kaynaklar**.

## Bu kitap nasıl okunmalı?

Programlama, bisiklet sürmeye benzer: Okuyarak öğrenilmez, yaparak öğrenilir. Bu yüzden size en önemli tavsiyem şu: **Örnekleri kendi elinizle yazın.** Kopyalayıp yapıştırmak cazip gelecektir; ama parmaklarınızın kodu yazması, beyninizin onu anlamasının en kısa yoludur. Yazarken hata yapacaksınız, ve bu iyi bir şey: Her hata mesajı size bir şey öğretir.

Her bölümün sonunda bir **Özet** ve birkaç **Alıştırma** bulacaksınız. Alıştırmaları atlamayın; çözümleri kitabın kod deposunda, `kod/cozumler/` klasöründe. Önce kendiniz deneyin, takılırsanız çözüme bakın.

## Kitaptaki gösterimler

Kodlar bu şekilde gösterilir. Kodun üstünde, dosyanın kitabın kod deposundaki yeri yazar:

**Dosya:** `kod/bolum01/merhaba.py`

```python
print("Merhaba, dünya!")
```

Programı çalıştırdığınızda ekranda göreceğiniz çıktı ise ayrı bir blokta, "Çıktı" başlığıyla verilir:

*Çıktı:*

```text
Merhaba, dünya!
```

Satır başında `>>>` işareti olan kodlar, Python'un **etkileşimli kabuğuna** (bunu 1. bölümde öğreneceksiniz) yazılan komutlardır. Altlarındaki satır, Python'un verdiği yanıttır:

```python
>>> 2 + 3
5
```

Terminale (komut satırına) yazılan komutlar `$` işaretiyle başlar. `$` işaretini siz yazmazsınız; o, "burası komut satırı" demektir:

```bash
$ uv run merhaba.py
```

Bir terim ilk kez geçtiğinde **kalın** yazılır, İngilizce karşılığı parantez içinde verilir ve hemen açıklanır. Terimlerin İngilizcelerini öğrenmeniz önemli, çünkü hata mesajları, belgeler ve internetteki kaynakların neredeyse tamamı İngilizcedir. Tüm terimleri Ek A'daki sözlükte de bulabilirsiniz.

> **Not:** Bu şekilde kutu içinde verilen metinler, ana akışı bölmemek için ayrılmış ek bilgiler, uyarılar ve ipuçlarıdır.

## Örnekler gerçekten çalışıyor mu?

Evet. Bu kitaptaki her kod dosyası yazım sırasında çalıştırıldı ve kitapta gördüğünüz çıktılar, o çalıştırmaların kaydedilmiş gerçek çıktılarıdır. Kitabın kod deposunda bunu sizin de yapabilmeniz için bir araç var: `araclar/kontrol.py`, bütün örnekleri çalıştırır ve sonuçlarını raporlar.

Yalnızca bir istisna var: Yapay zekâ modeline bağlanan örneklerin çıktısı her çalıştırmada değişir; dil modelleri aynı soruya her seferinde biraz farklı cümlelerle yanıt verir. Bu örnekleri test ederken kodun tek bir satırını bile değiştirmedim; yalnızca bir ortam değişkeniyle (`ANTHROPIC_BASE_URL`), Claude'un kullandığı API biçimini birebir konuşan, bilgisayarımda çalışan açık kaynaklı bir dil modeline yönlendirdim. Böylece araç çağırma, yapısal çıktı, akış gibi bütün özellikler gerçek bir modelle sınandı. Bu tür çıktıların üstünde bunu hatırlatan bir not göreceksiniz. Aynı kodu kendi Claude hesabınızla çalıştırdığınızda akış aynı olacak, cümleler farklılaşacaktır.

Yapay zekâ uygulamalarını, her seferinde gerçek bir modele bağlanmadan, önceden hazırlanmış yanıtlar veren **sahte modellerle** test etmeyi de 20. bölümde öğreneceksiniz; bu, profesyonel projelerin vazgeçilmez tekniklerinden biridir.

## Kullanılan sürümler

Yazılım dünyası hızlı değişir. Bu kitaptaki kodlar aşağıdaki sürümlerle test edildi:

| Yazılım | Sürüm |
|---|---|
| Python | 3.13 |
| LangGraph | 1.3.5 |
| LangChain / LangChain Core | 1.7.0 / 1.9.5 |
| langchain-anthropic | 1.9.1 |
| Temporal Python SDK (`temporalio`) | 1.38.0 |
| `temporalio-langgraph` | 1.0.0 |
| Pydantic | 2.14.4 |
| Temporal CLI | 1.11.0 |
| pytest / pytest-asyncio | 9.2.0 / 1.5.0 |
| langgraph-checkpoint-postgres, psycopg, cryptography (yalnızca 29. bölüm) | 3.3.0, 3.3.10, 51.0.1 |
| Langfuse sunucusu / `langfuse` Python kütüphanesi (20. ve 29. bölüm) | 4.101.0 / 5.3.0 |
| Docker / Docker Compose (20. bölüm) | 29.9.2 / 5.6.1 |
| uv | 0.13 |

Daha yeni sürümlerde küçük farklar görebilirsiniz. Böyle bir durumda kitabın kod deposundaki `pyproject.toml` dosyası, yukarıdaki sürümleri birebir kurmanızı sağlar (nasıl yapılacağını 1. bölümde göreceksiniz).

## Neye ihtiyacınız var?

- Windows, macOS ya da Linux çalıştıran bir bilgisayar. Güçlü olması gerekmez.
- İnternet bağlantısı (kurulumlar için).
- Biraz sabır ve merak.
- İkinci Kısım'daki yapay zekâ örnekleri için bir **Claude API** hesabı. API kullanımı ücretlidir ama örneklerin maliyeti çok düşüktür; 11. bölümde hesabı nasıl açacağınızı anlatacağım. Hesabınız olmasa da kitabın büyük bölümünü takip edebilirsiniz: LangGraph'ın temel kavramları, test teknikleri ve Temporal bölümlerinin tamamı API hesabı gerektirmez.
- 20\. ve 29. bölümlerdeki Langfuse örnekleri için ücretsiz **Docker** ve 5 GB kadar boş disk alanı. Kurulumu 20. bölümde anlatıyorum; bu örnekleri atlarsanız kitabın geri kalanı etkilenmez.

Hazırsanız, başlayalım.
