# Bölüm 9: Dekoratörler, Üreteçler ve Bağlam Yöneticileri

Bu bölümde Python'un üç ileri özelliğini öğreneceğiz. Üçü de ilk bakışta "büyücülük" gibi görünür; ama aslında şimdiye kadar öğrendiğiniz fonksiyon ve sınıf kavramlarının akıllıca birer uygulamasıdır. Üçü de LangGraph ve Temporal kodunda her yerde karşınıza çıkacak:

- **Dekoratörler** (`@...`): Bir fonksiyonu değiştirmeden ona yeni yetenekler eklemek. LangChain'in `@tool`'u, Temporal'ın `@workflow.defn` ve `@activity.defn`'i birer dekoratördür.
- **Üreteçler** (`yield`): Değerleri tek seferde değil, istendikçe üretmek. Yapay zekâ modelinin yanıtını kelime kelime ekrana akıtmak (streaming) bu fikre dayanır.
- **Bağlam yöneticileri** (`with`): Bir işin başında hazırlık, sonunda temizlik yapılmasını garanti etmek. Temporal'da bir işçiyi (worker) çalıştırırken kullanacağız.

## 9.1 Dekoratörler

### Fonksiyon döndüren fonksiyonlar

Dekoratörleri anlamak için önce bir adım geri gidelim. 5. bölümde fonksiyonların birer değer olduğunu, başka fonksiyonlara argüman olarak verilebileceklerini görmüştük. Bir fonksiyon, başka bir fonksiyonu **döndürebilir** de:

```python
>>> def carpan_uret(carpan):
...     def carp(sayi):
...         return sayi * carpan
...     return carp
...
>>> iki_kati = carpan_uret(2)
>>> uc_kati = carpan_uret(3)
>>> iki_kati(10)
20
>>> uc_kati(10)
30
```

`carpan_uret`, her çağrıldığında yeni bir `carp` fonksiyonu oluşturup döndürüyor. İlginç olan şu: `carpan_uret` çoktan bitmiş olmasına rağmen, döndürdüğü `carp` fonksiyonu `carpan` değerini **hatırlıyor**. `iki_kati` 2'yi, `uc_kati` 3'ü hatırlıyor. Kendisini oluşturan ortamdaki değişkenleri hatırlayan bu tür fonksiyonlara **kapanış** (closure) denir.

### İlk dekoratörünüz

Şimdi bu fikri bir adım ileri taşıyalım: Bir fonksiyonu **alıp**, onu saran yeni bir fonksiyon **döndüren** bir fonksiyon yazalım. Saran fonksiyon, asıl fonksiyonu çağırmadan önce ve sonra ek işler yapabilir. İşte buna **dekoratör** (decorator) denir:

**Dosya:** `kod/bolum09/kayit_dekoratoru.py`

```python
import functools


def kayit_tut(fonksiyon):
    """Fonksiyonun her çağrısını ve sonucunu ekrana yazan bir dekoratör."""

    @functools.wraps(fonksiyon)
    def sarmalayici(*args, **kwargs):
        print(f"-> {fonksiyon.__name__} çağrılıyor: args={args}, kwargs={kwargs}")
        sonuc = fonksiyon(*args, **kwargs)
        print(f"<- {fonksiyon.__name__} sonucu: {sonuc!r}")
        return sonuc

    return sarmalayici


@kayit_tut
def kdv_ekle(tutar, oran=0.20):
    """KDV hariç tutara KDV ekler."""
    return round(tutar * (1 + oran), 2)


@kayit_tut
def selamla(ad):
    """Kişiyi selamlar."""
    return f"Merhaba {ad}!"


kdv_ekle(100)
kdv_ekle(250, oran=0.10)
selamla("Zeynep")
print(f"Ad: {kdv_ekle.__name__}, açıklama: {kdv_ekle.__doc__}")
```

*Çıktı:*

```text
-> kdv_ekle çağrılıyor: args=(100,), kwargs={}
<- kdv_ekle sonucu: 120.0
-> kdv_ekle çağrılıyor: args=(250,), kwargs={'oran': 0.1}
<- kdv_ekle sonucu: 275.0
-> selamla çağrılıyor: args=('Zeynep',), kwargs={}
<- selamla sonucu: 'Merhaba Zeynep!'
Ad: kdv_ekle, açıklama: KDV hariç tutara KDV ekler.
```

