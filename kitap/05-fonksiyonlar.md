# Bölüm 5: Fonksiyonlar

Bir kafede çalıştığınızı düşünün. Her müşteri için kahve yaparken "suyu ısıt, kahveyi öğüt, filtreyi yerleştir, suyu dök, bekle..." diye her adımı baştan düşünmezsiniz. Bu adımların hepsine tek bir ad verirsiniz: "kahve yap". Sonra yalnızca "iki kahve yap" dersiniz.

Programlamada bu işi **fonksiyonlar** (functions) görür. Fonksiyon, bir işi yapan kod parçasına verilmiş bir addır. Bir kez tanımlarsınız, istediğiniz kadar kullanırsınız. Bu bölümde şunları öğreneceksiniz:

- Fonksiyon tanımlamak ve çağırmak
- Parametreler, argümanlar ve dönüş değerleri
- `print` ile `return` arasındaki kritik fark
- Varsayılan değerler, anahtar kelimeli argümanlar, `*args` ve `**kwargs`
- Kapsam: Değişkenler nerede yaşar?
- Fonksiyonların da birer değer olması
- Saf fonksiyonlar ve yan etkiler

Bu bölüm, LangGraph'a giden yolda belki de en önemli köprüdür. LangGraph'ta bir ajanın her adımı (her **düğüm**) sıradan bir Python fonksiyonudur. Temporal'da da iş akışları ve aktiviteler fonksiyonlarla tanımlanır. Bölümün sonunda, sözlüklerle ve fonksiyonlarla kendi "minyatür LangGraph'ınızı" yazmış olacaksınız.

## 5.1 İlk fonksiyonunuz

Aslında baştan beri fonksiyon kullanıyorsunuz: `print`, `len`, `input`, `type`, `sorted`... Bunlar Python'la birlikte gelen **yerleşik fonksiyonlardır** (built-in functions). Şimdi kendi fonksiyonumuzu yazalım:

```python
>>> def selamla(ad):
...     mesaj = f"Merhaba, {ad}! Hoş geldin."
...     return mesaj
...
>>> selamla("Deniz")
'Merhaba, Deniz! Hoş geldin.'
>>> selamla("Kerem")
'Merhaba, Kerem! Hoş geldin.'
```

Bir fonksiyon tanımının parçaları:

- `def` (define, tanımla): "Şimdi bir fonksiyon tanımlıyorum."
- `selamla`: Fonksiyonun adı. Değişken adlarıyla aynı kurallar geçerlidir. Fonksiyonlar bir *iş* yaptığı için adlarının bir fiil olması iyi bir alışkanlıktır: `hesapla`, `gonder`, `ozetle`.
- `(ad)`: **Parametre** (parameter) listesi. Fonksiyonun dışarıdan alacağı bilgiler. Fonksiyonun içinde sıradan bir değişken gibi kullanılır.
- `:` ve girintili blok: Fonksiyonun **gövdesi** (body). Fonksiyon çağrıldığında çalışacak kod.
- `return mesaj`: Fonksiyonun ürettiği sonucu, fonksiyonu çağıran yere **geri verir**.

`def` satırı fonksiyonu yalnızca *tanımlar*; gövdeyi çalıştırmaz. Gövde, fonksiyon **çağrıldığında** (called) çalışır: `selamla("Deniz")`. Çağrı sırasında parantez içine verdiğiniz değere **argüman** (argument) denir. Parametre bir yer tutucudur (`ad`), argüman ise o yere konan gerçek değerdir (`"Deniz"`). Bu iki terim günlük konuşmada sık sık birbirinin yerine kullanılır; ama farkı bilmek, hata mesajlarını anlamanızı kolaylaştırır.

Birden fazla parametre de alabilirsiniz:

```python
>>> def dikdortgen_alani(en, boy):
...     return en * boy
...
>>> dikdortgen_alani(4, 5)
20
```

## 5.2 `print` ile `return` arasındaki fark

Yeni başlayanların en sık karıştırdığı şey budur, o yüzden ayrı bir başlık hak ediyor:

