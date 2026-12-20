# Bölüm 3: Karar Vermek ve Tekrarlamak

Şimdiye kadar yazdığımız programlar dümdüz ilerledi: İlk satırdan son satıra, her satır tam bir kez çalıştı. Gerçek programlar ise koşullara göre farklı yollara sapar ve bazı işleri defalarca tekrarlar. Bu bölümde programınıza bu iki yeteneği kazandıracaksınız:

- `if`, `elif`, `else` ile karar vermek
- Girintinin Python'daki anlamı
- `and`, `or`, `not` ile koşulları birleştirmek
- `while` ve `for` döngüleri
- `break` ve `continue` ile döngüleri yönetmek
- `match` ile çok seçenekli kararlar

Bu bölüm, ileride yazacağımız yapay zekâ ajanlarının kalbine de ışık tutacak: Bir ajan, özünde, "görev bitene kadar düşün ve harekete geç" diyen bir döngüdür.

## 3.1 `if`: Bir koşula bağlı çalışmak

Bir binanın giriş kapısındaki görevliyi düşünün: "Kartı olan geçer." Bu, bir koşula bağlı bir eylemdir. Python'da bunu `if` (eğer) ile ifade ederiz:

```python
>>> yas = 20
>>> if yas >= 18:
...     print("Ehliyet alabilirsiniz.")
...
Ehliyet alabilirsiniz.
```

Bu yapının üç parçası var:

1. `if` anahtar kelimesi.
2. Bir **koşul** (condition): Sonucu `True` ya da `False` olan bir ifade. Burada `yas >= 18`.
3. İki nokta üst üste (`:`) ve ardından **girintili** bir kod bloğu. Koşul `True` ise bu blok çalışır, `False` ise atlanır.

Etkileşimli kabukta girintili bir bloğu bitirmek için boş bir satırda Enter'a basmanız gerekir; `...` istemi bu yüzden bir kez daha görünür.

### Girinti: Python'un noktalama işareti

**Girinti** (indentation), satır başına bırakılan boşluktur. Birçok programlama dilinde girinti yalnızca okunabilirlik içindir; Python'da ise **dilin bir parçasıdır**. Hangi satırların `if`'e "ait" olduğunu Python girintiye bakarak anlar. Gelenek, her girinti seviyesi için **dört boşluk** kullanmaktır. (VS Code, Tab tuşuna bastığınızda sizin için dört boşluk ekler.)

Girintiyi unutursanız ne olur, görelim:

**Dosya:** `kod/bolum03/girinti_hatasi.py`

```python
yas = 20
if yas >= 18:
print("Ehliyet alabilirsiniz.")
```

*Çıktı:*

```text
  File "girinti_hatasi.py", line 3
    print("Ehliyet alabilirsiniz.")
    ^^^^^
IndentationError: expected an indented block after 'if' statement on line 2
```

`IndentationError` (girinti hatası): "2. satırdaki `if` ifadesinden sonra girintili bir blok bekliyordum." 1. bölümün alıştırmasında, satır başına gereksiz bir boşluk eklediğinizde gördüğünüz `unexpected indent` (beklenmeyen girinti) hatası da aynı ailedendir: Python, girintinin bir anlamı olmasını bekler; olması gereken yerde eksikse ya da olmaması gereken yerde varsa itiraz eder.

Girintili blok birden fazla satır içerebilir. Blok, girintinin bittiği yerde biter:

```python
>>> bakiye = 500
>>> fiyat = 200
>>> if bakiye >= fiyat:
...     bakiye -= fiyat
...     print("Satın alma başarılı.")
...
Satın alma başarılı.
>>> print(f"Kalan bakiye: {bakiye}")
Kalan bakiye: 300
```

## 3.2 `else` ve `elif`: Alternatif yollar

Koşul sağlanmadığında başka bir şey yapmak istiyorsanız `else` (değilse) kullanırsınız:

```python
>>> sayi = 7
>>> if sayi % 2 == 0:
...     print("Çift")
... else:
...     print("Tek")
...
Tek
```

İkiden fazla seçenek varsa `elif` ("else if", değilse eğer) devreye girer. Python koşulları **yukarıdan aşağıya** sırayla kontrol eder ve `True` olan **ilk** koşulun bloğunu çalıştırır; geri kalanlara bakmaz bile. Hiçbiri `True` değilse `else` bloğu çalışır:

**Dosya:** `kod/bolum03/kiyafet.py`

```python
sicaklik = float(input("Bugün hava kaç derece? "))

if sicaklik >= 30:
    print("Çok sıcak! İnce giyinin ve bol su için.")
elif sicaklik >= 20:
    print("Hava güzel, tişört yeterli.")
elif sicaklik >= 10:
    print("Serin, yanınıza bir ceket alın.")
else:
    print("Soğuk! Mont, atkı, bere...")

print("İyi günler!")
```

*Çıktı:*

```text
Bugün hava kaç derece? 14
Serin, yanınıza bir ceket alın.
İyi günler!
```

14 derece için Python önce `14 >= 30` koşuluna baktı (yanlış), sonra `14 >= 20`'ye (yanlış), sonra `14 >= 10`'a (doğru!) ve o bloğu çalıştırdı. Koşulların sırası önemlidir: `sicaklik >= 10` kontrolünü en başa koysaydınız, 35 derecede de "Serin" mesajını alırdınız, çünkü 35 de 10'dan büyüktür.

Son satırdaki `print("İyi günler!")` girintili olmadığı için hiçbir koşula ait değildir; her durumda çalışır.

## 3.3 Koşulları birleştirmek: `and`, `or`, `not`

Bazen bir karar birden fazla koşula bağlıdır. Python bunun için üç **mantıksal işleç** (logical operator) sunar:

- `and` (ve): Her iki koşul da doğruysa `True`.
- `or` (veya): Koşullardan en az biri doğruysa `True`.
- `not` (değil): Koşulun tersini verir.

```python
>>> yas = 25
>>> ehliyeti_var = True
>>> yas >= 18 and ehliyeti_var
True
>>> hafta_sonu = False
>>> tatil = True
>>> hafta_sonu or tatil
True
>>> not tatil
False
```

Bir sinema bileti örneği:

```python
>>> yas = 70
>>> ogrenci = False
>>> if yas < 12 or yas >= 65 or ogrenci:
...     print("İndirimli bilet")
... else:
...     print("Tam bilet")
...
İndirimli bilet
```

Python'da aralık kontrolü için çok okunaklı bir kısayol da vardır:

```python
>>> not_ortalamasi = 75
>>> 70 <= not_ortalamasi < 85
True
```

Bu, `70 <= not_ortalamasi and not_ortalamasi < 85` yazmakla aynı şeydir.

### Doğru sayılan ve yanlış sayılan değerler

`if`'ten sonra yalnızca `True`/`False` değil, herhangi bir değer yazabilirsiniz. Python bu durumda değeri mantıksal bir değere yorumlar. Kural basittir: **"Boş" ya da "sıfır" olan her şey yanlış sayılır**; geri kalan her şey doğru sayılır. Yanlış sayılan değerler şunlardır: `False`, `None`, `0`, `0.0`, `""` (boş metin) ve birazdan göreceğimiz boş koleksiyonlar (`[]`, `{}`).

```python
>>> bool("")
False
>>> bool("merhaba")
True
>>> bool(0)
False
>>> bool(None)
False
```

Bu sayede kodunuzu kısaltabilirsiniz:

```python
>>> kullanici_adi = ""
>>> if not kullanici_adi:
...     print("Lütfen bir kullanıcı adı girin.")
...
Lütfen bir kullanıcı adı girin.
```

İngilizcede bu değerlere **truthy** (doğrumsu) ve **falsy** (yanlışımsı) denir. Bu terimleri internette sık göreceksiniz.