Ne olduğunu adım adım izleyelim:

1. `kayit_tut`, bir `fonksiyon` alıyor ve içinde `sarmalayici` adında yeni bir fonksiyon tanımlıyor.
2. `sarmalayici`, `*args, **kwargs` ile her türlü argümanı kabul ediyor (5. bölüm), önce bir kayıt yazıyor, sonra asıl fonksiyonu aynı argümanlarla çağırıyor, sonucu yazıyor ve döndürüyor.
3. `kayit_tut`, `sarmalayici`'yı döndürüyor.
4. `@kayit_tut` satırı ise şunun kısaltmasıdır:

```python
def kdv_ekle(tutar, oran=0.20):
    ...
kdv_ekle = kayit_tut(kdv_ekle)
```

Yani `@` işareti, "aşağıdaki fonksiyonu tanımladıktan hemen sonra onu bu dekoratörden geçir ve aynı adla sakla" demektir. Artık `kdv_ekle` adı, asıl fonksiyonu değil, onu saran `sarmalayici`'yı gösteriyor. `kdv_ekle(100)` çağrıldığında önce sarmalayıcı çalışıyor, o da asıl fonksiyonu çağırıyor.

Dekoratörün güzelliği şurada: `kdv_ekle` ve `selamla` fonksiyonlarının kodlarına tek bir satır bile eklemedik, ama ikisi de kayıt tutma yeteneği kazandı. Aynı dekoratörü yüzlerce fonksiyona uygulayabilirsiniz.

`@functools.wraps(fonksiyon)` satırı ise küçük ama önemli bir detay: Sarmalayıcıya, sardığı fonksiyonun adını ve belgeleme dizesini kopyalar. Bu olmasaydı çıktının son satırında `kdv_ekle.__name__` için `sarmalayici` görürdük. Kendi dekoratörlerinizde her zaman kullanın.

### Argüman alan dekoratörler

6\. bölümde yazdığımız yeniden deneme mantığını hatırlıyor musunuz? Onu bir dekoratöre dönüştürelim. Ama bu sefer deneme hakkını ayarlanabilir yapmak istiyoruz: `@tekrar_dene(deneme_hakki=5)`. Argüman alan bir dekoratör için bir katman daha gerekir:

**Dosya:** `kod/bolum09/tekrar_dene.py`

```python
import functools
import time


class GeciciHata(Exception):
    pass


def tekrar_dene(deneme_hakki=3, bekleme=0.1):
    """Geçici hatalarda fonksiyonu yeniden deneyen dekoratörü üretir."""

    def dekorator(fonksiyon):
        @functools.wraps(fonksiyon)
        def sarmalayici(*args, **kwargs):
            sure = bekleme
            for deneme in range(1, deneme_hakki + 1):
                try:
                    return fonksiyon(*args, **kwargs)
                except GeciciHata as hata:
                    if deneme == deneme_hakki:
                        raise
                    print(f"  [{fonksiyon.__name__}] {deneme}. deneme başarısız ({hata}), tekrar...")
                    time.sleep(sure)
                    sure *= 2

        return sarmalayici

    return dekorator


cagri_sayisi = 0


@tekrar_dene(deneme_hakki=5)
def dosya_indir(adres):
    """İlk iki denemede başarısız olan bir indirme işlemini taklit eder."""
    global cagri_sayisi
    cagri_sayisi += 1
    if cagri_sayisi <= 2:
        raise GeciciHata("bağlantı zaman aşımına uğradı")
    return f"{adres} indirildi"


print(dosya_indir("https://ornek.com/rapor.pdf"))
```

*Çıktı:*

```text
  [dosya_indir] 1. deneme başarısız (bağlantı zaman aşımına uğradı), tekrar...
  [dosya_indir] 2. deneme başarısız (bağlantı zaman aşımına uğradı), tekrar...
https://ornek.com/rapor.pdf indirildi
```

Üç katmanlı yapıyı şöyle okuyun:

- `tekrar_dene(deneme_hakki=5)` çağrısı, ayarları hatırlayan bir **dekoratör** döndürür.
- O dekoratör `dosya_indir` fonksiyonunu alır ve bir **sarmalayıcı** döndürür.
- Sarmalayıcı, her çağrıda asıl fonksiyonu yeniden deneme mantığıyla çalıştırır.

Yani `@tekrar_dene(deneme_hakki=5)` satırı, `dosya_indir = tekrar_dene(deneme_hakki=5)(dosya_indir)` ile aynıdır. İlk okuyuşta başınızı döndürebilir; endişelenmeyin. Bu kitapta dekoratör *yazmanız* nadiren gerekecek, ama hazır dekoratörleri sürekli *kullanacaksınız*. Önemli olan, `@` gördüğünüzde "bu fonksiyon, bir başka fonksiyondan geçirilip zenginleştiriliyor" diye düşünebilmeniz.

### Kayıt defteri dekoratörleri

Dekoratörlerin bir başka yaygın kullanımı, fonksiyonu sarmak yerine onu bir yere **kaydetmektir**. Fonksiyon değişmez, ama bir kütüphane onun varlığından haberdar olur:

**Dosya:** `kod/bolum09/arac_kaydi.py`

```python
import inspect

ARACLAR = {}


def arac(fonksiyon):
    """Fonksiyonu araç kayıt defterine ekler; fonksiyonun kendisini değiştirmez."""
    ARACLAR[fonksiyon.__name__] = {
        "fonksiyon": fonksiyon,
        "aciklama": inspect.getdoc(fonksiyon),
        "parametreler": {
            ad: parametre.annotation.__name__
            for ad, parametre in inspect.signature(fonksiyon).parameters.items()
        },
    }
    return fonksiyon


@arac
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin hava durumunu döndürür."""
    return f"{sehir}: 18°C, parçalı bulutlu"


@arac
def doviz_cevir(miktar: float, para_birimi: str) -> str:
    """Türk lirası tutarını verilen para birimine çevirir."""
    kurlar = {"USD": 0.025, "EUR": 0.023}
    return f"{miktar} TL = {miktar * kurlar[para_birimi]:.2f} {para_birimi}"


# Bir "model", hangi araçların var olduğunu ve ne işe yaradığını görebilir:
for ad, bilgi in ARACLAR.items():
    print(f"{ad}{bilgi['parametreler']}: {bilgi['aciklama']}")

# ...ve adını ve argümanlarını vererek bir aracı çağırabilir:
cagri = {"ad": "doviz_cevir", "argumanlar": {"miktar": 1000, "para_birimi": "EUR"}}
secilen = ARACLAR[cagri["ad"]]["fonksiyon"]
print(secilen(**cagri["argumanlar"]))
```

*Çıktı:*

```text
hava_durumu{'sehir': 'str'}: Verilen şehrin hava durumunu döndürür.
doviz_cevir{'miktar': 'float', 'para_birimi': 'str'}: Türk lirası tutarını verilen para birimine çevirir.
1000 TL = 23.00 EUR
```

`arac` dekoratörü fonksiyonu sarmıyor; olduğu gibi geri döndürüyor. Ama döndürmeden önce onu `ARACLAR` sözlüğüne, adıyla, belgeleme dizesiyle ve parametrelerinin tipleriyle birlikte kaydediyor. `inspect` modülü, fonksiyonların imzalarını (parametrelerini) ve belgelerini çalışma anında okumaya yarar. Bölümün ikinci yarısı ise bir yapay zekâ modelinin araçlarla nasıl etkileştiğini taklit ediyor: Model önce hangi araçların olduğunu ve ne işe yaradıklarını görüyor, sonra bir aracı adı ve argümanlarıyla "çağırıyor"; biz de bu çağrıyı sözlükten bulduğumuz gerçek fonksiyona `**` ile iletiyoruz.

Bu küçük program, LangChain'in `@tool` dekoratörünün yaptığı işin bir minyatürüdür. 15. bölümde göreceğiniz gibi gerçek `@tool` da fonksiyonunuzun adını, belgeleme dizesini ve tip ipuçlarını okuyup bir araç tanımı oluşturur. Temporal'ın `@activity.defn` ve `@workflow.defn` dekoratörleri de benzer şekilde, fonksiyonlarınızı ve sınıflarınızı Temporal'ın tanıyacağı biçimde işaretler.