**Dosya:** `kod/bolum05/print_return.py`

```python
def kare_yazdir(sayi):
    print(sayi * sayi)        # sonucu ekrana yazar, ama geri vermez


def kare_hesapla(sayi):
    return sayi * sayi        # sonucu çağırana geri verir


sonuc1 = kare_yazdir(4)
sonuc2 = kare_hesapla(4)

print(f"sonuc1 = {sonuc1}")
print(f"sonuc2 = {sonuc2}")
print(f"sonuc2 + 1 = {sonuc2 + 1}")
```

*Çıktı:*

```text
16
sonuc1 = None
sonuc2 = 16
sonuc2 + 1 = 17
```

İki fonksiyon da 16'yı hesaplıyor, ama çok farklı şeyler yapıyorlar:

- `kare_yazdir`, sonucu **ekrana yazdı** ve hiçbir şey geri vermedi. Ekranda `16` gördük (çıktının ilk satırı), ama `sonuc1` değişkenine bir şey ulaşmadı. `return` ifadesi olmayan bir fonksiyon, Python'da otomatik olarak `None` döndürür.
- `kare_hesapla` ise sonucu **geri verdi**. Ekrana bir şey yazmadı, ama sonucu `sonuc2` değişkeninde sakladık ve onunla hesap yapmaya devam edebildik.

Şöyle düşünün: `print`, bir hesabı yüksek sesle söylemektir; `return` ise sonucu bir kâğıda yazıp size uzatmaktır. Yüksek sesle söylenen sayıyı duyarsınız ama elinizde tutamazsınız. Fonksiyonlarınızın büyük çoğunluğu `return` kullanmalıdır; ekrana yazdırma işini, sonucu alan kod yapmalıdır.

`return` ifadesi, fonksiyonu **hemen bitirir**. Bu özellik, koşullu dönüşler için kullanışlıdır:

```python
>>> def not_harfi(puan):
...     if puan >= 85:
...         return "A"
...     if puan >= 70:
...         return "B"
...     return "C"
...
>>> not_harfi(90)
'A'
>>> not_harfi(72)
'B'
>>> not_harfi(40)
'C'
```

Puan 90 olduğunda ilk `return` çalışır ve fonksiyon orada biter; sonraki satırlara hiç ulaşılmaz.

### Birden fazla değer döndürmek

Bir fonksiyon virgülle ayrılmış birden fazla değer döndürebilir. Python bunları bir **demet** olarak paketler; siz de çağırdığınız yerde paketten çıkarırsınız:

```python
>>> def istatistik(sayilar):
...     return min(sayilar), max(sayilar), sum(sayilar) / len(sayilar)
...
>>> en_kucuk, en_buyuk, ortalama = istatistik([3, 9, 6])
>>> en_kucuk, en_buyuk, ortalama
(3, 9, 6.0)
```

## 5.3 Varsayılan değerler ve anahtar kelimeli argümanlar

Bazı parametrelerin çoğu zaman aynı değeri alması beklenir. Böyle parametrelere bir **varsayılan değer** (default value) verebilirsiniz. Çağıran kişi o argümanı vermezse varsayılan değer kullanılır:

**Dosya:** `kod/bolum05/kdv.py`

```python
def kdv_ekle(tutar, oran=0.20):
    """Bir tutara KDV ekler ve KDV dahil tutarı döndürür.

    tutar: KDV hariç fiyat
    oran:  KDV oranı (varsayılan %20)
    """
    return tutar * (1 + oran)


def fiyat_etiketi(urun, tutar, oran=0.20, para_birimi="TL"):
    """Bir ürün için okunaklı bir fiyat etiketi metni üretir."""
    toplam = kdv_ekle(tutar, oran)
    return f"{urun}: {toplam:.2f} {para_birimi} (KDV %{oran * 100:.0f} dahil)"


print(f"{kdv_ekle(100):.2f}")                     # varsayılan oran kullanılır
print(f"{kdv_ekle(100, 0.10):.2f}")               # konumsal argümanlar
print(f"{kdv_ekle(oran=0.01, tutar=100):.2f}")    # anahtar kelimeli argümanlar
print(fiyat_etiketi("Kitap", 250, oran=0.10))
print(fiyat_etiketi("Kulaklık", 1500, para_birimi="₺"))
```

