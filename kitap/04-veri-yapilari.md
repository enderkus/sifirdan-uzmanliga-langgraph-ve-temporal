# Bölüm 4: Veri Yapıları

Şimdiye kadar her değişkende tek bir değer sakladık: bir sayı, bir metin. Ama gerçek dünyadaki veriler nadiren tek başınadır. Bir alışveriş listesi birçok üründen, bir öğrenci kaydı ad, numara ve notlardan, bir sohbet ise onlarca mesajdan oluşur. Bu bölümde birden fazla değeri bir arada tutmanın yollarını öğreneceksiniz:

- **Liste** (list): Sıralı, değiştirilebilir değer dizisi
- **Demet** (tuple): Sıralı, değiştirilemez değer dizisi
- **Sözlük** (dictionary): Anahtar–değer eşleşmeleri
- **Küme** (set): Benzersiz değerlerin topluluğu
- **Comprehension**: Bu yapıları tek satırda üretmenin yolu

Bu bölüm, kitabın geri kalanı için kritik önemdedir. LangGraph'ta bir ajanın bütün hafızası ve durumu bir **sözlükte** tutulur; konuşma geçmişi ise mesajlardan oluşan bir **listedir**. Bu bölümü iyi sindirirseniz, LangGraph'a geçtiğinizde yeni bir şey öğrenmekten çok, bildiğiniz şeyleri yeni bir bağlamda kullanıyor olacaksınız.

## 4.1 Listeler

**Liste** (list), sıralı bir değerler dizisidir. Köşeli parantez içinde, virgülle ayrılarak yazılır:

```python
>>> meyveler = ["elma", "armut", "kiraz"]
>>> sayilar = [4, 8, 15, 16, 23, 42]
>>> karisik = ["Ali", 30, True, 1.75]
>>> bos_liste = []
```

Bir liste farklı tiplerde değerler içerebilir; ama pratikte listeler genellikle aynı türden şeyleri tutar. Listedeki her değere **eleman** (element) denir.

### Elemanlara erişmek

Metinlerde gördüğünüz indeksleme listelerde de aynen çalışır; sayım sıfırdan başlar:

```python
>>> meyveler[0]
'elma'
>>> meyveler[-1]
'kiraz'
>>> len(meyveler)
3
```

Var olmayan bir indekse erişmeye çalışırsanız hata alırsınız:

```python
>>> meyveler[5]
Traceback (most recent call last):
  ...
IndexError: list index out of range
```

`IndexError` (indeks hatası): "Liste indeksi aralık dışında." Üç elemanlı bir listenin geçerli indeksleri 0, 1 ve 2'dir.

### Dilimleme

Bir listenin bir **parçasını** almak için iki nokta üst üste ile bir aralık verirsiniz. Buna **dilimleme** (slicing) denir:

```python
>>> sayilar = [4, 8, 15, 16, 23, 42]
>>> sayilar[1:4]
[8, 15, 16]
>>> sayilar[:3]
[4, 8, 15]
>>> sayilar[3:]
[16, 23, 42]
>>> sayilar[-2:]
[23, 42]
```

`[baslangic:bitis]` kuralı `range` ile aynıdır: Başlangıç dahil, bitiş hariç. Başlangıcı yazmazsanız baştan, bitişi yazmazsanız sona kadar alınır. `sayilar[-2:]` "son iki eleman" demektir. Bu kalıbı ileride sık kullanacağız: Uzun bir sohbetin yalnızca son birkaç mesajını yapay zekâ modeline göndermek gibi.

Dilimleme metinlerde de çalışır: `"Python"[0:3]` size `'Pyt'` verir.

### Listeyi değiştirmek

Metinlerin aksine, listeler **değiştirilebilir** (mutable): Oluşturduktan sonra elemanlarını değiştirebilir, ekleyip çıkarabilirsiniz.

```python
>>> alisveris = ["süt", "ekmek"]
>>> alisveris.append("yumurta")
>>> alisveris
['süt', 'ekmek', 'yumurta']
>>> alisveris.insert(0, "peynir")
>>> alisveris
['peynir', 'süt', 'ekmek', 'yumurta']
>>> alisveris[1] = "ayran"
>>> alisveris
['peynir', 'ayran', 'ekmek', 'yumurta']
>>> alisveris.remove("ekmek")
>>> alisveris
['peynir', 'ayran', 'yumurta']
>>> son = alisveris.pop()
>>> son
'yumurta'
>>> alisveris
['peynir', 'ayran']
```

