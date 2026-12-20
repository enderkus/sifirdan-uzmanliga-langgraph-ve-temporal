# Bölüm 6: Modüller, Hatalar ve Dosyalar

Programlarınız büyüdükçe üç yeni ihtiyaç ortaya çıkar. Birincisi, kodu tek bir dev dosyada tutmak yerine anlamlı parçalara bölmek. İkincisi, işler ters gittiğinde (bir dosya yoksa, kullanıcı saçma bir şey girdiyse, internet bağlantısı koptuysa) programın çökmek yerine durumu zarifçe idare etmesi. Üçüncüsü, program kapandığında bilgilerin kaybolmaması, yani verileri dosyalara yazıp okumak. Bu bölümde bu üç ihtiyacı karşılayacağız:

- Modüller ve `import`; Python'un standart kütüphanesi
- Kendi modüllerinizi ve paketlerinizi yazmak; `if __name__ == "__main__":`
- İstisnalar: `try`, `except`, `else`, `finally`, `raise`
- Kendi hata türlerinizi tanımlamak
- Yeniden deneme: Geçici hatalarla başa çıkmak
- Dosya okumak ve yazmak; JSON

## 6.1 Modüller ve `import`

Python'da her `.py` dosyası bir **modüldür** (module). Bir modülde tanımlanan fonksiyonları ve değişkenleri, başka bir dosyada `import` (içe aktar) ile kullanabilirsiniz.

Python, kurulumla birlikte gelen yüzlerce hazır modüle sahiptir. Bunların topluluğuna **standart kütüphane** (standard library) denir. "Pilleri de içinde" (batteries included) sloganıyla anılan bu kütüphane; matematikten tarih hesaplamalarına, dosya işlemlerinden internet bağlantılarına kadar pek çok ihtiyacı karşılar. Birkaçını deneyelim:

```python
>>> import math
>>> math.sqrt(144)
12.0
>>> math.pi
3.141592653589793
>>> math.ceil(4.1)
5
```

`import math` dedikten sonra modülün içindekilere `math.` önekiyle erişiriz. Bu önek, bir adın nereden geldiğini açıkça gösterir: `sqrt`'ın `math` modülüne ait olduğunu her okuyan anlar.

Bir modülden yalnızca belirli adları almak istiyorsanız `from ... import ...` yazımını kullanırsınız; bu durumda önek gerekmez:

```python
>>> from math import sqrt, floor
>>> sqrt(81)
9.0
>>> floor(4.9)
4
```

Uzun modül adlarına kısa bir takma ad da verebilirsiniz:

```python
>>> import datetime as dt
>>> dt.date(2026, 1, 1).year
2026
```

### Standart kütüphaneden birkaç kullanışlı modül

**`random`** rastgele seçimler yapar. 3. bölümdeki tahmin oyununda gizli sayıyı elle yazmıştık; artık onu rastgele seçebilirsiniz: `gizli_sayi = random.randint(1, 100)`.

```python
>>> import random
>>> 1 <= random.randint(1, 100) <= 100
True
>>> random.choice(["taş", "kâğıt", "makas"]) in ["taş", "kâğıt", "makas"]
True
```

(Sonuçlar her seferinde farklı olacağı için burada değerlerin kendisini değil, beklenen aralıkta olup olmadıklarını gösterdim.)

**`datetime`** tarih ve saatlerle çalışır:

```python
>>> from datetime import date, timedelta
>>> baslangic = date(2026, 3, 1)
>>> baslangic + timedelta(days=30)
datetime.date(2026, 3, 31)
>>> (date(2026, 12, 31) - date(2026, 1, 1)).days
364
```

`timedelta` bir **zaman aralığını** temsil eder: "30 gün", "2 saat" gibi. Temporal bölümlerinde zaman aşımlarını ve bekleme sürelerini tam olarak `timedelta` ile ifade edeceğiz: `timedelta(seconds=30)`, `timedelta(days=7)`.

**`pathlib`** dosya ve klasör yollarıyla çalışır; birazdan dosya işlemlerinde kullanacağız. **`json`** ise veri alışverişinin ortak dilini konuşur; o da bu bölümde.

## 6.2 Kendi modülünüzü yazmak

Kendi yazdığınız her `.py` dosyası da bir modüldür. Bir alışveriş uygulaması yazdığınızı düşünelim. Hesaplama fonksiyonlarını ayrı bir dosyada toplayalım:

**Dosya:** `kod/bolum06/hesaplar.py`