*Çıktı:*

```text
120.00
110.00
101.00
Kitap: 275.00 TL (KDV %10 dahil)
Kulaklık: 1800.00 ₺ (KDV %20 dahil)
```

Bu örnekte birkaç önemli şey var:

- **Varsayılan değer.** `oran=0.20` sayesinde `kdv_ekle(100)` yazmak yeterli. Farklı bir oran gerektiğinde ikinci argümanı verirsiniz.
- **Konumsal argümanlar** (positional arguments). `kdv_ekle(100, 0.10)` çağrısında Python argümanları sırayla eşleştirir: İlk değer `tutar`'a, ikincisi `oran`'a gider.
- **Anahtar kelimeli argümanlar** (keyword arguments). `kdv_ekle(oran=0.01, tutar=100)` çağrısında argümanları adlarıyla verdik; bu durumda sıra önemli değildir. `fiyat_etiketi("Kulaklık", 1500, para_birimi="₺")` çağrısı ise iki yöntemi birleştiriyor: `oran`'ı atlayıp (varsayılanı kullanılsın) doğrudan `para_birimi`'ni verebildik. Çok parametreli fonksiyonlarda anahtar kelimeli argümanlar kodu çok daha okunur kılar; kütüphanelerde sürekli göreceksiniz.
- **Fonksiyon içinden fonksiyon çağırmak.** `fiyat_etiketi`, hesaplamayı kendisi yapmak yerine `kdv_ekle`'yi çağırıyor. Büyük programlar, küçük ve tek bir işi iyi yapan fonksiyonların birbirini çağırmasıyla kurulur.

Kural: Varsayılan değeri olan parametreler, olmayanlardan **sonra** gelmelidir. `def f(oran=0.2, tutar)` yazamazsınız.

### Değiştirilebilir varsayılan değer tuzağı

Varsayılan değerler, fonksiyon *tanımlanırken* bir kez oluşturulur, her çağrıda yeniden değil. Bu, liste ya da sözlük gibi değiştirilebilir değerlerde sürpriz bir davranışa yol açar:

**Dosya:** `kod/bolum05/tehlikeli_varsayilan.py`

```python
def gorev_ekle(gorev, liste=[]):      # DİKKAT: değiştirilebilir varsayılan değer!
    liste.append(gorev)
    return liste


print(gorev_ekle("süt al"))
print(gorev_ekle("fatura öde"))       # yepyeni bir liste bekliyoruz...


def gorev_ekle_dogru(gorev, liste=None):
    if liste is None:
        liste = []                    # her çağrıda yeni bir liste oluştur
    liste.append(gorev)
    return liste


print(gorev_ekle_dogru("süt al"))
print(gorev_ekle_dogru("fatura öde"))
```

*Çıktı:*

```text
['süt al']
['süt al', 'fatura öde']
['süt al']
['fatura öde']
```

İlk fonksiyonda ikinci çağrının sonucunda "süt al" hâlâ duruyor! Çünkü bütün çağrılar, tanım sırasında oluşturulmuş **aynı** listeyi paylaşıyor. Önceki bölümdeki "aynı listeye iki etiket" tuzağının bir başka yüzü bu. Çözüm, ikinci fonksiyondaki kalıptır: Varsayılan değer olarak `None` verin ve fonksiyonun içinde yeni bir liste oluşturun. Bu kalıbı profesyonel kodlarda çok sık göreceksiniz.

## 5.4 Esnek parametreler: `*args` ve `**kwargs`

Bazen bir fonksiyonun kaç argüman alacağını önceden bilemezsiniz. `print` buna güzel bir örnektir: `print("a")`, `print("a", "b", "c")`... İstediğiniz kadar argüman verebilirsiniz. Kendi fonksiyonlarınızda bunu `*` ile yaparsınız:

```python
>>> def toplam(*sayilar):
...     sonuc = 0
...     for sayi in sayilar:
...         sonuc += sayi
...     return sonuc
...
>>> toplam(1, 2)
3
>>> toplam(1, 2, 3, 4, 5)
15
```

Parametre adının önündeki `*`, "geri kalan bütün konumsal argümanları bir demette topla" demektir. Benzer şekilde `**`, geri kalan bütün *anahtar kelimeli* argümanları bir **sözlükte** toplar:

```python
>>> def profil_olustur(ad, **ozellikler):
...     profil = {"ad": ad}
...     profil.update(ozellikler)
...     return profil
...
>>> profil_olustur("Selin", sehir="Ankara", meslek="Mimar")
{'ad': 'Selin', 'sehir': 'Ankara', 'meslek': 'Mimar'}
```

Gelenek olarak bu parametrelere `*args` (arguments) ve `**kwargs` (keyword arguments) adları verilir. Kendi kodunuzda nadiren yazacaksınız, ama kütüphanelerin belgelerinde ve kaynak kodlarında her yerdeler; görünce ne anlama geldiklerini bilmeniz yeterli.

### Ters yönde: Açmak

`*` ve `**` ters yönde de çalışır: Bir listeyi ya da sözlüğü, fonksiyona ayrı ayrı argümanlar olarak "açabilirsiniz":

```python
>>> sayilar = [4, 5]
>>> dikdortgen_alani(*sayilar)
20
>>> olculer = {"en": 3, "boy": 7}
>>> dikdortgen_alani(**olculer)
21
```

`**` ile açmanın çok yaygın bir kullanımı da iki sözlüğü birleştirmektir:

```python
>>> varsayilanlar = {"dil": "tr", "tema": "açık", "bildirim": True}
>>> kullanici = {"tema": "koyu"}
>>> {**varsayilanlar, **kullanici}
{'dil': 'tr', 'tema': 'koyu', 'bildirim': True}
```

Bu ifade, önce varsayılanları, sonra kullanıcının tercihlerini yeni bir sözlüğe döker; aynı anahtar iki yerde varsa sonraki kazanır. Orijinal sözlüklere dokunmadan yeni bir sözlük ürettiğine dikkat edin.

## 5.5 Kapsam: Değişkenler nerede yaşar?

Bir fonksiyonun içinde oluşturduğunuz değişkenler yalnızca o fonksiyonun içinde vardır. Fonksiyon bittiğinde ortadan kalkarlar:

```python
>>> def hesapla():
...     ara_sonuc = 42
...     return ara_sonuc * 2
...
>>> hesapla()
84
>>> ara_sonuc
Traceback (most recent call last):
  ...
NameError: name 'ara_sonuc' is not defined
```

Bir değişkenin erişilebildiği bölgeye **kapsam** (scope) denir. Fonksiyonun içinde tanımlanan değişkenler **yerel** (local), dosyanın en dış seviyesinde tanımlananlar ise **global** (genel) kapsamdadır. Fonksiyonlar global değişkenleri okuyabilir; ama onlara atama yapmaya çalıştığınızda Python yeni bir yerel değişken oluşturur:

```python
>>> sayac = 0
>>> def artir():
...     sayac = 100
...     return sayac
...
>>> artir()
100
>>> sayac
0
```

Fonksiyonun içindeki `sayac`, dışarıdakinden tamamen ayrı, yerel bir değişkendir. Bu yalıtım bir kusur değil, bir özelliktir: Bir fonksiyonun içinde ne yaparsanız yapın, dışarıdaki değişkenleri kazara bozmazsınız. Python'da global bir değişkeni fonksiyon içinden değiştirmenin bir yolu (`global` anahtar kelimesi) vardır, ama neredeyse hiçbir zaman iyi bir fikir değildir. Fonksiyonun bilgiye ihtiyacı varsa onu **parametre** olarak alsın; bir sonuç üretiyorsa onu **döndürsün**.