Python'un kendisi de birçok hazır dekoratörle gelir. Önceki bölümde `@dataclass`'ı gördünüz. Sınıflarda sıkça göreceğiniz iki tane daha var: `@property` bir metodu nitelik gibi okunabilir yapar (`hesap.bakiye()` yerine `hesap.bakiye`), `@staticmethod` ise `self` almayan metotlar tanımlar.

## 9.2 Üreteçler

### Tembel değer üretimi

Bir milyon elemanlı bir listeyi düşünün. `[x * 2 for x in range(1_000_000)]` yazdığınızda Python bir milyon sayıyı hemen hesaplar ve hepsini bellekte tutar. Peki bu sayıları yalnızca tek tek, sırayla kullanacaksanız? Ya da ilk birkaçını kullanıp gerisine hiç ihtiyaç duymayacaksanız? Hepsini önceden hesaplamak hem bellek hem zaman israfıdır.

**Üreteçler** (generators), değerleri **istendikçe**, birer birer üretir. Bir üreteç fonksiyonu, `return` yerine `yield` (ver, teslim et) kullanır:

**Dosya:** `kod/bolum09/uretecler.py`

```python
def geri_say(baslangic):
    """Başlangıçtan 1'e kadar geri sayan bir üreteç."""
    print("  (geri sayım başladı)")
    while baslangic > 0:
        yield baslangic
        baslangic -= 1
    print("  (geri sayım bitti)")


sayac = geri_say(3)
print(type(sayac))
print(next(sayac))
print(next(sayac))
print("Arada başka işler yapabiliriz...")
print(next(sayac))
try:
    next(sayac)
except StopIteration:
    print("Üreteç tükendi.")

print("for ile:")
for sayi in geri_say(2):
    print(sayi)


def sonsuz_kimlik(onek):
    """Hiç bitmeyen bir kimlik üreteci: S-1, S-2, S-3, ..."""
    numara = 1
    while True:
        yield f"{onek}-{numara}"
        numara += 1


kimlikler = sonsuz_kimlik("S")
print([next(kimlikler) for _ in range(4)])
```

*Çıktı:*

```text
<class 'generator'>
  (geri sayım başladı)
3
2
Arada başka işler yapabiliriz...
1
  (geri sayım bitti)
Üreteç tükendi.
for ile:
  (geri sayım başladı)
2
1
  (geri sayım bitti)
['S-1', 'S-2', 'S-3', 'S-4']
```

Çıktıyı dikkatle inceleyin, çünkü üreteçlerin nasıl çalıştığını mükemmel biçimde gösteriyor:

- `geri_say(3)` çağrısı fonksiyonun gövdesini **çalıştırmadı**. "(geri sayım başladı)" yazısı hemen çıkmadı. Bunun yerine bir **üreteç nesnesi** döndü (`<class 'generator'>`).
- İlk `next(sayac)` çağrısında gövde çalışmaya başladı, ilk `yield`'e kadar ilerledi, 3 değerini verdi ve **orada durakladı**. Fonksiyonun bütün durumu (yerel değişkenler, hangi satırda kaldığı) korundu.
- Her `next()` çağrısı, fonksiyonu kaldığı yerden bir sonraki `yield`'e kadar devam ettirdi. Arada başka işler yapabildik.
- Fonksiyon sona erince üreteç **tükendi**; bir sonraki `next()` çağrısı `StopIteration` istisnasını fırlattı.
- `for` döngüsü bütün bunları sizin için yapar: Her adımda `next()` çağırır ve `StopIteration` gelince sessizce durur. Aslında `for`'un listeleri, metinleri, sözlükleri dolaşabilmesinin sırrı da budur: Hepsi `next()` ile tek tek eleman verebilen nesnelerdir. Bu tür nesnelere **yinelenebilir** (iterable) denir.
- `sonsuz_kimlik` hiç bitmeyen bir döngü içeriyor, ama bu bir sorun değil: Üreteç yalnızca istenen kadar değer üretir. İlk dördünü istedik, dördünü üretti.