```python
"""Alışveriş hesaplarıyla ilgili küçük yardımcı fonksiyonlar."""

KDV_ORANI = 0.20


def kdv_ekle(tutar, oran=KDV_ORANI):
    """KDV hariç tutara KDV ekler."""
    return tutar * (1 + oran)


def indirim_uygula(tutar, yuzde):
    """Tutara yüzde cinsinden indirim uygular."""
    return tutar * (1 - yuzde / 100)


if __name__ == "__main__":
    # Bu blok yalnızca dosya doğrudan çalıştırıldığında çalışır,
    # başka bir dosya tarafından içe aktarıldığında çalışmaz.
    print("hesaplar.py doğrudan çalıştırıldı, küçük bir deneme yapılıyor:")
    print(kdv_ekle(100))
    print(indirim_uygula(200, 25))
```

Şimdi aynı klasörde, bu modülü kullanan ikinci bir dosya yazalım:

**Dosya:** `kod/bolum06/ana.py`

```python
import hesaplar
from hesaplar import indirim_uygula

sepet_tutari = 1000

indirimli = indirim_uygula(sepet_tutari, 10)
son_tutar = hesaplar.kdv_ekle(indirimli)

print(f"Sepet: {sepet_tutari} TL")
print(f"%10 indirimle: {indirimli:.2f} TL")
print(f"KDV (%{hesaplar.KDV_ORANI * 100:.0f}) dahil: {son_tutar:.2f} TL")
print(f"hesaplar modülünün adı: {hesaplar.__name__}")
print(f"bu dosyanın adı: {__name__}")
```

```bash
$ uv run ana.py
```

*Çıktı:*

```text
Sepet: 1000 TL
%10 indirimle: 900.00 TL
KDV (%20) dahil: 1080.00 TL
hesaplar modülünün adı: hesaplar
bu dosyanın adı: __main__
```

`import hesaplar` satırı, Python'a "aynı klasördeki `hesaplar.py` dosyasını bul ve içindekileri bana `hesaplar` adı altında ver" der. Dosya adındaki `.py` uzantısı `import` satırına yazılmaz.

Dosyanın sonundaki gizemli bloğa ve çıktının son iki satırına dikkat edin. Her modülün, Python'un kendiliğinden tanımladığı `__name__` adında özel bir değişkeni vardır:

- Bir dosyayı **doğrudan çalıştırdığınızda** (`uv run hesaplar.py`), o dosyanın `__name__` değeri `"__main__"` olur.
- Bir dosya başka bir dosya tarafından **içe aktarıldığında** ise `__name__` değeri modülün adı olur (`"hesaplar"`).

Bu yüzden `if __name__ == "__main__":` bloğu, "bu dosya doğrudan çalıştırıldıysa şunları yap, içe aktarıldıysa yapma" anlamına gelir. `ana.py`'yi çalıştırdığımızda, `hesaplar.py` içe aktarıldığı için oradaki deneme kodları çalışmadı. Ama `hesaplar.py`'yi doğrudan çalıştırırsanız:

*Çıktı:*

```text
hesaplar.py doğrudan çalıştırıldı, küçük bir deneme yapılıyor:
120.0
150.0
```

1\. bölümde `uv init`'in oluşturduğu `main.py` dosyasını hatırlıyor musunuz? Sonunda tam olarak bu kalıp vardı. Artık o dosyanın her satırını okuyabilirsiniz: Bir `main` fonksiyonu tanımlanıyor ve yalnızca dosya doğrudan çalıştırıldığında çağrılıyor.

## 6.3 Paketler

Modüller çoğaldığında onları klasörlerde gruplarsınız. İçinde modüller barındıran bir klasöre **paket** (package) denir. Bir klasörün paket olduğunu Python'a söylemenin geleneksel yolu, içine `__init__.py` adında (boş olabilen) bir dosya koymaktır:

```text
bolum06/
├── magaza/
│   ├── __init__.py
│   ├── urunler.py
│   └── sepet.py
└── paket_kullan.py
```

**Dosya:** `kod/bolum06/magaza/urunler.py`

```python
URUNLER = {
    "kalem": 15.0,
    "defter": 45.0,
    "silgi": 7.5,
}


def fiyat_bul(urun_adi):
    """Ürünün fiyatını döndürür; ürün yoksa KeyError fırlatır."""
    return URUNLER[urun_adi]
```

**Dosya:** `kod/bolum06/magaza/sepet.py`