En sık kullanılan liste metotları:

| Metot | Ne yapar? |
|---|---|
| `liste.append(x)` | `x`'i sona ekler |
| `liste.insert(i, x)` | `x`'i `i` konumuna ekler |
| `liste.remove(x)` | `x`'in ilk geçtiği yeri siler |
| `liste.pop()` | Son elemanı çıkarır ve döndürür (`pop(i)`: `i`'deki elemanı) |
| `liste.extend(diger)` | Başka bir listenin bütün elemanlarını sona ekler |
| `liste.sort()` | Listeyi yerinde sıralar |
| `liste.index(x)` | `x`'in indeksini verir |
| `liste.count(x)` | `x`'in kaç kez geçtiğini sayar |

Dikkat ederseniz `append`, `insert` ve `remove` etkileşimli kabukta hiçbir şey yazdırmadı. Çünkü bu metotlar listeyi **yerinde** (in place) değiştirir ve yeni bir değer döndürmez. Bu, metin metotlarından önemli bir farktır.

### Üyelik kontrolü ve sıralama

Bir değerin listede olup olmadığını `in` ile sorabilirsiniz:

```python
>>> "ayran" in alisveris
True
>>> "çay" in alisveris
False
>>> "çay" not in alisveris
True
```

Sıralamanın iki yolu vardır: `liste.sort()` listenin kendisini değiştirir; `sorted(liste)` ise orijinale dokunmadan **yeni**, sıralanmış bir liste döndürür:

```python
>>> notlar = [70, 95, 82, 60]
>>> sorted(notlar)
[60, 70, 82, 95]
>>> notlar
[70, 95, 82, 60]
>>> sorted(notlar, reverse=True)
[95, 82, 70, 60]
>>> notlar.sort()
>>> notlar
[60, 70, 82, 95]
```

Sayı listeleri için birkaç yerleşik yardımcı daha var:

```python
>>> sum(notlar)
307
>>> max(notlar)
95
>>> min(notlar)
60
>>> sum(notlar) / len(notlar)
76.75
```

### Listeleri dolaşmak

`for` döngüsünün en doğal kullanımı bir listeyi dolaşmaktır. Elemanın yanında sıra numarasına da ihtiyacınız varsa `enumerate` kullanın:

```python
>>> gorevler = ["Planla", "Araştır", "Yaz"]
>>> for sira, gorev in enumerate(gorevler, start=1):
...     print(f"{sira}. {gorev}")
...
1. Planla
2. Araştır
3. Yaz
```

`enumerate`, her adımda iki değer verir: sıra numarası ve eleman. `for sira, gorev in ...` yazımı bu iki değeri iki ayrı değişkene dağıtır. Bu "dağıtma" işleminin adını birazdan, demetleri anlatırken göreceğiz.

### Bir tuzak: Aynı listeye iki etiket

2\. bölümde değişkenlerin değerlere yapıştırılmış etiketler olduğunu söylemiştik. Bu benzetme, listelerde son derece önemli bir sonuç doğurur:

```python
>>> a = [1, 2, 3]
>>> b = a
>>> b.append(4)
>>> a
[1, 2, 3, 4]
```

`a`'ya dokunmadığımız hâlde `a` değişti! Çünkü `b = a` satırı listeyi kopyalamadı; aynı listeye ikinci bir etiket yapıştırdı. `a` ve `b`, bellekteki **tek bir** listenin iki farklı adıdır. Gerçekten bağımsız bir kopya istiyorsanız bunu açıkça söylemelisiniz:

```python
>>> a = [1, 2, 3]
>>> b = a.copy()
>>> b.append(4)
>>> a
[1, 2, 3]
>>> b
[1, 2, 3, 4]
```

Bu davranış hataların ünlü bir kaynağıdır. LangGraph'ta bir düğümün (node) durumu "yerinde" değiştirmek yerine her zaman *yeni* değerler döndürmesini isteyeceğiz; bunun nedeni tam olarak budur. Şimdilik şu kuralı aklınızda tutun: **Değiştirilebilir bir değeri başka bir değişkene atamak onu kopyalamaz.**

## 4.2 Demetler

**Demet** (tuple), listeye çok benzer ama **değiştirilemez**: Oluşturulduktan sonra elemanları eklenemez, çıkarılamaz, değiştirilemez. Köşeli parantez yerine normal parantezle yazılır:

```python
>>> konum = (41.0082, 28.9784)
>>> konum[0]
41.0082
>>> konum[0] = 40.0
Traceback (most recent call last):
  ...
TypeError: 'tuple' object does not support item assignment
```

Değişmeyen bir şeyin neden işe yarayacağını merak edebilirsiniz. Demetler, birbirine ait ve birlikte anlam taşıyan değerler için kullanılır: bir koordinatın enlem ve boylamı, bir rengin kırmızı-yeşil-mavi değerleri, bir tarihin gün-ay-yılı. Değiştirilemez olmaları, bu değerlerin kazara bozulmayacağının garantisidir.

### Paketten çıkarma

Demetlerin (ve listelerin) en kullanışlı özelliği, elemanlarını tek satırda ayrı değişkenlere dağıtabilmenizdir. Buna **paketten çıkarma** (unpacking) denir:

```python
>>> enlem, boylam = konum
>>> enlem
41.0082
>>> boylam
28.9784
```

`enumerate` ile yaptığımız `for sira, gorev in ...` da aslında budur: `enumerate` her adımda `(1, "Planla")` gibi bir demet verir ve biz onu paketten çıkarırız. Bu özellik, iki değişkenin değerini takas etmek gibi işleri de çok zarif kılar:

```python
>>> x, y = 1, 2
>>> x, y = y, x
>>> x, y
(2, 1)
```

## 4.3 Sözlükler

Bir telefon rehberini düşünün. Bir numarayı bulmak için rehberi baştan sona taramazsınız; kişinin **adına** bakarsınız. Ad bir **anahtar**, numara ise o anahtarın **değeridir**. Python'da bu yapının adı **sözlüktür** (dictionary, kısaca `dict`). Süslü parantez içinde `anahtar: değer` çiftleri olarak yazılır:

```python
>>> ogrenci = {
...     "ad": "Elif",
...     "numara": 1234,
...     "bolum": "Bilgisayar Mühendisliği",
...     "notlar": [85, 92, 78],
... }
>>> ogrenci["ad"]
'Elif'
>>> ogrenci["notlar"]
[85, 92, 78]
```

Listede elemanlara sıra numarasıyla, sözlükte ise **anahtarla** (key) erişirsiniz. Anahtarlar genellikle metindir; değerler (value) ise her şey olabilir: sayı, metin, liste, hatta başka bir sözlük. Bir sözlükte her anahtar yalnızca bir kez bulunabilir.

### Okumak, eklemek, değiştirmek, silmek

```python
>>> ogrenci["sinif"] = 3
>>> ogrenci["bolum"] = "Yazılım Mühendisliği"
>>> del ogrenci["numara"]
>>> ogrenci
{'ad': 'Elif', 'bolum': 'Yazılım Mühendisliği', 'notlar': [85, 92, 78], 'sinif': 3}
```

Var olmayan bir anahtara atama yapmak yeni bir çift ekler; var olan bir anahtara atama yapmak değerini değiştirir. Peki var olmayan bir anahtarı *okumaya* çalışırsanız?

```python
>>> ogrenci["telefon"]
Traceback (most recent call last):
  ...
KeyError: 'telefon'
```

`KeyError` (anahtar hatası): "Böyle bir anahtar yok." Anahtarın olup olmadığından emin değilseniz iki yol var: `in` ile kontrol etmek ya da `get` metodunu kullanmak. `get`, anahtar yoksa hata vermek yerine `None` (ya da sizin belirlediğiniz bir varsayılan değeri) döndürür:

```python
>>> "telefon" in ogrenci
False
>>> print(ogrenci.get("telefon"))
None
>>> ogrenci.get("telefon", "kayıtlı değil")
'kayıtlı değil'
```

Birden fazla anahtarı tek seferde güncellemek için `update` kullanılır:

```python
>>> ayarlar = {"dil": "tr", "tema": "açık"}
>>> ayarlar.update({"tema": "koyu", "yazi_boyutu": 14})
>>> ayarlar
{'dil': 'tr', 'tema': 'koyu', 'yazi_boyutu': 14}
```

Bu `update` davranışını özellikle aklınızda tutun: **Yeni değerler eskilerin üzerine yazılır, değinilmeyen anahtarlar olduğu gibi kalır.** LangGraph'ın ajan durumunu güncelleme biçimi, varsayılan olarak tam da budur.

### Sözlükleri dolaşmak

Bir sözlüğü `for` ile dolaştığınızda anahtarları alırsınız. Değerlere ya da anahtar–değer çiftlerine ihtiyacınız varsa `values()` ve `items()` metotlarını kullanırsınız:

```python
>>> fiyatlar = {"çay": 20, "kahve": 85, "su": 10}
>>> for urun in fiyatlar:
...     print(urun)
...
çay
kahve
su
>>> for urun, fiyat in fiyatlar.items():
...     print(f"{urun}: {fiyat} TL")
...
çay: 20 TL
kahve: 85 TL
su: 10 TL
>>> list(fiyatlar.keys())
['çay', 'kahve', 'su']
>>> sum(fiyatlar.values())
115
```

Sözlükler, elemanları eklendikleri sırayla saklar; dolaştığınızda da bu sırayla gelirler.

### Saymak için sözlük

Sözlüklerin klasik kullanımlarından biri bir şeyleri saymaktır. Aşağıdaki program bir metinde hangi kelimenin kaç kez geçtiğini buluyor:

**Dosya:** `kod/bolum04/kelime_sayaci.py`

```python
metin = """Bir ajan düşünür. Ajan bir araç seçer, aracı çalıştırır ve
sonucu gözlemler. Sonuç yeterli değilse ajan yeniden düşünür. Yeterliyse
ajan cevabını verir."""

# 1) Metni temizleyip kelimelere ayır
temiz = metin.lower().replace(".", "").replace(",", "")
kelimeler = temiz.split()          # argümansız split() her türlü boşluktan böler

# 2) Her kelimenin kaç kez geçtiğini say
sayaclar = {}
for kelime in kelimeler:
    sayaclar[kelime] = sayaclar.get(kelime, 0) + 1

# 3) Sayaçları büyükten küçüğe sırala, en sık geçen 3 kelimeyi göster
siralanmis = sorted(sayaclar.items(), key=lambda cift: cift[1], reverse=True)

print(f"Toplam kelime: {len(kelimeler)}, farklı kelime: {len(sayaclar)}")
print("En sık geçenler:")
for kelime, adet in siralanmis[:3]:
    print(f"  {kelime:<10} {adet}")
```

*Çıktı:*

```text
Toplam kelime: 22, farklı kelime: 17
En sık geçenler:
  ajan       4
  bir        2
  düşünür    2
```

Programın kalbi şu satır:

```python
sayaclar[kelime] = sayaclar.get(kelime, 0) + 1
```

"Bu kelimenin şimdiye kadarki sayısını al (hiç görmediysen 0 kabul et), bir ekle ve geri yaz." Bu tek satır, `if kelime in sayaclar: ... else: ...` şeklinde yazılacak dört satırın yerini tutuyor.

Sıralama satırında ise iki yeni şey var. `sayaclar.items()` bize `("ajan", 4)` gibi demetler veriyor. `sorted`'a `key=lambda cift: cift[1]` diyerek, demetleri ilk elemanlarına (kelimeye) göre değil, ikinci elemanlarına (sayıya) göre sıralamasını söylüyoruz. `lambda`, tek satırlık küçük bir fonksiyon tanımlamanın yoludur; 5. bölümde ayrıntılı göreceğiz. Şimdilik "her `cift` için `cift[1]`'e bak" diye okuyabilirsiniz. Sonuçta `siralanmis[:3]` ile ilk üçü alıyoruz.

## 4.4 Kümeler

**Küme** (set), her değerin yalnızca bir kez bulunabildiği, sırasız bir topluluktur. Süslü parantezle yazılır ama sözlükteki gibi `anahtar: değer` çiftleri yerine yalnızca değerler içerir:

```python
>>> etiketler = {"python", "ai", "python", "langgraph", "ai"}
>>> len(etiketler)
3
```

Tekrar eden değerler kendiliğinden elendi. Bu yüzden kümeler, bir listedeki tekrarları temizlemenin en hızlı yoludur: `set(liste)`. Kümeler matematikteki küme işlemlerini de destekler:

```python
>>> python_bilenler = {"Ali", "Ayşe", "Can"}
>>> sql_bilenler = {"Ayşe", "Deniz", "Can"}
>>> sorted(python_bilenler & sql_bilenler)
['Ayşe', 'Can']
>>> sorted(python_bilenler | sql_bilenler)
['Ali', 'Ayşe', 'Can', 'Deniz']
>>> sorted(python_bilenler - sql_bilenler)
['Ali']
```

`&` kesişimi (ikisinde de olanlar), `|` birleşimi (en az birinde olanlar), `-` farkı (birinde olup diğerinde olmayanlar) verir. Kümeler sırasız olduğu için sonuçları `sorted` ile sıralayarak gösterdim.

> **Dikkat:** Boş bir küme `{}` ile oluşturulamaz; `{}` boş bir **sözlüktür**. Boş küme için `set()` yazın.

## 4.5 Hangisini ne zaman kullanmalı?

| Yapı | Yazımı | Sıralı mı? | Değiştirilebilir mi? | Tipik kullanım |
|---|---|---|---|---|
| Liste | `[1, 2, 3]` | Evet | Evet | Sıralı öğeler: görevler, mesajlar, sonuçlar |
| Demet | `(1, 2)` | Evet | Hayır | Birlikte anlam taşıyan sabit değerler: koordinat |
| Sözlük | `{"a": 1}` | Ekleme sırası | Evet | Adlandırılmış alanlar: bir kayıt, ayarlar, durum |
| Küme | `{1, 2}` | Hayır | Evet | Benzersizlik, üyelik kontrolü, küme işlemleri |

## 4.6 Comprehension: Tek satırda yeni yapılar

Bir listeden yeni bir liste üretmek çok yaygın bir iştir. Örneğin bir sayı listesinin karelerini almak:

```python
>>> sayilar = [1, 2, 3, 4, 5]
>>> kareler = []
>>> for sayi in sayilar:
...     kareler.append(sayi ** 2)
...
>>> kareler
[1, 4, 9, 16, 25]
```

Python bunun için çok daha kısa bir yazım sunar. Buna **liste üreteci** ya da yaygın İngilizce adıyla **list comprehension** denir:

```python
>>> [sayi ** 2 for sayi in sayilar]
[1, 4, 9, 16, 25]
```

Okurken neredeyse doğal dil gibidir: "`sayilar` içindeki her `sayi` için `sayi ** 2`." Sonuna bir koşul ekleyerek filtreleme de yapabilirsiniz:

```python
>>> [sayi for sayi in sayilar if sayi % 2 == 0]
[2, 4]
>>> [kelime.upper() for kelime in ["ali", "veli", "ayşe"] if len(kelime) > 3]
['VELI', 'AYŞE']
```

Aynı yazım sözlükler için de çalışır:

```python
>>> fiyatlar = {"çay": 20, "kahve": 85, "su": 10}
>>> {urun: fiyat * 1.1 for urun, fiyat in fiyatlar.items()}
{'çay': 22.0, 'kahve': 93.50000000000001, 'su': 11.0}
>>> {urun: fiyat for urun, fiyat in fiyatlar.items() if fiyat < 50}
{'çay': 20, 'su': 10}
```

(Kahvenin fiyatındaki uzun ondalık, 2. bölümde gördüğümüz ondalıklı sayı tuhaflığının bir örneği.)

Comprehension'lar güçlüdür ama aşırıya kaçmayın. Tek satıra sığmayan ya da okurken duraksatan bir comprehension yerine normal bir `for` döngüsü yazmak her zaman daha iyidir. Okunabilirlik, kısalıktan önemlidir.

## 4.7 İç içe yapılar: Gerçek dünya verisi

Gerçek veriler genellikle bu yapıların iç içe geçmesiyle oluşur: sözlüklerden oluşan listeler, içinde liste barındıran sözlükler... Bir yapay zekâ asistanıyla yapılan bir sohbeti ele alalım. Her mesaj bir sözlük (kim yazdı, ne yazdı), sohbetin tamamı ise bu sözlüklerden oluşan bir liste:

**Dosya:** `kod/bolum04/sohbet_gecmisi.py`

```python
# Bir yapay zekâ asistanıyla yapılmış bir sohbetin kaydı.
# Her mesaj bir sözlük; sohbetin tamamı bu sözlüklerden oluşan bir liste.
sohbet = [
    {"rol": "kullanici", "icerik": "Merhaba! İstanbul'da hava nasıl?"},
    {"rol": "asistan", "icerik": "Hava durumu aracına bakıyorum...",
     "arac_cagrisi": {"ad": "hava_durumu", "argumanlar": {"sehir": "İstanbul"}}},
    {"rol": "arac", "icerik": "18°C, parçalı bulutlu"},
    {"rol": "asistan", "icerik": "İstanbul'da hava 18°C ve parçalı bulutlu."},
    {"rol": "kullanici", "icerik": "Teşekkürler!"},
]

# Kaç mesaj var, kim kaç mesaj yazmış?
print(f"Toplam mesaj: {len(sohbet)}")
rol_sayilari = {}
for mesaj in sohbet:
    rol = mesaj["rol"]
    rol_sayilari[rol] = rol_sayilari.get(rol, 0) + 1
print(f"Rollere göre: {rol_sayilari}")

# Asistan hangi araçları çağırmış?
for mesaj in sohbet:
    if "arac_cagrisi" in mesaj:
        cagri = mesaj["arac_cagrisi"]
        print(f"Araç çağrısı: {cagri['ad']}({cagri['argumanlar']})")

# Yalnızca kullanıcının yazdıklarını al
kullanici_mesajlari = [m["icerik"] for m in sohbet if m["rol"] == "kullanici"]
print(f"Kullanıcı mesajları: {kullanici_mesajlari}")

# Son mesaj kimden?
son_mesaj = sohbet[-1]
print(f"Son mesaj: {son_mesaj['rol']} -> {son_mesaj['icerik']}")

# Sohbete yeni bir mesaj ekle
sohbet.append({"rol": "asistan", "icerik": "Rica ederim, iyi günler!"})
print(f"Yeni mesajdan sonra toplam: {len(sohbet)}")
```

*Çıktı:*

```text
Toplam mesaj: 5
Rollere göre: {'kullanici': 2, 'asistan': 2, 'arac': 1}
Araç çağrısı: hava_durumu({'sehir': 'İstanbul'})
Kullanıcı mesajları: ["Merhaba! İstanbul'da hava nasıl?", 'Teşekkürler!']
Son mesaj: kullanici -> Teşekkürler!
Yeni mesajdan sonra toplam: 6
```

Bu küçük program, İkinci Kısım'da yapacağımız işlerin bir provası gibi. Dikkat edilmesi gereken noktalar:

- **Katman katman erişim.** `cagri['argumanlar']` ifadesinde önce listeden bir mesaj (sözlük) aldık, sonra o sözlüğün `arac_cagrisi` anahtarındaki sözlüğe, sonra onun `argumanlar` anahtarına ulaştık. İç içe yapılarda köşeli parantezleri art arda kullanarak istediğiniz derinliğe inebilirsiniz.
- **Her mesaj aynı alanlara sahip değil.** Yalnızca araç çağıran asistan mesajında `arac_cagrisi` anahtarı var. `if "arac_cagrisi" in mesaj` kontrolü olmasaydı, diğer mesajlarda `KeyError` alırdık.
- **f-string içinde tırnak.** `f"...{cagri['ad']}..."` ifadesinde dışarıda çift, içeride tek tırnak kullandık.
- **Mesaj rolleri.** Kullanıcı, asistan ve araç... Gerçek yapay zekâ sistemlerinde de sohbetler tam olarak böyle saklanır: Her mesajın bir **rolü** ve bir **içeriği** vardır. Model bir araç kullanmak istediğinde bunu özel bir alanla belirtir, aracın sonucu da ayrı bir mesaj olarak sohbete eklenir. 11. bölümde aynı yapıyı LangChain'in mesaj nesneleriyle tekrar göreceğiz.

> **JSON hakkında bir not:** Sözlük ve listelerden oluşan bu tür yapılar, programlar arasında veri alışverişinin evrensel dili olan **JSON** (JavaScript Object Notation) biçimine birebir karşılık gelir. Yapay zekâ API'leri, web servisleri ve yapılandırma dosyaları JSON konuşur. Python'da sözlükleri JSON'a çevirmeyi ve geri okumayı 6. bölümde öğreneceğiz.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `IndexError: list index out of range` | Listenin uzunluğundan büyük bir indeks | Son eleman `liste[-1]`'dir; indeksler `len(liste) - 1`'e kadar gider |
| `KeyError: '...'` | Sözlükte olmayan bir anahtarı okumak | `get()` kullanın ya da önce `in` ile kontrol edin |
| Bir liste "kendiliğinden" değişti | `b = a` kopyalamaz, aynı listeye ikinci ad verir | `b = a.copy()` |
| `x = liste.sort()` sonrası `x` `None` | `sort()` yerinde sıralar ve `None` döndürür | `x = sorted(liste)` |
| `TypeError: 'tuple' object does not support item assignment` | Demeti değiştirmeye çalışmak | Değişmesi gerekiyorsa liste kullanın |
| `{}` ile oluşturulan "küme" sözlük çıktı | `{}` boş sözlüktür | Boş küme için `set()` |

## Özet

- **Liste** (`[...]`) sıralı ve değiştirilebilirdir; `append`, `insert`, `remove`, `pop` ile değiştirilir. `liste[i]` ile erişilir, `liste[a:b]` ile dilimlenir.
- **Demet** (`(...)`) sıralı ve değiştirilemezdir; birlikte anlam taşıyan sabit değerler içindir. **Paketten çıkarma** ile elemanları değişkenlere dağıtılır.
- **Sözlük** (`{anahtar: değer}`) adlandırılmış alanları tutar. `get()` güvenli okuma, `update()` toplu güncelleme sağlar; `items()` ile anahtar–değer çiftleri dolaşılır.
- **Küme** (`{...}`, boşu `set()`) benzersiz değerleri tutar; `&`, `|`, `-` küme işlemleridir.
- **Comprehension** (`[ifade for x in dizi if kosul]`), yeni listeler ve sözlükler üretmenin kısa yoludur.
- Değiştirilebilir bir değeri başka bir değişkene atamak onu **kopyalamaz**.
- Sözlüklerden oluşan listeler, bir sohbet geçmişi gibi gerçek dünya verilerini temsil etmenin doğal yoludur.

## Alıştırmalar

1. **Not istatistikleri.** `notlar = [72, 85, 90, 64, 85, 100, 58]` listesi için en yüksek ve en düşük notu, ortalamayı (iki basamak) ve 70'in üstündeki notları (comprehension ile) yazdırın. Tekrar eden notları ayıklayıp kaç farklı not olduğunu da bulun.
2. **Telefon rehberi.** Üç kişilik bir rehber sözlüğü oluşturun (`{"Ali": "0555..."}`). Kullanıcıdan bir ad isteyin; rehberde varsa numarayı, yoksa "Kayıt bulunamadı" yazdırın. `get` kullanın.
3. **Envanter.** Bir dükkânın stoklarını tutan `stok = {"kalem": 40, "defter": 15, "silgi": 0, "cetvel": 7}` sözlüğü için: (a) stokta olmayan ürünleri, (b) 10'dan az kalan ürünleri listeleyin, (c) toplam ürün adedini bulun, (d) bütün ürünlerin stoğunu 5 artıran bir sözlük comprehension yazın.
4. **Sohbet özeti.** Bu bölümdeki `sohbet` listesini kullanarak, her mesajı `"[ROL] içerik"` biçiminde, rol büyük harfle olacak şekilde numaralandırarak yazdırın (`enumerate` kullanın). Ardından içeriği 20 karakterden uzun olan mesajların sayısını bulun.

Çözümler: `kod/cozumler/bolum04.py`