## 5.6 Belgeleme dizeleri

Fonksiyon gövdesinin ilk satırına yazılan üç tırnaklı metne **belgeleme dizesi** (docstring) denir. `kdv.py` örneğinde bunu görmüştünüz:

```python
def kdv_ekle(tutar, oran=0.20):
    """Bir tutara KDV ekler ve KDV dahil tutarı döndürür.
    ...
    """
```

Belgeleme dizesi, fonksiyonun ne yaptığını, ne aldığını ve ne döndürdüğünü anlatır. Bir yorumdan farkı, Python'un onu fonksiyona *iliştirmesi* ve çalışırken erişilebilir kılmasıdır:

```python
>>> def topla(a, b):
...     """İki sayıyı toplar."""
...     return a + b
...
>>> topla.__doc__
'İki sayıyı toplar.'
```

Bu, şimdilik küçük bir ayrıntı gibi görünebilir; ama 15. bölümde çok önemli hâle gelecek. LangGraph'ta yapay zekâ modeline bir araç (tool) verdiğinizde, model o aracın **ne işe yaradığını belgeleme dizesinden okur**. İyi yazılmış bir belgeleme dizesi, modelin aracı doğru zamanda ve doğru biçimde kullanmasını sağlar. Yani ileride belgeleme dizeleri yalnızca insanlar için değil, yapay zekâ için de yazılmış olacak.

## 5.7 Fonksiyonlar da birer değerdir

Python'un en güçlü fikirlerinden biri şudur: **Fonksiyonlar da birer değerdir**, tıpkı sayılar ve metinler gibi. Bir fonksiyonu bir değişkene atayabilir, bir listeye koyabilir, başka bir fonksiyona argüman olarak verebilirsiniz.

```python
>>> def iki_kati(x):
...     return x * 2
...
>>> islem = iki_kati
>>> islem(21)
42
>>> type(iki_kati)
<class 'function'>
```

`islem = iki_kati` satırında parantez **yok**. Parantezle yazsaydık (`iki_kati()`) fonksiyonu *çağırmış* olurduk; parantezsiz yazınca fonksiyonun *kendisini* bir değer olarak kullanıyoruz. Bu ayrım çok önemlidir: `iki_kati` fonksiyonun kendisi, `iki_kati(21)` ise onun çağrılmasının sonucudur.

Fonksiyonları sözlüklerde saklamak, "hangi durumda hangi işlem yapılacak" sorusuna zarif bir cevap verir:

```python
>>> def topla(a, b):
...     return a + b
...
>>> def carp(a, b):
...     return a * b
...
>>> islemler = {"topla": topla, "çarp": carp}
>>> islemler["çarp"](6, 7)
42
```

Bir fonksiyonu başka bir fonksiyona argüman olarak vermek de çok yaygındır. Önceki bölümde `sorted(..., key=...)` kullanırken tam olarak bunu yaptınız: `sorted`'a, sıralama ölçütünü hesaplayan bir fonksiyon verdiniz.

```python
>>> kelimeler = ["kiraz", "üzüm", "elma", "karpuz"]
>>> sorted(kelimeler, key=len)
['üzüm', 'elma', 'kiraz', 'karpuz']
```

Burada `len` fonksiyonunu (parantezsiz!) `sorted`'a verdik; `sorted` da her kelime için `len`'i çağırıp kelimeleri uzunluklarına göre sıraladı.

### `lambda`: İsimsiz küçük fonksiyonlar

Bazen yalnızca bir kez, bir argüman olarak kullanacağınız minicik bir fonksiyona ihtiyaç duyarsınız. Onun için `def` ile ayrı bir tanım yazmak zahmetlidir. `lambda` ifadesi, tek satırlık isimsiz bir fonksiyon oluşturur:

```python
>>> sorted(kelimeler, key=lambda kelime: kelime[-1])
['elma', 'üzüm', 'kiraz', 'karpuz']
```