```python
from magaza.urunler import fiyat_bul


def sepet_toplami(sepet):
    """{ürün: adet} biçimindeki bir sepetin toplam tutarını hesaplar."""
    return sum(fiyat_bul(urun) * adet for urun, adet in sepet.items())
```

**Dosya:** `kod/bolum06/paket_kullan.py`

```python
from magaza.sepet import sepet_toplami
from magaza import urunler

sepetim = {"kalem": 4, "defter": 2}
print(f"Ürün çeşidi: {len(urunler.URUNLER)}")
print(f"Sepet toplamı: {sepet_toplami(sepetim):.2f} TL")
```

*Çıktı:*

```text
Ürün çeşidi: 3
Sepet toplamı: 150.00 TL
```

Paket içindeki modüllere nokta ile ulaşılır: `magaza.sepet`, "magaza paketindeki sepet modülü" demektir. `sepet.py`, aynı paketteki `urunler.py`'den bir fonksiyon alıyor; büyük projeler böyle, birbirine dayanan modüllerden oluşur.

`sepet_toplami` fonksiyonundaki `sum(... for urun, adet in sepet.items())` ifadesi, 4. bölümdeki comprehension'ın köşeli parantezsiz bir türüdür; listeyi bellekte oluşturmadan değerleri doğrudan `sum`'a verir. 9. bölümde bu yapının adını (üreteç) ve nasıl çalıştığını göreceğiz.

### Üçüncü taraf paketler

Standart kütüphane dışındaki paketlere **üçüncü taraf paketler** (third-party packages) denir; LangGraph ve Temporal bunlardandır. 1. bölümde gördüğünüz gibi, onları `uv add` ile projenize eklersiniz:

```bash
$ uv add langgraph
```

Kurulduktan sonra kendi modüllerinizden hiçbir farkları yoktur; `import langgraph` ile kullanırsınız. Python bir modülü içe aktarırken önce çalıştırılan dosyanın klasörüne, sonra standart kütüphaneye, sonra da sanal ortamdaki kurulu paketlere bakar.

> **Dikkat:** Kendi dosyalarınıza standart kütüphanedeki ya da kullandığınız paketlerdeki modüllerle aynı adı vermeyin. Bir dosyaya `random.py` ya da `json.py` adını verirseniz, Python `import random` dediğinizde standart kütüphanedekini değil, sizin dosyanızı bulur ve çok tuhaf hatalar alırsınız. Bu, yeni başlayanların sık düştüğü bir tuzaktır.

## 6.4 İstisnalar: İşler ters gittiğinde

Şimdiye kadar gördüğümüz hatalar (`ValueError`, `KeyError`, `TypeError`...) programı durdurdu. Bu hatalara Python'da **istisna** (exception) denir: Programın normal akışının dışına çıkan, "istisnai" durumlar. Bir istisna ortaya çıktığında Python'un deyişiyle istisna **fırlatılır** (raised). Fırlatılan istisna **yakalanmazsa** (caught), program durur ve geri izleme ekrana basılır.

Ama birçok hata aslında öngörülebilir: Kullanıcı yanlış bir şey yazabilir, aranan dosya olmayabilir, bir ürün stokta bulunmayabilir. Bu durumlarda programın çökmesini değil, durumu idare etmesini isteriz. Bunun aracı `try` / `except` bloğudur:

```python
>>> try:
...     sayi = int("kırk")
... except ValueError:
...     print("Bu bir sayı değil!")
...
Bu bir sayı değil!
```

Python `try` bloğundaki kodu çalıştırmayı **dener**. Bir istisna olursa, `try` bloğunun geri kalanını bırakır ve istisnanın türüyle eşleşen `except` bloğuna atlar. İstisna olmazsa `except` bloğu hiç çalışmaz.

`try` bloğunun tam yapısı dört parçadan oluşur:

**Dosya:** `kod/bolum06/guvenli_hesap.py`

```python
from magaza.sepet import sepet_toplami


def guvenli_toplam(sepet):
    """Sepet toplamını hesaplar; sorunları kullanıcı dostu mesajlara çevirir."""
    try:
        toplam = sepet_toplami(sepet)
    except KeyError as hata:
        print(f"Hata: {hata} adlı ürün mağazada yok.")
        return None
    except TypeError:
        print("Hata: Adetler sayı olmalı.")
        return None
    else:
        print(f"Toplam başarıyla hesaplandı: {toplam:.2f} TL")
        return toplam
    finally:
        print("(hesaplama denemesi bitti)")


guvenli_toplam({"kalem": 2, "silgi": 4})
print()
guvenli_toplam({"kalem": 2, "cetvel": 1})
print()
guvenli_toplam({"defter": "iki"})
```

