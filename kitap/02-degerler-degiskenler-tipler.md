# Bölüm 2: Değerler, Değişkenler ve Tipler

Her program, bir şekilde **veri** ile uğraşır: Bir hesap makinesi sayılarla, bir mesajlaşma uygulaması metinlerle, bir yapay zekâ ajanı ise konuşma geçmişiyle, araç sonuçlarıyla, kararlarla. Bu bölümde Python'un veriyi nasıl temsil ettiğini ve onu nasıl sakladığını öğreneceksiniz:

- Değer ve tip kavramları: sayılar, metinler, mantıksal değerler ve "hiçbir şey"
- Değişkenler: değerlere ad vermek
- Aritmetik işlemler ve metin işlemleri
- f-string ile biçimlendirme
- Tipler arası dönüşüm
- Kullanıcıdan girdi almak

Bu bölümdeki örneklerin çoğunu etkileşimli kabukta (`uv run python`) denemenizi öneririm.

## 2.1 Değerler ve tipleri

Python'da her veri parçasına **değer** (value) denir. `42` bir değerdir, `"Merhaba"` bir değerdir, `3.14` bir değerdir. Her değerin bir **tipi** (type) vardır. Tip, değerin ne tür bir şey olduğunu ve onunla neler yapılabileceğini belirler. İki sayıyı toplayabilirsiniz; ama bir sayıyı büyük harfe çeviremezsiniz. Bu farkı belirleyen şey tiptir.

Bir değerin tipini `type` ile öğrenebilirsiniz:

```python
>>> type(42)
<class 'int'>
>>> type(3.14)
<class 'float'>
>>> type("Merhaba")
<class 'str'>
>>> type(True)
<class 'bool'>
```

`class` kelimesini şimdilik "tip" olarak okuyun; aralarındaki ilişkiyi 7. bölümde göreceğiz. Bu dört tip, Python'un en temel yapı taşlarıdır:

| Tip | Adı | Örnek değerler | Ne için? |
|---|---|---|---|
| `int` | Tam sayı (integer) | `0`, `42`, `-7`, `1000000` | Sayma, sıra numarası, adet |
| `float` | Ondalıklı sayı (floating point) | `3.14`, `-0.5`, `2.0` | Ölçüm, para, oran |
| `str` | Metin, dize (string) | `"Merhaba"`, `'a'`, `""` | Her türlü yazı |
| `bool` | Mantıksal değer (boolean) | `True`, `False` | Evet/hayır, doğru/yanlış |

Bunlara bir beşincisini ekleyelim: `None`. Bu, "hiçbir değer yok" anlamına gelen özel bir değerdir. Ona 2.7'de döneceğiz.

> **Dikkat:** Python'da ondalık ayırıcı virgül değil **noktadır**: `3,14` değil `3.14` yazılır. Virgülün Python'da tamamen başka bir anlamı vardır.

## 2.2 Değişkenler: Değerlere ad vermek

Bir değeri daha sonra kullanmak üzere saklamak için ona bir ad veririz. Bu ada **değişken** (variable) denir:

```python
>>> sehir = "İzmir"
>>> nufus = 4500000
>>> sehir
'İzmir'
>>> nufus
4500000
```

Buradaki `=` işareti matematikteki eşitlik değildir. Python'da `=`, **atama** (assignment) işlecidir ve "sağdaki değeri al, soldaki ada bağla" demektir. `sehir = "İzmir"` satırını "sehir, İzmir'dir" diye değil, "sehir adını İzmir değerine bağla" diye okuyun.

Değişkenleri, değerlerin üzerine yapıştırılmış **etiketler** gibi düşünebilirsiniz. Etiketi istediğiniz zaman söküp başka bir değere yapıştırabilirsiniz:

```python
>>> puan = 10
>>> puan
10
>>> puan = 25
>>> puan
25
>>> puan = puan + 5
>>> puan
30
```

Son atamaya dikkat edin: `puan = puan + 5`. Matematikte bu saçma bir denklem olurdu; Python'da ise gayet anlamlıdır. Python önce sağ tarafı hesaplar (`puan`'ın şu anki değeri 25, artı 5, eşittir 30), sonra sonucu `puan` adına bağlar. Bu işlem o kadar yaygındır ki kısa bir yazımı vardır:

```python
>>> puan += 5
>>> puan
35
```

`+=` gibi, `-=`, `*=` ve `/=` işleçleri de vardır.

### Değişken adlandırma kuralları

Değişken adları için bazı kurallar ve gelenekler vardır:

- Harf ya da alt çizgi (`_`) ile başlamalıdır; rakamla başlayamaz. `sayi1` geçerlidir, `1sayi` değildir.
- Yalnızca harf, rakam ve alt çizgi içerebilir. Boşluk ve tire kullanılamaz.
- Büyük-küçük harfe duyarlıdır: `Yas` ile `yas` iki farklı değişkendir.
- Python'un kendine ayırdığı **anahtar kelimeler** (keywords) değişken adı olamaz: `if`, `for`, `class`, `def`, `True` gibi.

Gelenek olarak Python'da değişken adları küçük harfle yazılır ve kelimeler alt çizgiyle ayrılır: `kullanici_adi`, `toplam_fiyat`. Bu yazım biçimine **snake_case** (yılan stili) denir.

> **Bu kitaptaki gelenek:** Python, değişken adlarında Türkçe karakterlere (ş, ğ, ı...) izin verir; ama farklı klavyelerde ve sistemlerde sorun çıkarabildiği için bu kitapta kendi tanımladığımız adlarda Türkçe karakter kullanmayacağız: `ogrenci_sayisi`, `dogum_yili`. Kendi adlarımızı Türkçe, kütüphanelerden gelen adları ise İngilizce olarak göreceksiniz. Bu, bir adın "bizim mi, kütüphanenin mi" olduğunu bir bakışta anlamanızı sağlayacak. Tırnak içindeki metinlerde ve yorumlarda ise Türkçe karakterleri özgürce kullanacağız.

İyi bir değişken adı, içindeki değerin ne olduğunu söyler. `x = 18` yerine `kdv_orani = 18` yazmak, kodunuzu altı ay sonra okuyacak kişiye (ki büyük ihtimalle sizsiniz) yapılmış bir iyiliktir.

## 2.3 Sayılarla çalışmak

Python temel aritmetiği bildiğiniz gibi yapar:

```python
>>> 7 + 3
10
>>> 7 - 3
4
>>> 7 * 3
21
>>> 7 / 2
3.5
```

Bölme işleminin sonucu her zaman `float`'tır, sonuç tam sayı olsa bile:

```python
>>> 8 / 2
4.0
```

Üç işleç daha bilmeniz gerekiyor:

```python
>>> 7 // 2
3
>>> 7 % 2
1
>>> 2 ** 10
1024
```

- `//` **tam bölme** (floor division): Bölümün tam sayı kısmını verir. "7'nin içinde kaç tane 2 var?" → 3.
- `%` **mod** (modulo): Bölümden kalanı verir. 7'yi 2'ye bölünce kalan 1'dir. Bir sayının çift olup olmadığını anlamak için çok kullanılır: Çift sayıların 2'ye bölümünden kalan 0'dır.
- `**` **üs alma** (exponentiation): `2 ** 10`, "2'nin 10. kuvveti" demektir.

İşlem önceliği matematikteki gibidir: Önce üs, sonra çarpma-bölme, en son toplama-çıkarma. Emin olmadığınızda parantez kullanın; parantez hem önceliği belirler hem de kodu okunur kılar:

```python
>>> 2 + 3 * 4
14
>>> (2 + 3) * 4
20
```

### Ondalıklı sayıların küçük bir tuhaflığı

Şunu deneyin:

```python
>>> 0.1 + 0.2
0.30000000000000004
```

Bu bir Python hatası değil; bilgisayarların ondalıklı sayıları ikilik sistemde saklamasının doğal bir sonucudur. Tıpkı 1/3'ün ondalık sistemde 0.3333... diye sonsuza kadar gitmesi gibi, 0.1 de ikilik sistemde tam olarak ifade edilemez. Günlük işlerde bu küçük fark önemsizdir; sonucu ekranda gösterirken yuvarlarsınız:

```python
>>> round(0.1 + 0.2, 2)
0.3
```