## 3.4 `while`: Koşul sağlandıkça tekrarla

Bir işi tekrarlamanın ilk yolu `while` (olduğu sürece) döngüsüdür. `while`, koşulu kontrol eder; koşul doğruysa bloğu çalıştırır, sonra *başa dönüp koşulu yeniden kontrol eder*. Koşul yanlış olana kadar bu böyle devam eder. Her tekrara döngünün bir **adımı** ya da **yinelemesi** (iteration) denir.

```python
>>> geri_sayim = 3
>>> while geri_sayim > 0:
...     print(geri_sayim)
...     geri_sayim -= 1
...
3
2
1
>>> print("Kalkış!")
Kalkış!
```

Döngünün nasıl ilerlediğini adım adım izleyelim:

| Adım | `geri_sayim` | `geri_sayim > 0`? | Ne oldu? |
|---|---|---|---|
| 1 | 3 | Evet | 3 yazdı, değer 2 oldu |
| 2 | 2 | Evet | 2 yazdı, değer 1 oldu |
| 3 | 1 | Evet | 1 yazdı, değer 0 oldu |
| 4 | 0 | Hayır | Döngü bitti |

`geri_sayim -= 1` satırını unutsaydınız ne olurdu? Değer hep 3 kalır, koşul hep doğru olur ve döngü sonsuza kadar sürerdi. Buna **sonsuz döngü** (infinite loop) denir. Başınıza gelirse panik yapmayın: Terminalde **Ctrl + C** tuşlarına basarak çalışan programı durdurabilirsiniz.

`while`, kaç kez tekrar edileceğini önceden bilmediğiniz durumlar için idealdir. Bir sayı tahmin oyunu tam da böyledir: Oyuncunun kaç denemede bulacağını bilemezsiniz.

**Dosya:** `kod/bolum03/tahmin_oyunu.py`

```python
gizli_sayi = 37          # 6. bölümde bunu rastgele seçmeyi öğreneceğiz
deneme_sayisi = 0
bulundu = False

print("1 ile 100 arasında bir sayı tuttum. Bakalım bulabilecek misiniz?")

while not bulundu:
    tahmin = int(input("Tahmininiz: "))
    deneme_sayisi += 1

    if tahmin < gizli_sayi:
        print("Daha büyük bir sayı söyleyin.")
    elif tahmin > gizli_sayi:
        print("Daha küçük bir sayı söyleyin.")
    else:
        bulundu = True

print(f"Tebrikler! {deneme_sayisi} denemede buldunuz.")
```

*Çıktı:*

```text
1 ile 100 arasında bir sayı tuttum. Bakalım bulabilecek misiniz?
Tahmininiz: 50
Daha küçük bir sayı söyleyin.
Tahmininiz: 25
Daha büyük bir sayı söyleyin.
Tahmininiz: 37
Tebrikler! 3 denemede buldunuz.
```

Bu programda `bulundu` değişkeni bir **bayrak** (flag) görevi görüyor: Başta `False`, doğru tahminde `True` oluyor ve döngünün koşulu (`not bulundu`) yanlışa dönüyor.

## 3.5 `for`: Bir dizinin her elemanı için

İkinci döngü türü `for`'dur. `for`, bir dizi değerin üzerinden **tek tek** geçer ve her biri için bloğu çalıştırır. En basit örnek, bir metnin harflerini dolaşmaktır:

```python
>>> for harf in "Ali":
...     print(harf)
...
A
l
i
```

Burada `harf`, her adımda sıradaki değeri taşıyan bir değişkendir. İlk adımda `"A"`, ikincide `"l"`, üçüncüde `"i"` olur. Adını siz seçersiniz; `for h in "Ali"` de çalışırdı, ama anlamlı adlar her zaman daha iyidir.

### `range` ile sayılar üretmek

Belli sayıda tekrar için `range` (aralık) kullanılır. `range(5)` size 0'dan başlayıp 5'e kadar (5 hariç!) sayılar verir:

```python
>>> for i in range(5):
...     print(i)
...
0
1
2
3
4
```

Başlangıç ve bitiş değerini de verebilirsiniz; üçüncü bir değer de adım büyüklüğünü belirler:

```python
>>> for sayi in range(1, 4):
...     print(sayi)
...
1
2
3
>>> for sayi in range(0, 20, 5):
...     print(sayi)
...
0
5
10
15
```

Bitiş değerinin her zaman *hariç* tutulması ilk başta kafa karıştırır; ama sıfırdan sayma alışkanlığıyla birlikte düşündüğünüzde mantıklıdır: `range(5)` tam olarak 5 sayı üretir.

`for` döngüsü ile toplama yapmak çok yaygın bir kalıptır:

```python
>>> toplam = 0
>>> for sayi in range(1, 101):
...     toplam += sayi
...
>>> toplam
5050
```

### `while` mı, `for` mu?

- Kaç kez tekrar edeceğinizi biliyorsanız ya da bir dizinin elemanlarını dolaşıyorsanız: `for`.
- Bir koşul sağlanana kadar devam edecekseniz ve bunun ne zaman olacağını bilmiyorsanız: `while`.

## 3.6 İç içe döngüler

Bir döngünün içine başka bir döngü yerleştirebilirsiniz. Dıştaki döngünün her adımında, içteki döngü baştan sona çalışır. Küçük bir çarpım tablosu:

**Dosya:** `kod/bolum03/carpim_tablosu.py`

```python
for satir in range(1, 6):
    for sutun in range(1, 6):
        print(f"{satir * sutun:4}", end="")
    print()  # satır sonunda alt satıra geç
```

*Çıktı:*

```text
   1   2   3   4   5
   2   4   6   8  10
   3   6   9  12  15
   4   8  12  16  20
   5  10  15  20  25
```

İki yeni ayrıntı var: `f"{satir * sutun:4}"` ifadesindeki `:4`, sayıyı 4 karakterlik bir alana sağa yaslayarak yazar; böylece sütunlar hizalı durur. `print(..., end="")` ise `print`'in her seferinde alt satıra geçme alışkanlığını kapatır. Normalde `print` yazdığı şeyin sonuna görünmez bir "yeni satır" karakteri ekler; `end=""` diyerek bunun yerine hiçbir şey eklememesini söylüyoruz. İçteki döngü bitince tek başına çağrılan `print()` alt satıra geçer.

## 3.7 `break` ve `continue`: Döngünün akışını değiştirmek

Bazen bir döngüyü normal sonuna gelmeden bitirmek ya da bir adımı yarıda kesip sonrakine geçmek istersiniz:

- `break` (kır): Döngüden **hemen çıkar**.
- `continue` (devam et): O adımın geri kalanını atlar ve **sıradaki adıma** geçer.

Aşağıdaki program, bir sayı listesindeki ilk asal sayıyı buluyor. (Köşeli parantez içinde virgülle sıralanmış değerlere **liste** denir; ayrıntılarını bir sonraki bölümde göreceğiz. Şimdilik `for` döngüsünün bir listenin elemanlarını sırayla dolaşabildiğini bilmeniz yeterli.)

**Dosya:** `kod/bolum03/ilk_asal.py`

```python
# Bir listedeki ilk asal sayıyı bulan program.
# Asal sayı: 1'den büyük olan ve yalnızca 1'e ve kendisine bölünebilen sayı.

sayilar = [8, 15, 21, 23, 30, 31]

for sayi in sayilar:
    asal_mi = True
    for bolen in range(2, sayi):
        if sayi % bolen == 0:
            asal_mi = False
            break            # bir bölen bulduk; aramaya devam etmenin anlamı yok

    if not asal_mi:
        print(f"{sayi} asal değil, geçiyorum.")
        continue             # döngünün başına dön, sıradaki sayıya geç

    print(f"İlk asal sayı: {sayi}")
    break                    # aradığımızı bulduk, dış döngüden çık
```