*Çıktı:*

```text
Toplam başarıyla hesaplandı: 60.00 TL
(hesaplama denemesi bitti)

Hata: 'cetvel' adlı ürün mağazada yok.
(hesaplama denemesi bitti)

Hata: Adetler sayı olmalı.
(hesaplama denemesi bitti)
```

- **`try`**: Hata çıkarabilecek kod.
- **`except HataTuru`**: O türden bir hata olursa çalışacak kod. Birden fazla `except` yazarak farklı hatalara farklı tepkiler verebilirsiniz. `as hata` diyerek istisna nesnesinin kendisine erişebilir, mesajını kullanabilirsiniz.
- **`else`** (isteğe bağlı): `try` bloğu **hatasız** biterse çalışır. "Her şey yolunda gittiyse şunu yap" kodunu buraya koymak, `try` bloğunu yalnızca gerçekten hata çıkarabilecek satırlarla sınırlı tutmanızı sağlar.
- **`finally`** (isteğe bağlı): Hata olsa da olmasa da, hatta `return` ile fonksiyondan çıkılsa bile **her durumda** çalışır. Açılan bir bağlantıyı kapatmak, geçici bir dosyayı silmek gibi temizlik işleri buraya konur.

Bir ayrıntı: `KeyError` yakalandığında `hata` değişkenini yazdırınca `'cetvel'` gördük. Hatanın oluştuğu yer `sepet.py` içindeki `fiyat_bul` fonksiyonuydu, ama onu `guvenli_hesap.py`'de yakaladık. İstisnalar, yakalanana kadar fonksiyon çağrı zinciri boyunca yukarı doğru "kabarcık gibi" yükselir. Bu sayede hatayı, onunla ne yapılacağını bilen seviyede yakalayabilirsiniz.

### İstisna yakalarken dikkat edilecekler

İstisnaları yakalamak güçlü bir araçtır, ama yanlış kullanıldığında hataları gizleyip sorunları büyütür. Üç altın kural:

1. **Yalnızca beklediğiniz hataları yakalayın.** `except ValueError:` iyidir; her şeyi yakalayan çıplak `except:` ya da `except Exception:` ise yazım hatalarınızı bile sessizce yutar. Genel yakalama yalnızca programın en dış katmanında, "ne olursa olsun kaydını tut" amacıyla kullanılmalıdır.
2. **Hatayı yutmayın.** `except: pass` yazmak, yangın alarmının pilini çıkarmak gibidir. Bir hatayı yakalıyorsanız onunla anlamlı bir şey yapın: kullanıcıya bildirin, kaydını tutun, varsayılan bir değer kullanın ya da yeniden deneyin.
3. **`try` bloğunu küçük tutun.** Yalnızca hata çıkarmasını beklediğiniz satırları `try`'ın içine koyun.

## 6.5 İstisna fırlatmak ve kendi hata türleriniz

Kendi fonksiyonlarınızda da, bir şeyin yanlış gittiğini bildirmek için istisna fırlatabilirsiniz. Bunun için `raise` kullanılır:

**Dosya:** `kod/bolum06/kendi_hatamiz.py`

```python
class YetersizBakiyeHatasi(Exception):
    """Hesapta işlem için yeterli para olmadığında fırlatılır."""


def para_cek(bakiye, miktar):
    if miktar <= 0:
        raise ValueError("Çekilecek miktar pozitif olmalı")
    if miktar > bakiye:
        raise YetersizBakiyeHatasi(f"Bakiye {bakiye} TL, istenen {miktar} TL")
    return bakiye - miktar


print(para_cek(500, 200))
print(para_cek(500, 800))
```

*Çıktı:*

```text
300
Traceback (most recent call last):
  File "kendi_hatamiz.py", line 14, in <module>
    print(para_cek(500, 800))
          ~~~~~~~~^^^^^^^^^^
  File "kendi_hatamiz.py", line 9, in para_cek
    raise YetersizBakiyeHatasi(f"Bakiye {bakiye} TL, istenen {miktar} TL")
YetersizBakiyeHatasi: Bakiye 500 TL, istenen 800 TL
```

İki farklı yaklaşım görüyorsunuz:

- Miktar negatifse yerleşik `ValueError`'ı fırlatıyoruz, çünkü "değer uygun değil" durumunu en iyi o anlatıyor.
- Bakiye yetersizse kendi tanımladığımız `YetersizBakiyeHatasi`'nı fırlatıyoruz. `class YetersizBakiyeHatasi(Exception):` satırı, `Exception` türünden türeyen yeni bir hata türü tanımlıyor. `class` ve "türetme" kavramlarını bir sonraki bölümde öğreneceğiz; şimdilik bu satırı "yeni bir hata türü oluşturmanın kalıbı" olarak ezberleyebilirsiniz.

Neden kendi hata türümüzü tanımladık? Çünkü bu fonksiyonu kullanan kod, "bakiye yetersiz" durumunu diğer bütün hatalardan ayırt edip özel bir tepki vermek isteyebilir (örneğin kullanıcıya "Bakiyenizi kontrol edin" demek). `except YetersizBakiyeHatasi:` yazarak yalnızca bu durumu yakalayabilir.

Geri izlemeyi okumayı da pekiştirelim. Bu sefer iki seviye var: En altta hatanın fırlatıldığı yer (`para_cek` içinde, 9. satır), onun üstünde ise o fonksiyonun çağrıldığı yer (14. satır). Geri izleme, aşağıdan yukarıya okunduğunda "hata nerede oluştu, oraya nasıl gelindi" hikâyesini anlatır.

## 6.6 Yeniden denemek: Geçici hatalarla yaşamak

Bazı hatalar kalıcıdır: Bakiye yetersizse, bir saniye sonra tekrar denemek bir şeyi değiştirmez. Ama bazı hatalar **geçicidir**: İnternet bağlantısı bir anlığına kopmuş, karşıdaki sunucu o an çok yoğun olabilir. Bu tür hatalarda en iyi strateji biraz bekleyip **yeniden denemektir**.

Yapay zekâ uygulamalarında bu çok önemlidir: Dil modeli servisleri zaman zaman aşırı yüklenir, ağ istekleri zaman aşımına uğrar. Aşağıdaki program, ilk iki çağrıda başarısız olan bir servisi taklit ediyor ve onu yeniden deneyerek çağırıyor:

**Dosya:** `kod/bolum06/yeniden_dene.py`

```python
import time


class GeciciHata(Exception):
    """Tekrar denendiğinde düzelebilecek hatalar (ör. ağ kesintisi)."""


deneme_sayaci = 0


def hava_durumu_getir(sehir):
    """Bir hava durumu servisini taklit eder: ilk iki çağrıda 'ağ hatası' verir."""
    global deneme_sayaci  # yalnızca bu taklit için; gerçek kodda kaçının
    deneme_sayaci += 1
    if deneme_sayaci < 3:
        raise GeciciHata("servise ulaşılamadı")
    return {"sehir": sehir, "sicaklik": 18}


def yeniden_deneyerek(islem, *args, deneme_hakki=5, bekleme=0.1):
    """Geçici hatalarda işlemi, her seferinde bekleme süresini ikiye katlayarak tekrarlar."""
    for deneme in range(1, deneme_hakki + 1):
        try:
            return islem(*args)
        except GeciciHata as hata:
            print(f"  {deneme}. deneme başarısız: {hata}. {bekleme:.1f} sn sonra tekrar...")
            time.sleep(bekleme)
            bekleme *= 2
    raise RuntimeError(f"{deneme_hakki} denemede de başarılamadı")


sonuc = yeniden_deneyerek(hava_durumu_getir, "İzmir")
print(f"Sonuç: {sonuc}")
```

*Çıktı:*

```text
  1. deneme başarısız: servise ulaşılamadı. 0.1 sn sonra tekrar...
  2. deneme başarısız: servise ulaşılamadı. 0.2 sn sonra tekrar...
Sonuç: {'sehir': 'İzmir', 'sicaklik': 18}
```

`yeniden_deneyerek` fonksiyonu, bu bölümde ve önceki bölümde öğrendiklerimizi birleştiriyor:

- İşlemi bir **fonksiyon olarak** alıyor (`islem`) ve `*args` ile ona argümanları iletiyor. Böylece herhangi bir fonksiyonu yeniden deneyebilir.
- Yalnızca `GeciciHata`'yı yakalıyor. Başka türden bir hata (örneğin bir yazım hatası) olursa, onu yeniden denemenin anlamı olmadığı için hata olduğu gibi yükselir.
- Her başarısız denemeden sonra bekleme süresini ikiye katlıyor: 0.1, 0.2, 0.4 saniye... Bu tekniğe **üstel geri çekilme** (exponential backoff) denir. Zaten zorlanan bir servise saniyede yüz istek göndermek yerine, ona giderek artan nefes alma süreleri tanır.
- Deneme hakkı biterse pes edip kendi hatasını fırlatıyor.
- `time.sleep(saniye)`, programı belirtilen süre kadar bekletir.