Bu özellik, üreteçleri **durdurulup sürdürülebilen fonksiyonlar** olarak düşünmemizi sağlar. Bir sonraki bölümde göreceğimiz asenkron fonksiyonlar da benzer bir "dur ve devam et" fikrine dayanır.

### Üreteç ifadeleri

Comprehension'ları köşeli parantez yerine normal parantezle yazarsanız liste değil, üreteç elde edersiniz:

```python
>>> kareler = (x * x for x in range(5))
>>> kareler
<generator object <genexpr> at 0x...>
>>> list(kareler)
[0, 1, 4, 9, 16]
>>> sum(x * x for x in range(1_000_001))
333333833333500000
```

Son satırda bir milyon sayının karesini topladık ama bellekte hiçbir zaman bir milyonluk bir liste oluşturmadık; sayılar tek tek üretilip toplandı. Bir fonksiyona tek argüman olarak veriliyorsa çift parantez gerekmez. 6. bölümdeki `sepet_toplami` fonksiyonunda gördüğünüz yapı buydu.

### Akış: Yanıtı parça parça göstermek

Bir yapay zekâ modeline uzun bir soru sorduğunuzda, yanıtın tamamı hazırlanana kadar beklemek can sıkıcıdır. Bu yüzden sohbet uygulamaları yanıtı, model ürettikçe **kelime kelime ekrana akıtır**. Buna **akış** (streaming) denir ve programlama tarafında genellikle bir üreteçle temsil edilir:

**Dosya:** `kod/bolum09/akis.py`

```python
import time


def model_yaniti_akit(yanit):
    """Bir dil modelinin yanıtını kelime kelime akıtıyormuş gibi davranan üreteç."""
    for kelime in yanit.split(" "):
        time.sleep(0.05)          # modelin bir sonraki parçayı üretmesini bekliyormuşuz gibi
        yield kelime + " "


yanit = "Üreteçler sayesinde uzun bir yanıtın tamamını beklemeden ilk kelimeleri gösterebiliriz."
for parca in model_yaniti_akit(yanit):
    print(parca, end="", flush=True)
print()

toplam_uzunluk = sum(len(parca) for parca in model_yaniti_akit(yanit))
print(f"Toplam karakter: {toplam_uzunluk}")
```

*Çıktı:*

```text
Üreteçler sayesinde uzun bir yanıtın tamamını beklemeden ilk kelimeleri gösterebiliriz. 
Toplam karakter: 88
```

Bu programı kendi bilgisayarınızda çalıştırdığınızda, cümlenin ekranda kelime kelime belirdiğini göreceksiniz. (Basılı bir sayfada bu efekti gösteremiyorum; çıktı burada tek satır olarak görünüyor.) `print(..., flush=True)` çağrısı, yazılan parçanın beklemeden ekrana gönderilmesini sağlar; normalde Python verimlilik için çıktıyı biriktirip toplu yazar.

Programın son satırı ise üreteçlerin önemli bir özelliğini gösteriyor: Her `model_yaniti_akit(yanit)` çağrısı **yeni bir** üreteç oluşturur. İlk üreteç döngüde tükendi; toplam uzunluğu hesaplamak için yenisini oluşturduk. Tükenmiş bir üreteci tekrar dolaşmaya çalışırsanız hiçbir şey alamazsınız.

18\. bölümde LangGraph'ın `stream` metoduyla, bir ajanın hem düşüncelerini hem de ara adımlarını tam olarak böyle, bir döngüyle parça parça alacağız: `for parca in graf.stream(...): ...`.

## 9.3 Bağlam yöneticileri

### `with` neyi garanti eder?

6\. bölümde dosyaları `with open(...) as f:` ile açmıştık ve `with`'in, dosyanın iş bitince (hata olsa bile) kapatılmasını garanti ettiğini söylemiştik. Bu işi yapan nesnelere **bağlam yöneticisi** (context manager) denir. Bir bağlam yöneticisi iki şey tanımlar: Bloğa girerken ne yapılacağını ve bloktan çıkarken (nasıl çıkılırsa çıkılsın) ne yapılacağını.