*Çıktı:*

```text
8 asal değil, geçiyorum.
15 asal değil, geçiyorum.
21 asal değil, geçiyorum.
İlk asal sayı: 23
```

Programda üç farklı akış kontrolü çalışıyor:

1. İçteki döngüde `break`: Bir sayının bir böleni bulunduğu anda, diğer bölenleri denemeye gerek kalmaz. Örneğin 8 için 2 bölen olarak bulununca, 3, 4, 5... denenmez.
2. `continue`: Sayı asal değilse, "İlk asal sayı" mesajına hiç ulaşmadan döngünün başına döner.
3. Dıştaki döngüde `break`: Aradığımızı bulduğumuz için 30 ve 31'e hiç bakılmaz.

`break` ve `continue` her zaman **içinde bulundukları en yakın** döngüyü etkiler.

## 3.8 `match`: Çok seçenekli kararlar

Bir değişkenin değerine göre birçok farklı şey yapacaksanız, uzun bir `if-elif` zinciri yerine `match` (eşleştir) kullanabilirsiniz. `match`, Python 3.10 ile gelen nispeten yeni bir özelliktir.

Şimdi bu bölümde öğrendiğimiz her şeyi birleştiren bir program yazalım: Kullanıcı "çıkış" diyene kadar komut bekleyen küçük bir alışveriş asistanı.

**Dosya:** `kod/bolum03/komut_dongusu.py`

```python
# Kullanıcı "çıkış" diyene kadar komutları işleyen küçük bir asistan.

alisveris_sepeti = 0

print("Komutlar: ekle, çıkar, sepet, çıkış")

while True:
    komut = input("> ").strip().lower()

    match komut:
        case "ekle":
            alisveris_sepeti += 1
            print("Sepete bir ürün eklendi.")
        case "çıkar":
            if alisveris_sepeti > 0:
                alisveris_sepeti -= 1
                print("Sepetten bir ürün çıkarıldı.")
            else:
                print("Sepet zaten boş.")
        case "sepet":
            print(f"Sepette {alisveris_sepeti} ürün var.")
        case "çıkış":
            print("Görüşmek üzere!")
            break
        case _:
            print(f"'{komut}' komutunu anlamadım.")
```

Örnek bir oturum:

*Çıktı:*

```text
Komutlar: ekle, çıkar, sepet, çıkış
> ekle
Sepete bir ürün eklendi.
> ekle
Sepete bir ürün eklendi.
> sepet
Sepette 2 ürün var.
> çıkar
Sepetten bir ürün çıkarıldı.
> uç
'uç' komutunu anlamadım.
> çıkış
Görüşmek üzere!
```

- `while True:` bilerek kurulmuş bir sonsuz döngüdür. Koşul her zaman doğru olduğu için döngü kendi kendine bitmez; onu içeriden, `break` ile bitiriyoruz. Bu kalıp, "kullanıcı yeterince oyalandığında" biten etkileşimli programlarda çok yaygındır.
- `match komut:` satırı, `komut`'un değerini sırayla her `case` (durum) ile karşılaştırır ve eşleşen **ilk** durumun bloğunu çalıştırır.
- `case _:` "geri kalan her şey" demektir. Hiçbir durum eşleşmezse bu blok çalışır; `if` zincirindeki `else`'in karşılığıdır.

## 3.9 Bir adım geri çekilip bakalım: Ajan döngüsü

Az önce yazdığımız programın yapısına dikkatle bakın: Bir döngü var; döngünün her adımında program dışarıdan bir girdi alıyor, ona göre bir karar veriyor, bir eylem yapıyor ve "iş bitti mi?" diye soruyor. Bitmediyse başa dönüyor.

Kitabın İkinci Kısmı'nda kuracağımız yapay zekâ ajanları da tam olarak bu yapıdadır:

```text
while görev bitmedi:
    durumu değerlendir       (yapay zekâ modeli düşünür)
    bir eylem seç            (örneğin bir arama yap, bir hesap yap)
    eylemi uygula            (aracı çalıştır)
    sonucu gözlemle          (yeni bilgiyi kaydet)
```

Fark şu ki orada kararları bir `match` bloğu değil, bir dil modeli verecek; "çıkış" komutunu da kullanıcı değil, görevin tamamlandığına karar veren model söyleyecek. LangGraph, bu döngüyü bir **graf** olarak çizmenizi ve yönetmenizi sağlar. Ama temelde yatan fikir, bu bölümde öğrendiğiniz `while` döngüsünden ibarettir.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `IndentationError: expected an indented block` | `if`/`for`/`while` satırından sonra girinti unutulmuş | Bloğu dört boşlukla girintileyin |
| `SyntaxError: expected ':'` | `if`, `for`, `while`, `else` satırının sonunda `:` unutulmuş | İki nokta üst üsteyi ekleyin |
| Program hiç bitmiyor | Sonsuz döngü: koşulu değiştiren satır unutulmuş | Ctrl + C ile durdurun, döngü değişkenini güncellediğinizden emin olun |
| Döngü bir eksik ya da bir fazla çalışıyor | `range`'in bitiş değerinin hariç olduğunu unutmak | `range(1, 11)` 1'den 10'a kadar sayar |
| Yanlış `elif` dalı çalışıyor | Koşullar yanlış sırada | Daha dar koşulları önce yazın |

## Özet

- `if` / `elif` / `else` ile program koşullara göre farklı yollara sapar. Python, doğru olan **ilk** koşulun bloğunu çalıştırır.
- **Girinti**, Python'da bir bloğa nelerin ait olduğunu belirler. Gelenek dört boşluktur.
- `and`, `or`, `not` koşulları birleştirir. Boş ve sıfır değerler (`""`, `0`, `None`, `[]`) yanlış sayılır.
- `while`, koşul doğru olduğu sürece tekrarlar; `for`, bir dizinin elemanlarını tek tek dolaşır. `range(baslangic, bitis, adim)` sayı dizileri üretir; bitiş hariçtir.
- `break` döngüden çıkar, `continue` sıradaki adıma geçer.
- `match` / `case`, bir değeri birçok seçenekle karşılaştırmanın okunaklı yoludur.
- "Girdi al → karar ver → eylem yap → bitti mi?" döngüsü, yapay zekâ ajanlarının da temel yapısıdır.

## Alıştırmalar

1. **Not hesaplayıcı.** Kullanıcıdan 0–100 arası bir puan alın ve harf notunu yazdırın: 90 ve üstü "AA", 80–89 "BA", 70–79 "BB", 60–69 "CB", 50–59 "CC", altı "FF". Puan 0–100 aralığında değilse "Geçersiz puan" yazdırın.
2. **FizzBuzz.** 1'den 20'ye kadar sayıları yazdırın; ama 3'e bölünenlerin yerine "Fizz", 5'e bölünenlerin yerine "Buzz", hem 3'e hem 5'e bölünenlerin yerine "FizzBuzz" yazın. (Bu, programcı mülakatlarında sorulan klasik bir sorudur. Koşulların sırasına dikkat!)
3. **Şifre denemesi.** Doğru şifre `"python123"` olsun. Kullanıcıya en fazla 3 deneme hakkı verin. Doğru girerse "Hoş geldiniz!" yazıp döngüden çıkın; üç denemede de bilemezse "Hesabınız kilitlendi." yazın.
4. **Rakam toplamı.** Kullanıcıdan bir sayı alın ve rakamlarının toplamını bulun (örneğin 4096 → 4+0+9+6 = 19). İpucu: Sayıyı metin olarak alıp `for` ile harflerini dolaşabilirsiniz.

Çözümler: `kod/cozumler/bolum03.py`