Bu kalıp o kadar yaygındır ki birçok kütüphane hazır olarak sunar. Ama bu basit yaklaşımın ciddi bir zayıflığı var: Program yeniden denemeler sırasında çökerse (bilgisayar kapanırsa, işlem sonlandırılırsa) "kaçıncı denemedeydim, hangi adımları bitirmiştim" bilgisi kaybolur. Üstelik çok adımlı bir işte, başarıyla biten adımlar da baştan çalıştırılır. **Temporal**, yeniden denemeyi işte bu sorunları çözecek şekilde, programınızın dışında tutulan kalıcı bir kayıtla yapar. Bu bölümde elle yazdığımız mantığı 23. bölümde tek bir satırlık ayarla, üstelik çökmelere dayanıklı biçimde elde edeceğiz.

## 6.7 Dosyalarla çalışmak

Program kapandığında değişkenlerdeki her şey kaybolur. Bilgiyi kalıcı kılmanın en basit yolu onu bir **dosyaya** yazmaktır. Python'da dosya işlemleri için iki yaklaşım vardır. Modern ve en sade olanı `pathlib` modülündeki `Path` nesnesidir:

```python
>>> from pathlib import Path
>>> dosya = Path("not.txt")
>>> dosya.write_text("İlk satır\nİkinci satır\n", encoding="utf-8")
23
>>> dosya.read_text(encoding="utf-8")
'İlk satır\nİkinci satır\n'
>>> dosya.exists()
True
>>> dosya.suffix
'.txt'
```

`write_text` dosyayı oluşturur (varsa içeriğinin üzerine yazar) ve yazdığı karakter sayısını döndürür; `read_text` dosyanın tüm içeriğini tek bir metin olarak okur.

> **Önemli:** `encoding="utf-8"` argümanını her zaman verin. **Kodlama** (encoding), metnin dosyada hangi kurallarla baytlara dönüştürüldüğünü belirler. UTF-8, dünyadaki neredeyse bütün karakterleri (Türkçe harfler dahil) destekleyen evrensel standarttır. Belirtmezseniz Python işletim sisteminin varsayılanını kullanır; bu da özellikle Windows'ta Türkçe karakterlerin bozulmasına ya da `UnicodeDecodeError` hatasına yol açabilir.

İkinci yaklaşım, yerleşik `open` fonksiyonudur. Büyük dosyaları satır satır işlemek ya da bir dosyanın sonuna ekleme yapmak için kullanılır:

```python
>>> with open("not.txt", "a", encoding="utf-8") as f:
...     f.write("Üçüncü satır\n")
...
13
>>> with open("not.txt", encoding="utf-8") as f:
...     for satir in f:
...         print(satir.strip())
...
İlk satır
İkinci satır
Üçüncü satır
```

`open`'ın ikinci argümanı **kip**tir (mode): `"r"` okuma (varsayılan), `"w"` yazma (dosyayı sıfırlar), `"a"` ekleme (append, sonuna yazar). `with` ifadesi ise dosyanın işiniz bitince, hata olsa bile, **otomatik olarak kapatılmasını** garanti eder. `with`'in nasıl çalıştığını 9. bölümde göreceğiz; şimdilik dosya açarken her zaman `with` kullanın.

Var olmayan bir dosyayı okumaya çalışırsanız `FileNotFoundError` alırsınız; bu da yakalanabilecek bir istisnadır:

```python
>>> try:
...     Path("olmayan.txt").read_text(encoding="utf-8")
... except FileNotFoundError:
...     print("Dosya bulunamadı.")
...
Dosya bulunamadı.
```

## 6.8 JSON: Verinin ortak dili

Düz metin, bir alışveriş listesi için yeterlidir; ama sözlükler ve listelerden oluşan yapılandırılmış veriyi saklamak için bir biçime ihtiyacımız var. **JSON** (JavaScript Object Notation), bu iş için dünyanın ortak dilidir. Web servisleri, yapay zekâ API'leri, yapılandırma dosyaları... Hepsi JSON konuşur. Neyse ki JSON, Python'un sözlük ve listelerine neredeyse birebir benzer.