`lambda kelime: kelime[-1]`, "bir `kelime` al, son harfini döndür" diyen bir fonksiyondur ve şununla eşdeğerdir:

```python
def son_harf(kelime):
    return kelime[-1]
```

`lambda` yalnızca tek bir ifade içerebilir. Biraz bile karmaşıklaşan her şey için `def` ile adı olan bir fonksiyon yazın.

> **LangGraph'a bir bakış:** 12. bölümde şuna benzer kodlar yazacaksınız: `graf.add_node("ozetle", ozetle)`. Burada `ozetle` fonksiyonunu parantezsiz, yani bir değer olarak LangGraph'a veriyorsunuz. LangGraph onu saklıyor ve sırası geldiğinde kendisi çağırıyor. "Fonksiyonlar birer değerdir" fikrini anladıysanız, LangGraph'ın temel mekanizmasını da anlamışsınız demektir.

## 5.8 Saf fonksiyonlar ve yan etkiler

Bir fonksiyon, sonuç döndürmenin dışında dünyada bir şeyi değiştiriyorsa buna **yan etki** (side effect) denir. Ekrana yazdırmak, bir dosyaya yazmak, bir e-posta göndermek, bir veritabanını güncellemek, dışarıdaki bir listeyi değiştirmek... Hepsi yan etkidir.

Yan etkisi olmayan ve **aynı girdiye her zaman aynı çıktıyı veren** fonksiyonlara **saf fonksiyon** (pure function) denir. `kdv_ekle(100)` her zaman 120 döndürür ve dünyada hiçbir şeyi değiştirmez; saf bir fonksiyondur. `input()` ise saf değildir: Her çağrıda farklı bir şey döndürebilir.

Yan etkiler kötü değildir; zaten programlarımız dünyada bir şey değiştirsin diye yazıyoruz. Ama saf fonksiyonların anlaşılması, test edilmesi ve güvenilmesi çok daha kolaydır. İyi bir alışkanlık, programın büyük kısmını saf fonksiyonlardan oluşturmak ve yan etkileri belli, sınırlı yerlerde toplamaktır.

Bu ayrım, kitabın ilerleyen kısımlarında merkezi bir rol oynayacak:

- **LangGraph**'ta düğümler, aldıkları durumu yerinde değiştirmek yerine bir **güncelleme döndürür**. Bu, ajanın her adımının kaydedilmesini, geri alınmasını ve yeniden oynatılmasını mümkün kılar.
- **Temporal**'da bu ayrım bir kurala dönüşür: İş akışı kodu **deterministik** olmalı, yani aynı girdiyle her seferinde aynı kararları vermelidir; dünyayla etkileşen bütün yan etkili işler (API çağrıları, e-postalar, yapay zekâ modeline yapılan istekler) ise **aktivite** adı verilen ayrı fonksiyonlara konur. Temporal'ın çökmelere dayanıklılığının sırrı bu ayrımdadır; 21. bölümde ayrıntılı göreceğiz.

## 5.9 Uygulama: Minyatür bir LangGraph

Bu bölümde öğrendiklerimizi birleştirelim. Bir metni adım adım işleyen bir program yazacağız; ama bunu, İkinci Kısım'da LangGraph ile yapacağımız şeyin tam bir minyatürü olacak şekilde kuracağız:

- Programın bütün bilgisi bir **durum sözlüğünde** (`durum`) tutulacak.
- Her **adım**, durumu parametre olarak alan ve yalnızca **değişen alanları** içeren bir sözlük döndüren bir fonksiyon olacak.
- Bir **çalıştırıcı** fonksiyon, adımları sırayla çağırıp her birinin döndürdüğünü duruma işleyecek.

**Dosya:** `kod/bolum05/mini_graf.py`