`round(sayi, basamak)`, bir sayıyı istenen ondalık basamağa yuvarlar. (Kuruşu kuruşuna doğruluk gereken muhasebe programlarında `float` yerine Python'un `decimal` modülü kullanılır; bu kitapta buna ihtiyacımız olmayacak.)

## 2.4 Metinlerle çalışmak

Metinler, yani `str` tipindeki değerler, tek ya da çift tırnak içinde yazılır. İkisi arasında fark yoktur; yeter ki açtığınız tırnakla kapatın:

```python
>>> "Merhaba"
'Merhaba'
>>> 'Merhaba'
'Merhaba'
```

Metnin içinde tırnak işareti kullanmanız gerekiyorsa, diğer türden tırnakla sarmalayın:

```python
>>> print("Ali'nin kitabı")
Ali'nin kitabı
```

### Birleştirme ve tekrarlama

`+` işleci iki metni birleştirir, `*` işleci bir metni tekrarlar:

```python
>>> ad = "Ada"
>>> soyad = "Lovelace"
>>> ad + " " + soyad
'Ada Lovelace'
>>> "ha" * 3
'hahaha'
```

### Uzunluk ve karakterlere erişim

`len` bir metnin kaç karakterden oluştuğunu söyler. Köşeli parantezle de tek tek karakterlere erişebilirsiniz:

```python
>>> kelime = "Python"
>>> len(kelime)
6
>>> kelime[0]
'P'
>>> kelime[1]
'y'
>>> kelime[-1]
'n'
```

Dikkat: Python'da saymaya **sıfırdan** başlanır. İlk karakter `[0]`, ikinci karakter `[1]`'dir. Köşeli parantez içindeki bu sıra numarasına **indeks** (index) denir. Negatif indeksler sondan saymayı sağlar: `[-1]` son karakter, `[-2]` sondan ikinci karakterdir. Bu "sıfırdan sayma" alışkanlığı, programlamada her yerde karşınıza çıkacak.

### Metin metotları

Metinlerin, kendileri üzerinde iş yapan yerleşik yetenekleri vardır. Bunlara **metot** (method) denir ve değerin arkasına nokta koyarak çağrılır:

```python
>>> mesaj = "  Merhaba Dünya  "
>>> mesaj.upper()
'  MERHABA DÜNYA  '
>>> mesaj.lower()
'  merhaba dünya  '
>>> mesaj.strip()
'Merhaba Dünya'
>>> mesaj.strip().replace("Dünya", "Python")
'Merhaba Python'
>>> "elma,armut,kiraz".split(",")
['elma', 'armut', 'kiraz']
```

- `upper()` / `lower()`: Büyük/küçük harfe çevirir.
- `strip()`: Baştaki ve sondaki boşlukları temizler. Kullanıcıdan gelen girdilerde çok işe yarar.
- `replace(eski, yeni)`: Bir metin parçasını diğeriyle değiştirir.
- `split(ayirici)`: Metni ayırıcıdan böler ve parçaları bir **liste** olarak verir. Listeleri 4. bölümde göreceğiz.

`mesaj.strip().replace(...)` satırında iki metodu art arda çağırdık: Önce `strip()` çalışır ve yeni bir metin üretir, sonra `replace()` bu yeni metin üzerinde çalışır. Buna **zincirleme** (chaining) denir.

Önemli bir nokta: Bu metotlar orijinal metni **değiştirmez**, her zaman yeni bir metin üretir. Python'da metinler **değiştirilemez** (immutable) değerlerdir:

```python
>>> mesaj.strip()
'Merhaba Dünya'
>>> mesaj
'  Merhaba Dünya  '
```

Temizlenmiş hâlini saklamak istiyorsanız, onu bir değişkene atamalısınız: `mesaj = mesaj.strip()`.

> **Türkçe karakter uyarısı:** Python'un `upper()` ve `lower()` metotları dile göre davranmaz; İngilizce kurallarını uygular. Bu yüzden `"istanbul".upper()` size `'İSTANBUL'` değil, `'ISTANBUL'` verir; `"ILIK".lower()` da `'ılık'` değil `'ilik'` olur. Türkçe metinlerde büyük-küçük harf dönüşümü kritikse bunu aklınızda bulundurun.

```python
>>> "istanbul".upper()
'ISTANBUL'
```

### Özel karakterler ve çok satırlı metinler

Bazı karakterler ters eğik çizgi (`\`) ile yazılır. Bunlara **kaçış dizisi** (escape sequence) denir. En yaygın ikisi `\n` (yeni satır) ve `\t` (sekme)dir:

```python
>>> print("Birinci satır\nİkinci satır")
Birinci satır
İkinci satır
```

Çok satırlı uzun metinler için üç tırnak kullanılır. Yapay zekâ modellerine uzun talimatlar yazarken bunu sık sık kullanacağız:

```python
>>> talimat = """Sen yardımsever bir asistansın.
... Kısa ve net cevaplar ver."""
>>> print(talimat)
Sen yardımsever bir asistansın.
Kısa ve net cevaplar ver.
```

(Etkileşimli kabukta `...` işareti, Python'un "devam ediyorsunuz, satırın gerisini bekliyorum" deme biçimidir.)

## 2.5 f-string: Metinlerin içine değer yerleştirmek

Sık sık değişkenlerin değerlerini bir metnin içine yerleştirmek istersiniz. Bunu `+` ile yapmak hem zahmetlidir hem de sayılarda hata verir (birazdan göreceğiz). Python'un bunun için çok zarif bir yolu var: **f-string** (biçimlendirilmiş metin). Tırnağın önüne bir `f` harfi koyar, değişkenleri süslü parantez `{}` içine yazarsınız:

```python
>>> ad = "Zeynep"
>>> yas = 28
>>> f"{ad} {yas} yaşında."
'Zeynep 28 yaşında.'
```

Süslü parantezin içine yalnızca değişken değil, her türlü ifade yazabilirsiniz:

```python
>>> f"Gelecek yıl {yas + 1} yaşında olacak."
'Gelecek yıl 29 yaşında olacak.'
```

İki nokta üst üsteden sonra bir **biçim belirteci** (format specifier) ekleyerek sayıların nasıl görüneceğini kontrol edebilirsiniz. En sık kullanacağınız, ondalık basamak sayısıdır:

```python
>>> fiyat = 1234.5678
>>> f"{fiyat:.2f} TL"
'1234.57 TL'
>>> f"{fiyat:,.2f} TL"
'1,234.57 TL'
```

`.2f`, "ondalık noktadan sonra 2 basamak göster" demektir; virgül eklemek binlik ayırıcı koyar. Bu bilgilerle küçük ama gerçekçi bir program yazabiliriz:

**Dosya:** `kod/bolum02/fatura.py`

```python
# Bir kafede hesap hesaplayan küçük bir program

kahve_fiyati = 85.0
kurabiye_fiyati = 45.5
kahve_adedi = 3
kurabiye_adedi = 2
kdv_orani = 0.10          # %10

ara_toplam = kahve_fiyati * kahve_adedi + kurabiye_fiyati * kurabiye_adedi
kdv = ara_toplam * kdv_orani
toplam = ara_toplam + kdv

print("--- HESAP ---")
print(f"Kahve    : {kahve_adedi} x {kahve_fiyati:.2f} TL")
print(f"Kurabiye : {kurabiye_adedi} x {kurabiye_fiyati:.2f} TL")
print(f"Ara toplam: {ara_toplam:.2f} TL")
print(f"KDV (%{kdv_orani * 100:.0f}): {kdv:.2f} TL")
print(f"TOPLAM   : {toplam:.2f} TL")

kisi_sayisi = 2
print(f"Kişi başı: {toplam / kisi_sayisi:.2f} TL")
```

*Çıktı:*

```text
--- HESAP ---
Kahve    : 3 x 85.00 TL
Kurabiye : 2 x 45.50 TL
Ara toplam: 346.00 TL
KDV (%10): 34.60 TL
TOPLAM   : 380.60 TL
Kişi başı: 190.30 TL
```

Programı okurken, her değişken adının ne işe yaradığını hemen anlayabildiğinize dikkat edin. İyi adlandırılmış değişkenler sayesinde bu program neredeyse hiç yoruma ihtiyaç duymuyor.

## 2.6 Mantıksal değerler

`bool` tipinin yalnızca iki değeri vardır: `True` (doğru) ve `False` (yanlış). Büyük harfle başladıklarına dikkat edin. Mantıksal değerler genellikle bir **karşılaştırmanın** sonucu olarak ortaya çıkar:

```python
>>> 5 > 3
True
>>> 5 < 3
False
>>> 10 == 10
True
>>> 10 != 10
False
>>> "elma" == "Elma"
False
```

Karşılaştırma işleçleri şunlardır: `==` (eşit mi?), `!=` (eşit değil mi?), `<`, `>`, `<=`, `>=`. 

En sık yapılan hatalardan biri `=` ile `==`'yi karıştırmaktır. Akılda tutmanın yolu: Tek eşittir **atar**, çift eşittir **sorar**. `yas = 18` "yaşı 18 yap" demektir; `yas == 18` ise "yaş 18 mi?" diye sorar.

Mantıksal değerler, programın karar vermesini sağlar. Bir sonraki bölümün tamamı bu konuya ayrılmış.

## 2.7 None: Hiçbir şey

Bazen bir değişkenin "henüz bir değeri yok" ya da "değeri bilinmiyor" olduğunu ifade etmek istersiniz. Python bunun için özel bir değer kullanır: `None`.

```python
>>> secilen_urun = None
>>> print(secilen_urun)
None
>>> type(None)
<class 'NoneType'>
```

`None`, sıfırdan ya da boş metinden farklıdır. `0` bir sayıdır, `""` (boş metin) bir metindir; `None` ise *hiçbir şey*dir. Bir formdaki "telefon numarası" alanını düşünün: Boş bırakılmışsa değeri `None` olabilir; `0` olsaydı, numaranın sıfır olduğunu iddia etmiş olurduk.

Bir değerin `None` olup olmadığını `is` ile kontrol edersiniz:

```python
>>> secilen_urun is None
True
```

`None` kitap boyunca sık sık karşınıza çıkacak; özellikle LangGraph'ta "bu bilgi henüz hesaplanmadı" durumunu ifade etmek için.

## 2.8 Tipler arası dönüşüm

Bazen bir değeri bir tipten diğerine çevirmeniz gerekir. Tip adları, aynı zamanda dönüştürücü olarak da çalışır:

```python
>>> int("42")
42
>>> float("3.5")
3.5
>>> str(100)
'100'
>>> int(3.99)
3
```

`int(3.99)` sonucunun 4 değil 3 olduğuna dikkat edin: `int` yuvarlamaz, ondalık kısmı keser.

Dönüştürülemeyecek bir şeyi dönüştürmeye çalışırsanız Python hata verir:

```python
>>> int("kırk iki")
Traceback (most recent call last):
  ...
ValueError: invalid literal for int() with base 10: 'kırk iki'
```

`ValueError` (değer hatası), "tip doğru ama değer uygun değil" demektir: `int` bir metin bekliyordu, metin aldı, ama bu metin bir sayı değildi. (Geri izlemenin ortasındaki satırları kısalık için `...` ile gösterdim.)

## 2.9 Kullanıcıdan girdi almak

Şimdiye kadar yazdığımız programlar hep aynı şeyi yaptı. Programı etkileşimli kılmak için kullanıcıdan bilgi almamız gerekir. Bunun yolu `input`'tur: Ekrana bir soru yazar, kullanıcının bir şey yazıp Enter'a basmasını bekler ve yazılanı bir **metin** olarak verir.

**Dosya:** `kod/bolum02/selamlama.py`

```python
ad = input("Adınız nedir? ")
dogum_yili = input("Hangi yıl doğdunuz? ")

yas = 2026 - int(dogum_yili)

print(f"Merhaba {ad}!")
print(f"Bu yıl {yas} yaşına giriyorsunuz.")
```

Programı çalıştırıp soruları yanıtladığınızda şöyle bir ekranla karşılaşırsınız:

*Çıktı:*

```text
Adınız nedir? Ayşe
Hangi yıl doğdunuz? 1995
Merhaba Ayşe!
Bu yıl 31 yaşına giriyorsunuz.
```

Bu programın kilit noktası `int(dogum_yili)` dönüşümüdür. `input` *her zaman* metin döndürür; kullanıcı `1995` yazsa bile elinize geçen değer `"1995"` metnidir. Onunla çıkarma yapabilmek için önce sayıya çevirmeniz gerekir. Bu dönüşümü unutursanız ne olacağını görelim:

**Dosya:** `kod/bolum02/tip_hatasi.py`

```python
yas = input("Yaşınız: ")
gelecek_yil = yas + 1
print(gelecek_yil)
```

*Çıktı:*

```text
Yaşınız: 30
Traceback (most recent call last):
  File "tip_hatasi.py", line 2, in <module>
    gelecek_yil = yas + 1
                  ~~~~^~~
TypeError: can only concatenate str (not "int") to str
```

`TypeError` (tip hatası), bir işlemin o tipteki değerlerle yapılamayacağı anlamına gelir. Mesaj diyor ki: "Bir metne (`str`) yalnızca başka bir metin eklenebilir, bir tam sayı (`int`) değil." Python, `"30" + 1` ifadesiyle ne kastettiğinizi tahmin etmeye çalışmaz: Metinleri birleştirmek mi istiyorsunuz (`"301"`), yoksa sayıları toplamak mı (`31`)? Belirsizlik karşısında tahmin yürütmek yerine hata vermek, Python'un temel felsefelerinden biridir. Çözüm basit: `int(yas) + 1`.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `TypeError: can only concatenate str (not "int") to str` | Metinle sayıyı `+` ile birleştirmek | Sayıyı `str()` ile metne çevirin ya da f-string kullanın |
| `ValueError: invalid literal for int()` | Sayı olmayan bir metni `int()`'e vermek | Girdiyi kontrol edin (6. bölümde bunu zarifçe yakalamayı öğreneceğiz) |
| `NameError: name '...' is not defined` | Değişken adını yanlış yazmak ya da tanımlamadan kullanmak | Yazımı ve büyük-küçük harfi kontrol edin |
| Beklenmedik `False` | `"Elma" == "elma"` gibi büyük-küçük harf farkı | Karşılaştırmadan önce `.lower()` uygulayın |
| `SyntaxError` | `if yas = 18` gibi, soru sorarken `=` kullanmak | Karşılaştırmada `==` kullanın |

## Özet

- Her **değerin** bir **tipi** vardır: `int` (tam sayı), `float` (ondalıklı sayı), `str` (metin), `bool` (`True`/`False`) ve "hiçbir şey" anlamındaki `None`.
- **Değişkenler**, değerlere verilmiş adlardır. `=` atama yapar; `==` karşılaştırma yapar.
- Değişken adları snake_case yazılır ve içeriklerini anlatmalıdır.
- `/` her zaman `float` verir; `//` tam bölme, `%` kalan, `**` üs alma işlecidir.
- Metinler değiştirilemez; `upper()`, `strip()`, `replace()` gibi metotlar yeni bir metin döndürür. İndeksler sıfırdan başlar.
- **f-string** (`f"{degisken}"`), değerleri metinlere yerleştirmenin en temiz yoludur; `:.2f` gibi belirteçlerle biçim verilebilir.
- `input()` her zaman metin döndürür; sayıya ihtiyacınız varsa `int()` ya da `float()` ile dönüştürün.

## Alıştırmalar

1. **Sıcaklık çevirici.** Kullanıcıdan Celsius cinsinden bir sıcaklık alan ve Fahrenheit karşılığını virgülden sonra bir basamakla yazdıran bir program yazın. (Formül: F = C × 9/5 + 32)
2. **Saniye çözümleyici.** Kullanıcıdan bir saniye değeri alın (örneğin 5000) ve bunu "1 saat 23 dakika 20 saniye" biçiminde yazdırın. İpucu: `//` ve `%` işleçleri tam bu iş için.
3. **Ad düzeltici.** Kullanıcıdan adını ve soyadını alın. Kullanıcı başında-sonunda boşluk bırakmış ya da karışık harflerle yazmış olabilir (`"  aHMET  "`). Adı ilk harfi büyük, gerisi küçük; soyadı tamamen büyük harfle yazdırın. İpucu: Metinlerin `capitalize()` adında bir metodu da var.
4. **Tahmin et.** Aşağıdaki ifadelerin sonucunu önce kâğıt üzerinde tahmin edin, sonra etkileşimli kabukta kontrol edin: `17 // 5`, `17 % 5`, `"3" * 3`, `int("3") * 3`, `len("Merhaba Dünya")`, `"python"[-2]`.

Çözümler: `kod/cozumler/bolum02.py`