`json` modülünün iki temel fonksiyonu vardır: `json.dumps` bir Python değerini JSON metnine çevirir (dump string, "metne dök"), `json.loads` ise bir JSON metnini Python değerine çevirir (load string, "metinden yükle"):

```python
>>> import json
>>> kitap = {"baslik": "LangGraph ve Temporal", "yil": 2026, "konular": ["ajan", "iş akışı"], "basildi": True}
>>> metin = json.dumps(kitap, ensure_ascii=False)
>>> metin
'{"baslik": "LangGraph ve Temporal", "yil": 2026, "konular": ["ajan", "iş akışı"], "basildi": true}'
>>> geri = json.loads(metin)
>>> geri["konular"][1]
'iş akışı'
>>> geri == kitap
True
```

Birkaç küçük farka dikkat edin: JSON'da metinler her zaman çift tırnak kullanır, `True` küçük harfle `true` olur, `None` ise `null`. `ensure_ascii=False`, Türkçe karakterlerin `\u015f` gibi kaçış dizilerine dönüştürülmeden, okunur biçimde yazılmasını sağlar. `indent=2` ise çıktıyı girintili ve okunaklı kılar.

Şimdi bölümde öğrendiklerimizi birleştiren bir program yazalım: Görevlerini bir JSON dosyasında saklayan bir görev defteri.

**Dosya:** `kod/bolum06/gorev_defteri.py`

```python
import json
from pathlib import Path

DOSYA = Path("gorevler.json")


def gorevleri_yukle():
    """Görevleri dosyadan okur; dosya yoksa ya da bozuksa boş liste döndürür."""
    try:
        metin = DOSYA.read_text(encoding="utf-8")
        return json.loads(metin)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        print("Uyarı: görev dosyası bozuk, boş listeyle başlanıyor.")
        return []


def gorevleri_kaydet(gorevler):
    """Görevleri okunaklı JSON olarak dosyaya yazar."""
    metin = json.dumps(gorevler, ensure_ascii=False, indent=2)
    DOSYA.write_text(metin, encoding="utf-8")


def gorev_ekle(gorevler, baslik):
    """Listeye yeni bir görev ekler ve yeni listeyi döndürür."""
    yeni = {"id": len(gorevler) + 1, "baslik": baslik, "tamamlandi": False}
    return gorevler + [yeni]


def gorev_tamamla(gorevler, gorev_id):
    """Belirtilen görevi tamamlanmış olarak işaretler."""
    return [
        {**g, "tamamlandi": True} if g["id"] == gorev_id else g
        for g in gorevler
    ]


# Örneğin her çalıştırmada aynı sonucu vermesi için temiz başlıyoruz.
DOSYA.unlink(missing_ok=True)

gorevler = gorevleri_yukle()
print(f"Başlangıçta {len(gorevler)} görev var.")

gorevler = gorev_ekle(gorevler, "LangGraph bölümünü oku")
gorevler = gorev_ekle(gorevler, "Temporal'ı kur")
gorevler = gorev_tamamla(gorevler, 1)
gorevleri_kaydet(gorevler)

print("Dosyaya yazılan içerik:")
print(DOSYA.read_text(encoding="utf-8"))

yeniden_okunan = gorevleri_yukle()
bekleyenler = [g["baslik"] for g in yeniden_okunan if not g["tamamlandi"]]
print(f"Bekleyen görevler: {bekleyenler}")
```

*Çıktı:*

```text
Başlangıçta 0 görev var.
Dosyaya yazılan içerik:
[
  {
    "id": 1,
    "baslik": "LangGraph bölümünü oku",
    "tamamlandi": true
  },
  {
    "id": 2,
    "baslik": "Temporal'ı kur",
    "tamamlandi": false
  }
]
Bekleyen görevler: ["Temporal'ı kur"]
```

Bu programda dikkat edilecek noktalar:

- `gorevleri_yukle`, iki farklı sorunu iki farklı şekilde ele alıyor: Dosya hiç yoksa (ilk çalıştırma) bu normal bir durumdur, sessizce boş liste döner. Dosya bozuksa (biri elle düzenleyip bozmuşsa) kullanıcı uyarılır. `json.JSONDecodeError`, `json` modülünün tanımladığı kendi hata türüdür.
- `gorev_ekle` ve `gorev_tamamla`, listeyi yerinde değiştirmiyor; **yeni bir liste döndürüyor**. `gorevler + [yeni]` iki listeyi birleştirip yeni bir liste üretir. `{**g, "tamamlandi": True}` ise eski görev sözlüğünü kopyalayıp tek bir alanını değiştiren yeni bir sözlük oluşturur. Önceki bölümde konuştuğumuz "güncelleme döndür, yerinde değiştirme" ilkesinin pratikteki hâli bu.
- Veriyi okuma/yazma (yan etkili işler) `gorevleri_yukle` ve `gorevleri_kaydet` fonksiyonlarında toplanmış; ekleme ve tamamlama mantığı ise saf fonksiyonlarda. Bu ayrım, mantığı dosyaya hiç dokunmadan test etmeyi mümkün kılar.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `ModuleNotFoundError: No module named '...'` | Paket kurulmamış ya da dosya başka bir klasörde | `uv add paket` ile kurun; programı `uv run` ile çalıştırın; dosya yolunu kontrol edin |
| Standart modül tuhaf davranıyor (`AttributeError: module 'random' has no attribute ...`) | Kendi dosyanıza standart modülle aynı adı vermişsiniz | Dosyanızın adını değiştirin |
| Türkçe karakterler bozuk ya da `UnicodeDecodeError` | Kodlama belirtilmemiş | Her dosya işleminde `encoding="utf-8"` verin |
| `FileNotFoundError` | Dosya yok ya da program başka bir klasörden çalıştırılmış | Dosya yolunu ve terminalin çalışma dizinini kontrol edin |
| Hatalar kayboluyor, program "sessizce" yanlış çalışıyor | Çıplak `except:` ya da `except: pass` | Yalnızca beklenen hata türlerini yakalayın ve onlarla bir şey yapın |
| `TypeError: Object of type ... is not JSON serializable` | JSON'un bilmediği bir tipi (ör. tarih) yazmaya çalışmak | Önce metne ya da sayıya çevirin |

## Özet

- Her `.py` dosyası bir **modüldür**; `import modul` ya da `from modul import ad` ile kullanılır. `__init__.py` içeren klasörler **pakettir**.
- **Standart kütüphane** zengindir: `math`, `random`, `datetime` (`timedelta`), `pathlib`, `json`, `time`...
- `if __name__ == "__main__":` bloğu yalnızca dosya doğrudan çalıştırıldığında çalışır.
- **İstisnalar** `try` / `except` ile yakalanır; `else` başarı durumunda, `finally` her durumda çalışır. Yalnızca beklediğiniz hataları yakalayın, hataları yutmayın.
- `raise` ile istisna fırlatılır; `class BenimHatam(Exception):` ile kendi hata türünüzü tanımlarsınız.
- **Geçici hatalar** üstel geri çekilmeyle yeniden denenir. Temporal bunu kalıcı ve çökmelere dayanıklı biçimde yapar.
- Dosyalar `Path.read_text` / `write_text` ya da `with open(...)` ile okunup yazılır. **Her zaman `encoding="utf-8"` kullanın.**
- **JSON**, yapılandırılmış verinin ortak dilidir; `json.dumps` / `json.loads` ile Python değerleri ve JSON metni arasında dönüşüm yapılır.

## Alıştırmalar

1. **Güvenli sayı girişi.** Kullanıcıdan bir tam sayı isteyen `sayi_iste(soru)` fonksiyonu yazın. Kullanıcı sayı olmayan bir şey girerse "Lütfen geçerli bir sayı girin." deyip tekrar sorsun; geçerli bir sayı gelene kadar devam etsin. (İpucu: `while True` + `try`/`except ValueError` + `return`.)
2. **Modüle ayırın.** 5. bölümdeki `bki_hesapla` ve `bki_yorumla` fonksiyonlarını `saglik.py` adlı bir modüle taşıyın; modülün `if __name__ == "__main__":` bloğunda küçük bir deneme olsun. Başka bir dosyadan modülü içe aktarıp kullanın.
3. **Doğrulayan fonksiyon.** Bir e-posta adresi alan ve geçerli değilse `ValueError` fırlatan `eposta_dogrula(adres)` fonksiyonu yazın. Kurallar: tam olarak bir `@` içermeli, `@`'den önce ve sonra en az bir karakter olmalı, `@`'den sonraki kısımda nokta olmalı. Birkaç geçerli ve geçersiz adresi `try`/`except` ile deneyin.
4. **Kalıcı sayaç.** Her çalıştırıldığında kaçıncı kez çalıştırıldığını yazan bir program yazın: Sayıyı `sayac.json` dosyasında saklasın, dosya yoksa 0'dan başlasın.

Çözümler: `kod/cozumler/bolum06.py`