```python
# Her "adım", bir durum sözlüğü alıp yalnızca DEĞİŞEN alanları döndüren bir fonksiyon.
# Bu, İkinci Kısım'da LangGraph ile kuracağımız yapının el yapımı bir minyatürü.


def temizle(durum):
    """Metnin başındaki-sonundaki boşlukları atar, tek satıra indirir."""
    temiz = " ".join(durum["metin"].split())
    return {"metin": temiz}


def kelimeleri_say(durum):
    """Metindeki kelime sayısını hesaplar."""
    return {"kelime_sayisi": len(durum["metin"].split())}


def ozetle(durum):
    """Metnin ilk birkaç kelimesinden kısa bir özet çıkarır."""
    kelimeler = durum["metin"].split()
    if durum["kelime_sayisi"] > 8:
        ozet = " ".join(kelimeler[:8]) + "..."
    else:
        ozet = durum["metin"]
    return {"ozet": ozet}


def calistir(adimlar, baslangic_durumu):
    """Adımları sırayla çalıştırır; her adımın döndürdüğünü duruma ekler."""
    durum = dict(baslangic_durumu)          # orijinali bozmamak için kopya
    for adim in adimlar:
        guncelleme = adim(durum)
        print(f"{adim.__name__:>15} -> {guncelleme}")
        durum.update(guncelleme)
    return durum


boru_hatti = [temizle, kelimeleri_say, ozetle]
girdi = {"metin": "   LangGraph,  yapay zekâ ajanlarını\n   adım adım ilerleyen birer graf olarak tarif etmenizi sağlar.  "}

son_durum = calistir(boru_hatti, girdi)
print()
print("Son durum:")
for anahtar, deger in son_durum.items():
    print(f"  {anahtar}: {deger!r}")
```

*Çıktı:*

```text
        temizle -> {'metin': 'LangGraph, yapay zekâ ajanlarını adım adım ilerleyen birer graf olarak tarif etmenizi sağlar.'}
 kelimeleri_say -> {'kelime_sayisi': 13}
         ozetle -> {'ozet': 'LangGraph, yapay zekâ ajanlarını adım adım ilerleyen birer...'}

Son durum:
  metin: 'LangGraph, yapay zekâ ajanlarını adım adım ilerleyen birer graf olarak tarif etmenizi sağlar.'
  kelime_sayisi: 13
  ozet: 'LangGraph, yapay zekâ ajanlarını adım adım ilerleyen birer...'
```

Bu kodda bölümün neredeyse bütün kavramları bir arada:

- Her adım, belgeleme dizesi olan, tek bir işi yapan küçük bir fonksiyon.
- Adımlar durumu **değiştirmiyor**; yalnızca güncellemeyi döndürüyor. Durumu güncelleme işi tek bir yerde, `calistir` fonksiyonunda `durum.update(guncelleme)` ile yapılıyor.
- `boru_hatti = [temizle, kelimeleri_say, ozetle]` satırında fonksiyonları parantezsiz, birer değer olarak bir listeye koyduk. `calistir` onları sırayla çağırıyor.
- `adim.__name__`, bir fonksiyonun adını veren özel bir özelliktir; hangi adımın çalıştığını göstermek için kullandık. Biçimlendirmedeki `:>15`, adı 15 karakterlik alana sağa yaslar.
- `{deger!r}` ifadesindeki `!r`, değeri Python'un kendi gösterimiyle yazdırır; metinler tırnaklı görünür.
- `dict(baslangic_durumu)` ile girdinin bir kopyasını aldık, böylece çağıranın sözlüğünü bozmadık.