Bu, "kaynak" kullanan her iş için önemlidir: Açılan dosya kapatılmalı, kurulan bağlantı sonlandırılmalı, kilitlenen bir kayıt serbest bırakılmalı, başlatılan bir arka plan işçisi durdurulmalıdır. Bunu unutmak, zamanla tükenen kaynaklara ve açıklanması zor hatalara yol açar.

### Kendi bağlam yöneticinizi yazmak

Bir sınıf, `__enter__` ve `__exit__` adında iki özel metot tanımlayarak bağlam yöneticisi olabilir:

**Dosya:** `kod/bolum09/baglam_yoneticisi.py`

```python
from contextlib import contextmanager


class VeritabaniBaglantisi:
    """Bağlantıyı açıp kapatan bir bağlam yöneticisi (taklit)."""

    def __init__(self, adres):
        self.adres = adres

    def __enter__(self):
        print(f"[{self.adres}] bağlantı açıldı")
        return self

    def __exit__(self, hata_tipi, hata, iz):
        print(f"[{self.adres}] bağlantı kapatıldı")
        return False              # hata varsa yutma, yukarı ilet

    def sorgula(self, sql):
        if "DROP" in sql:
            raise PermissionError("Bu sorguya izin yok")
        return f"'{sql}' için 3 satır"


with VeritabaniBaglantisi("db.ornek.com") as db:
    print(db.sorgula("SELECT * FROM siparisler"))

try:
    with VeritabaniBaglantisi("db.ornek.com") as db:
        db.sorgula("DROP TABLE siparisler")
        print("Bu satıra hiç ulaşılmaz.")
except PermissionError as hata:
    print(f"Hata yakalandı: {hata}")


@contextmanager
def bolum(baslik):
    """Bir işin başında ve sonunda başlık yazan basit bağlam yöneticisi."""
    print(f"=== {baslik} başlıyor ===")
    try:
        yield
    finally:
        print(f"=== {baslik} bitti ===")


with bolum("Rapor"):
    print("Rapor hazırlanıyor...")
```

*Çıktı:*

```text
[db.ornek.com] bağlantı açıldı
'SELECT * FROM siparisler' için 3 satır
[db.ornek.com] bağlantı kapatıldı
[db.ornek.com] bağlantı açıldı
[db.ornek.com] bağlantı kapatıldı
Hata yakalandı: Bu sorguya izin yok
=== Rapor başlıyor ===
Rapor hazırlanıyor...
=== Rapor bitti ===
```

- `with VeritabaniBaglantisi(...) as db:` satırında Python önce nesneyi oluşturur, sonra `__enter__`'ı çağırır. `__enter__`'ın döndürdüğü değer `as`'ten sonraki değişkene atanır.
- Blok bittiğinde Python `__exit__`'i çağırır. İkinci denemede blok bir istisnayla yarıda kesildi, "Bu satıra hiç ulaşılmaz" yazısı çıkmadı; ama `__exit__` **yine de çağrıldı** ve bağlantı kapatıldı. Bağlam yöneticilerinin bütün değeri bu garantidedir.
- `__exit__`, bloktan bir hatayla çıkıldıysa hatanın bilgilerini parametre olarak alır. `False` döndürmek "hatayı yutma, yukarıya ilet" demektir; bu yüzden istisnayı dışarıdaki `try` bloğunda yakalayabildik.

Basit durumlar için bir sınıf yazmak yerine, `contextlib` modülündeki `@contextmanager` dekoratörünü bir üreteçle birlikte kullanabilirsiniz. `yield`'den önceki kısım girişte, sonraki kısım çıkışta çalışır; `try`/`finally` ise hata durumunda da çıkış kodunun çalışmasını garanti eder. Bir dekoratör, bir üreteç ve bir bağlam yöneticisi: Bu bölümün üç konusu tek bir örnekte buluştu.