Şimdi bu programa LangGraph'ın gözünden bakalım: `temizle`, `kelimeleri_say` ve `ozetle` birer **düğüm** (node); onların sırası **kenarlar** (edges); `durum` sözlüğü ise grafın **durumu** (state). LangGraph bunlara ek olarak koşullu dallanma ("kelime sayısı 100'den fazlaysa özetle, değilse atla"), döngüler, her adımda durumu kaydetme, kaldığı yerden devam etme ve çok daha fazlasını sunar. Ama temel fikir, şu an elinizde: **Durumu alan ve güncelleme döndüren fonksiyonlar.**

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Fonksiyonun sonucu `None` çıkıyor | `return` yerine `print` kullanılmış ya da `return` unutulmuş | Sonucu `return` ile döndürün |
| `TypeError: ... missing 1 required positional argument` | Fonksiyon eksik argümanla çağrılmış | Bütün zorunlu parametrelere değer verin |
| `TypeError: ... takes 2 positional arguments but 3 were given` | Fazla argüman verilmiş | Fonksiyonun tanımına bakın |
| Fonksiyon hiç çalışmıyor gibi | `selamla` yazılmış, `selamla()` değil | Çağırmak için parantez gerekir |
| Önceki çağrıların değerleri "sızıyor" | Değiştirilebilir varsayılan değer (`liste=[]`) | `liste=None` kullanıp içeride oluşturun |
| `NameError` fonksiyon dışında | Yerel değişkene dışarıdan erişmeye çalışmak | Değeri `return` ile dışarı çıkarın |

## Özet

- **Fonksiyon**, bir işi yapan koda verilmiş addır. `def ad(parametreler):` ile tanımlanır, `ad(argumanlar)` ile çağrılır.
- `return` sonucu çağırana **geri verir** ve fonksiyonu bitirir; `print` yalnızca ekrana yazar. `return` olmayan fonksiyonlar `None` döndürür.
- Parametrelere **varsayılan değer** verilebilir; argümanlar **konumsal** ya da **anahtar kelimeli** olarak verilebilir. Varsayılan değer olarak asla değiştirilebilir bir nesne (`[]`, `{}`) kullanmayın.
- `*args` fazla konumsal argümanları bir demette, `**kwargs` fazla anahtar kelimeli argümanları bir sözlükte toplar. `{**a, **b}` iki sözlüğü birleştirir.
- Fonksiyon içindeki değişkenler **yereldir**. Bilgiyi parametreyle alın, sonucu `return` ile verin.
- **Belgeleme dizesi** fonksiyonun ne yaptığını anlatır; ileride yapay zekâ modelleri de araçlarınızı bu metinden tanıyacak.
- Fonksiyonlar **birer değerdir**: Değişkenlere atanabilir, listelerde saklanabilir, başka fonksiyonlara verilebilir. `lambda` küçük isimsiz fonksiyonlar oluşturur.
- **Saf fonksiyonlar** aynı girdiye hep aynı çıktıyı verir ve yan etki üretmez. LangGraph düğümleri güncelleme döndürür; Temporal ise yan etkileri aktivitelere ayırır.

## Alıştırmalar

1. **Beden kitle indeksi.** Kilo (kg) ve boyu (metre) alıp beden kitle indeksini (kilo / boy²) döndüren `bki_hesapla` fonksiyonunu ve indeksi alıp "Zayıf" (< 18.5), "Normal" (< 25), "Fazla kilolu" (< 30) ya da "Obez" döndüren `bki_yorumla` fonksiyonunu yazın. İkisini birlikte kullanarak üç farklı kişi için sonuç yazdırın.
2. **Esnek ortalama.** İstediği kadar sayı alıp ortalamasını döndüren `ortalama(*sayilar)` fonksiyonunu yazın. Hiç sayı verilmezse `None` döndürsün.
3. **Metin araçları.** Bir metin alıp sözlük döndüren `metin_analizi(metin)` fonksiyonu yazın. Sözlükte karakter sayısı, kelime sayısı, en uzun kelime ve metnin tersten yazılışı olsun. (İpucu: `max(kelimeler, key=len)`; tersten yazmak için `metin[::-1]` dilimlemesini deneyin.)
4. **Minyatür grafı genişletin.** `mini_graf.py` dosyasına iki yeni adım ekleyin: metni küçük harfe çeviren `kucult` ve metinde "ajan" kelimesinin geçip geçmediğini `ajan_var_mi` alanına `True`/`False` olarak yazan `ajan_ara`. Adımların durumu değiştirmediğinden, yalnızca güncelleme döndürdüğünden emin olun.

Çözümler: `kod/cozumler/bolum05.py`