> **Temporal'a bir bakış:** 22. bölümde bir Temporal işçisini şöyle çalıştıracağız: `async with Worker(...): ...`. İşçi, `with` bloğuna girerken iş beklemeye başlar, bloktan çıkarken düzgünce kapanır. Başındaki `async` kelimesi, bir sonraki bölümün konusu olan asenkron programlamaya ait.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Dekoratörlü fonksiyon `None` döndürüyor | Sarmalayıcı, asıl fonksiyonun sonucunu `return` etmeyi unutmuş | `return fonksiyon(*args, **kwargs)` |
| Fonksiyonun adı ya da belgesi kayboldu | `@functools.wraps` kullanılmamış | Sarmalayıcıyı `@functools.wraps(fonksiyon)` ile süsleyin |
| `TypeError: ... missing 1 required positional argument: 'fonksiyon'` | Argüman alan dekoratör parantezsiz kullanılmış (`@tekrar_dene`) | `@tekrar_dene()` yazın |
| Üreteç ikinci kez dolaşılınca boş | Üreteçler tek kullanımlıktır | Yeni bir üreteç oluşturun ya da değerleri bir listeye alın |
| Üreteç fonksiyonu "çalışmıyor" | Çağırmak gövdeyi çalıştırmaz, yalnızca üreteç oluşturur | `for` ya da `next()` ile değer isteyin |
| Kaynak açık kalıyor | `with` yerine elle açıp kapatmayı unutmak | Kaynakları her zaman `with` ile kullanın |

## Özet

- **Kapanış** (closure), kendisini oluşturan ortamdaki değişkenleri hatırlayan fonksiyondur.
- **Dekoratör**, bir fonksiyonu alıp onu saran (ya da bir yere kaydeden) bir fonksiyondur. `@dekorator`, `f = dekorator(f)` yazımının kısaltmasıdır. Argüman alan dekoratörler bir katman daha içerir. `@functools.wraps` sarmalayıcıya asıl fonksiyonun kimliğini kopyalar.
- LangChain'in `@tool`'u ve Temporal'ın `@workflow.defn` / `@activity.defn`'i, fonksiyonlarınızı okuyan ve kaydeden dekoratörlerdir.
- **Üreteçler** `yield` ile değerleri istendikçe üretir; her `next()` fonksiyonu bir sonraki `yield`'e kadar ilerletir. `for` döngüsü üreteçlerle doğal olarak çalışır. **Üreteç ifadeleri** `(x for x in ...)` bellek dostudur. Üreteçler tek kullanımlıktır.
- **Akış** (streaming), yanıtı parça parça göstermektir ve üreteçlerle doğal biçimde ifade edilir.
- **Bağlam yöneticileri** (`with`), girişte hazırlık ve çıkışta (hata olsa bile) temizlik yapılmasını garanti eder. `__enter__`/`__exit__` ya da `@contextmanager` ile yazılır.

## Alıştırmalar

1. **Çağrı sayacı.** Bir fonksiyonun kaç kez çağrıldığını sayan bir `say` dekoratörü yazın. Sayıyı sarmalayıcının bir niteliği olarak tutun (`sarmalayici.cagri_sayisi`). Bir fonksiyonu üç kez çağırıp sayacı yazdırın.
2. **Önbellek.** Aynı argümanlarla daha önce çağrılmış bir fonksiyonun sonucunu bir sözlükte saklayan ve ikinci seferde fonksiyonu çalıştırmadan saklanan sonucu döndüren bir `onbellek` dekoratörü yazın. Yavaş bir fonksiyonla (içinde `time.sleep(0.2)` olan) deneyin ve ikinci çağrının neden hızlı olduğunu açıklayın. (Python'da bunun hazırı da var: `functools.cache`.)
3. **Parçalara böl.** Bir liste ve bir parça boyutu alan, listeyi o boyutta parçalar hâlinde `yield` eden `parcala(liste, boyut)` üretecini yazın. `parcala([1,2,3,4,5,6,7], 3)` sırayla `[1,2,3]`, `[4,5,6]`, `[7]` vermeli. (Bu teknik, yüzlerce belgeyi bir yapay zekâ modeline küçük gruplar hâlinde göndermek için kullanılır.)
4. **Kronometre.** `time.perf_counter()` ile bir bloğun ne kadar sürdüğünü ölçüp bloktan çıkarken yazdıran bir `kronometre` bağlam yöneticisi yazın (`@contextmanager` ile). `with kronometre("hesap"): ...` biçiminde kullanılsın.

Çözümler: `kod/cozumler/bolum09.py`
