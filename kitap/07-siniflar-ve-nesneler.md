# Bölüm 7: Sınıflar ve Nesneler

Önceki bölümlerde veriyi (sözlükler, listeler) ve davranışı (fonksiyonlar) ayrı ayrı ele aldık. Bir banka hesabını düşünün: Bir sahibi ve bakiyesi vardır (veri); para yatırılabilir, çekilebilir (davranış). Bu ikisini bir arada tutmak doğal olmaz mıydı? **Nesne yönelimli programlama** (object-oriented programming, kısaca OOP) tam olarak bu fikre dayanır: Birbirine ait veriyi ve davranışı tek bir pakette, bir **nesnede** toplamak.

Bu bölümde şunları öğreneceksiniz:

- Sınıf ve nesne kavramları; `__init__` ve `self`
- Nitelikler ve metotlar
- Özel metotlar: nesnelerinize Python'un diliyle konuşmayı öğretmek
- Kalıtım: Var olan bir sınıfı genişletmek
- `dataclass`: Veri taşıyan sınıfları zahmetsizce yazmak
- `Enum`: Sabit seçenekler kümesi

Bu konular, kitabın ilerleyen kısımlarında doğrudan karşınıza çıkacak. LangChain'in mesajları (`HumanMessage`, `AIMessage`) birer nesnedir; LangGraph'ta durumu sınıflarla tanımlayacağız; Temporal'da ise iş akışları ve aktivite girdileri sınıflar ve `dataclass`'larla yazılır.

## 7.1 Her şey bir nesnedir

Aslında baştan beri nesnelerle çalışıyorsunuz. Python'da her değer bir **nesnedir** (object): `42` bir nesne, `"Merhaba"` bir nesne, bir liste bir nesne. Her nesnenin bir tipi vardır ve tipi, nesnenin hangi verileri taşıdığını ve hangi metotlara sahip olduğunu belirler:

```python
>>> isim = "ada"
>>> type(isim)
<class 'str'>
>>> isim.upper()
'ADA'
```

`type` bize `<class 'str'>` diyor. **Sınıf** (class), bir nesne türünün **şablonudur**; o türden nesnelerin neye sahip olacağını ve ne yapabileceğini tarif eder. `str` sınıfı, bütün metinlerin `upper()` gibi metotlara sahip olacağını söyler. Tek tek metinler ise bu sınıfın **örnekleridir** (instances).

Bir benzetmeyle: Sınıf, bir kurabiye kalıbıdır; nesneler ise o kalıpla kesilmiş kurabiyeler. Hepsi aynı şekildedir, ama her birinin kendi süslemesi (kendi verisi) olabilir.

Şimdi kendi kalıbımızı yapalım.

## 7.2 İlk sınıfınız

**Dosya:** `kod/bolum07/banka_hesabi.py`

```python
class YetersizBakiyeHatasi(Exception):
    """Hesapta işlem için yeterli para olmadığında fırlatılır."""


class BankaHesabi:
    """Basit bir banka hesabı."""

    def __init__(self, sahip, bakiye=0):
        self.sahip = sahip
        self.bakiye = bakiye
        self.hareketler = []

    def yatir(self, miktar):
        """Hesaba para yatırır."""
        if miktar <= 0:
            raise ValueError("Yatırılan miktar pozitif olmalı")
        self.bakiye += miktar
        self.hareketler.append(f"+{miktar}")

    def cek(self, miktar):
        """Hesaptan para çeker."""
        if miktar > self.bakiye:
            raise YetersizBakiyeHatasi(f"Bakiye {self.bakiye} TL, istenen {miktar} TL")
        self.bakiye -= miktar
        self.hareketler.append(f"-{miktar}")

    def __repr__(self):
        return f"BankaHesabi(sahip={self.sahip!r}, bakiye={self.bakiye})"


ayse = BankaHesabi("Ayşe", 1000)
mehmet = BankaHesabi("Mehmet")

ayse.yatir(500)
ayse.cek(200)
mehmet.yatir(300)

print(ayse)
print(mehmet)
print(f"Ayşe'nin hareketleri: {ayse.hareketler}")

try:
    mehmet.cek(1000)
except YetersizBakiyeHatasi as hata:
    print(f"İşlem reddedildi: {hata}")

print(type(ayse))
print(isinstance(ayse, BankaHesabi))
```

*Çıktı:*

```text
BankaHesabi(sahip='Ayşe', bakiye=1300)
BankaHesabi(sahip='Mehmet', bakiye=300)
Ayşe'nin hareketleri: ['+500', '-200']
İşlem reddedildi: Bakiye 300 TL, istenen 1000 TL
<class '__main__.BankaHesabi'>
True
```

Bu kodu parça parça inceleyelim.

**`class BankaHesabi:`** yeni bir sınıf tanımlar. Sınıf adları, değişken ve fonksiyonlardan farklı olarak, her kelimenin baş harfi büyük yazılır: `BankaHesabi`, `SiparisDurumu`. Bu yazım biçimine **PascalCase** denir. Bir adın büyük harfle başlaması, onun bir sınıf olduğunun işaretidir.

**`def __init__(self, sahip, bakiye=0):`** sınıfın **kurucu metodudur** (constructor; adı "initialize", yani "ilk değerleri ver" kelimesinden gelir). `BankaHesabi("Ayşe", 1000)` yazdığınızda Python yeni, boş bir nesne oluşturur ve onu hazırlamak için hemen `__init__`'i çağırır. Adının başındaki ve sonundaki çift alt çizgiler, bunun Python'un özel olarak tanıdığı bir metot olduğunu gösterir. Bu tür adlara İngilizcede "double underscore" kısaltmasıyla **dunder** denir.

**`self`** her metodun ilk parametresidir ve **üzerinde çalışılan nesnenin kendisini** temsil eder. `ayse.yatir(500)` yazdığınızda Python bunu perde arkasında `BankaHesabi.yatir(ayse, 500)` olarak çağırır; yani `self` parametresine `ayse` nesnesi gelir. Metodu çağırırken `self`'i siz vermezsiniz, Python verir. Ama metodu tanımlarken onu ilk parametre olarak yazmak zorundasınız.

**`self.sahip = sahip`** nesneye bir **nitelik** (attribute) ekler. Nitelikler nesnenin verileridir ve nesneyle birlikte yaşar. Burada soldaki `self.sahip` nesnenin niteliği, sağdaki `sahip` ise `__init__`'e verilen parametredir; aynı adı taşımaları bir gelenektir, zorunluluk değildir.

**`def yatir(self, miktar):`** bir **metot** (method), yani sınıfın içinde tanımlanmış bir fonksiyondur. Metotlar nesnenin niteliklerine `self` üzerinden erişir ve onları değiştirebilir.

Çıktıda gördüğünüz gibi `ayse` ve `mehmet` aynı kalıptan çıkmış ama tamamen bağımsız iki nesnedir; her birinin kendi bakiyesi ve kendi hareket listesi var. Ayşe'nin hesabına yapılan işlem Mehmet'inkini etkilemedi.

`isinstance(nesne, Sinif)`, bir nesnenin belirli bir sınıfın örneği olup olmadığını sorar. Bu fonksiyon, ileride LangChain mesajlarının türünü kontrol ederken işinize yarayacak: "Bu mesaj modelden mi geldi, kullanıcıdan mı?"

### Hatalar da birer sınıf

İlk satırlara dikkat edin: `class YetersizBakiyeHatasi(Exception):`. 6. bölümde "şimdilik ezberleyin" dediğim kalıbı artık okuyabilirsiniz: `Exception` sınıfından **türeyen** yeni bir sınıf tanımlıyoruz. Türetme (kalıtım) kavramını birazdan göreceğiz. İçinde yalnızca bir belgeleme dizesi olması yeterli; davranışının tamamını `Exception`'dan devralıyor.

## 7.3 Özel metotlar

`print(ayse)` yazdığımızda ekranda `BankaHesabi(sahip='Ayşe', bakiye=1300)` gördük. Bunu sağlayan, sınıfta tanımladığımız `__repr__` metodudur. Onu tanımlamasaydık Python şöyle bir şey yazardı: `<__main__.BankaHesabi object at 0x7f3a2c1b5e10>`. Pek bilgilendirici değil.

`__repr__` (representation, "temsil"), nesnenin metin olarak nasıl gösterileceğini belirler. İyi bir gelenek, `__repr__`'in nesneyi yeniden oluşturan koda benzeyen bir metin döndürmesidir; böylece hata ayıklarken nesnenin içinde ne olduğunu bir bakışta görürsünüz.

Python'da buna benzer onlarca özel metot vardır. Her biri, nesnenizin Python'un yerleşik bir işlemine nasıl tepki vereceğini belirler:

| Metot | Ne zaman çağrılır? |
|---|---|
| `__init__(self, ...)` | Nesne oluşturulurken |
| `__repr__(self)` | `print()`, `repr()`, etkileşimli kabukta gösterim |
| `__str__(self)` | `print()` ve `str()` (tanımlıysa `__repr__`'den önce tercih edilir) |
| `__eq__(self, diger)` | `nesne1 == nesne2` |
| `__len__(self)` | `len(nesne)` |
| `__lt__(self, diger)` | `nesne1 < nesne2` (sıralama için) |

Kısa bir örnek:

```python
>>> class CalmaListesi:
...     def __init__(self, ad):
...         self.ad = ad
...         self.sarkilar = []
...     def ekle(self, sarki):
...         self.sarkilar.append(sarki)
...     def __len__(self):
...         return len(self.sarkilar)
...
>>> liste = CalmaListesi("Yolculuk")
>>> liste.ekle("Uzun İnce Bir Yoldayım")
>>> liste.ekle("Gesi Bağları")
>>> len(liste)
2
```

`__len__`'i tanımladığımız için kendi nesnemiz `len()` ile, tıpkı bir liste gibi çalışabiliyor.

## 7.4 Kalıtım

Bazen yeni bir sınıf, var olan bir sınıfın "özel bir türüdür". Kedi bir hayvandır; vadeli hesap bir banka hesabıdır. Bu ilişkiyi **kalıtım** (inheritance) ile ifade ederiz: Yeni sınıf, var olan sınıfın bütün niteliklerini ve metotlarını **devralır**, üstüne kendine özgü olanları ekler ya da bazılarını değiştirir.

**Dosya:** `kod/bolum07/kalitim.py`

```python
class Hayvan:
    def __init__(self, ad):
        self.ad = ad

    def ses_cikar(self):
        return "..."

    def tanit(self):
        return f"Ben {self.ad}. {self.ses_cikar()}"


class Kedi(Hayvan):
    def ses_cikar(self):
        return "Miyav!"


class Kopek(Hayvan):
    def __init__(self, ad, cins):
        super().__init__(ad)          # üst sınıfın __init__'ini çalıştır
        self.cins = cins

    def ses_cikar(self):
        return "Hav hav!"

    def tanit(self):
        temel = super().tanit()       # üst sınıfın tanit() sonucunu al
        return f"{temel} ({self.cins} cinsiyim.)"


hayvanlar = [Kedi("Tekir"), Kopek("Karabaş", "Kangal"), Hayvan("Gizemli")]
for hayvan in hayvanlar:
    print(hayvan.tanit())

print(isinstance(hayvanlar[0], Hayvan))
print(issubclass(Kopek, Hayvan))
```

*Çıktı:*

```text
Ben Tekir. Miyav!
Ben Karabaş. Hav hav! (Kangal cinsiyim.)
Ben Gizemli. ...
True
True
```

- **`class Kedi(Hayvan):`** "Kedi, Hayvan'dan türer" demektir. `Hayvan` **üst sınıf** (superclass, parent), `Kedi` **alt sınıftır** (subclass, child).
- `Kedi` sınıfında `__init__` ya da `tanit` yazmadık; ikisini de `Hayvan`'dan devraldı. Yalnızca `ses_cikar` metodunu yeniden tanımladı. Bir alt sınıfın üst sınıftaki bir metodu yeniden tanımlamasına **ezme** (overriding) denir.
- En ilginç kısım şu: `tanit` metodu `Hayvan` sınıfında yazılı ve içinde `self.ses_cikar()` çağırıyor. Bir kedi nesnesi için çağrıldığında, `self` bir kedi olduğu için **kedinin** `ses_cikar`'ı çalışıyor. Aynı kod, nesnenin türüne göre farklı davranıyor. Bu özelliğe **çok biçimlilik** (polymorphism) denir. Döngüde her hayvana aynı `tanit()` çağrısını yaptık, ama her biri kendi sesini çıkardı.
- **`super()`**, üst sınıfa erişmenin yoludur. `Kopek` sınıfı kendi `__init__`'ini yazıyor çünkü `cins` adında ek bir nitelik istiyor; ama `ad` niteliğini hazırlama işini tekrar yazmak yerine `super().__init__(ad)` ile üst sınıfa devrediyor. `tanit` metodunda da önce üst sınıfın sonucunu alıp üzerine ekleme yapıyor.
- `issubclass(Kopek, Hayvan)`, bir sınıfın diğerinden türeyip türemediğini sorar. `isinstance` ise alt sınıfları da kapsar: Bir kedi, aynı zamanda bir hayvandır.

Kalıtım güçlüdür ama aşırı kullanılmaya da çok müsaittir. İyi bir sınama sorusu şudur: "X, bir Y **midir**?" Kedi bir hayvan mıdır? Evet; kalıtım uygundur. Araba bir motor mudur? Hayır; araba bir motora **sahiptir**. Bu durumda kalıtım değil, arabanın bir niteliği olarak motor nesnesi kullanılır. Buna **bileşim** (composition) denir. Az sonra göreceğimiz `Sepet` sınıfı, bir ürün listesine *sahip* olduğu için bileşime güzel bir örnektir.

Kütüphaneler kalıtımı sıkça kullanır. LangChain'deki bütün mesaj türleri (`HumanMessage`, `AIMessage`, `ToolMessage`) ortak bir `BaseMessage` sınıfından türer; bu sayede hepsine aynı şekilde davranabilir, gerektiğinde `isinstance` ile türlerini ayırt edebilirsiniz.

## 7.5 Dataclass: Veri taşıyan sınıflar

Pek çok sınıfın asıl işi, birkaç veriyi bir arada taşımaktır: bir ürünün adı ve fiyatı, bir konumun enlemi ve boylamı, bir siparişin numarası ve ürünleri. Bu tür sınıflar için her seferinde `__init__`, `__repr__`, `__eq__` yazmak sıkıcı ve hataya açıktır. Python'un `dataclasses` modülü bu işi sizin yerinize yapar:

**Dosya:** `kod/bolum07/veri_siniflari.py`

```python
from dataclasses import dataclass, field, asdict


@dataclass
class Urun:
    ad: str
    fiyat: float
    adet: int = 1

    def toplam(self):
        return self.fiyat * self.adet


@dataclass
class Sepet:
    musteri: str
    urunler: list[Urun] = field(default_factory=list)

    def ekle(self, urun):
        self.urunler.append(urun)

    def tutar(self):
        return sum(u.toplam() for u in self.urunler)


@dataclass(frozen=True)
class Konum:
    enlem: float
    boylam: float


kalem = Urun("Kalem", 15.0, 4)
defter = Urun("Defter", 45.0)
print(kalem)
print(kalem == Urun("Kalem", 15.0, 4))       # alan alan karşılaştırılır

sepet = Sepet("Elif")
sepet.ekle(kalem)
sepet.ekle(defter)
print(f"{sepet.musteri} için tutar: {sepet.tutar():.2f} TL")
print(asdict(sepet))                          # iç içe sözlüğe dönüştür

izmir = Konum(38.42, 27.14)
print(izmir)
try:
    izmir.enlem = 0.0
except Exception as hata:
    print(f"{type(hata).__name__}: {hata}")
```

*Çıktı:*

```text
Urun(ad='Kalem', fiyat=15.0, adet=4)
True
Elif için tutar: 105.00 TL
{'musteri': 'Elif', 'urunler': [{'ad': 'Kalem', 'fiyat': 15.0, 'adet': 4}, {'ad': 'Defter', 'fiyat': 45.0, 'adet': 1}]}
Konum(enlem=38.42, boylam=27.14)
FrozenInstanceError: cannot assign to field 'enlem'
```

`@dataclass` satırı, sınıfın hemen üstüne yazılan bir **dekoratördür** (decorator). Dekoratörler, altlarındaki tanımı otomatik olarak dönüştüren yardımcılardır; nasıl çalıştıklarını 9. bölümde ayrıntılı göreceğiz. Burada `@dataclass`, sınıfın gövdesindeki alan tanımlarına bakarak bizim için `__init__`, `__repr__` ve `__eq__` metotlarını üretiyor.

Alanlar `ad: str` biçiminde tanımlanıyor. İki noktadan sonraki kısım (`str`, `float`, `int`, `list[Urun]`) bir **tip ipucudur** (type hint): "Bu alanın bir metin olması beklenir." Tip ipuçları bir sonraki bölümün konusu; şimdilik `dataclass`'ın alanları bu yazımdan tanıdığını bilmeniz yeterli.

Çıktıda gördüklerimiz:

- **Otomatik `__init__`.** `Urun("Kalem", 15.0, 4)` doğrudan çalıştı. Varsayılan değeri olan alanlar (`adet: int = 1`) verilmezse varsayılanı alır: `Urun("Defter", 45.0)`.
- **Otomatik `__repr__`.** `print(kalem)` bize okunaklı bir gösterim verdi.
- **Otomatik `__eq__`.** İki ürün, bütün alanları eşitse eşit sayılıyor. Normal sınıflarda `==` yalnızca "bunlar *aynı* nesne mi?" diye sorar; dataclass'larda ise "içerikleri aynı mı?" diye sorar.
- **`field(default_factory=list)`.** 5. bölümdeki "değiştirilebilir varsayılan değer" tuzağını hatırlıyor musunuz? Dataclass'larda `urunler: list = []` yazmanıza Python zaten izin vermez. `default_factory=list`, "her yeni nesne için `list()` çağırarak yepyeni bir boş liste oluştur" demektir.
- **Metotlar.** Dataclass da bir sınıftır; `toplam` ve `ekle` gibi metotlar ekleyebilirsiniz.
- **`asdict`**, bir dataclass nesnesini (içindeki dataclass'larla birlikte) iç içe sözlüklere dönüştürür. Bu sözlüğü `json.dumps` ile JSON'a çevirip bir dosyaya kaydedebilir ya da ağ üzerinden gönderebilirsiniz.
- **`frozen=True`**, nesneyi değiştirilemez yapar; tıpkı bir demet gibi. Değiştirmeye çalışınca `FrozenInstanceError` alırız. Değişmemesi gereken veriler için güvenli bir seçimdir.

> **Temporal'a bir bakış:** Temporal'da bir iş akışına ya da aktiviteye veri gönderirken, verinin ağ üzerinden taşınıp kalıcı olarak kaydedilebilmesi gerekir. Temporal'ın resmi önerisi, girdileri ve çıktıları tam olarak bu bölümde gördüğünüz gibi `dataclass`'larla tanımlamaktır: `@dataclass class SiparisGirdisi: siparis_no: str; tutar: float`. Temporal bu nesneleri sizin yerinize JSON'a çevirir ve geri oluşturur.

## 7.6 Enum: Sabit seçenekler

Bir siparişin durumu "bekliyor", "ödendi", "kargoda", "teslim edildi" ya da "iptal" olabilir. Bunu düz metinlerle tutabilirsiniz, ama bir yerde `"kargoda"` yerine `"kargo"` ya da `"Kargoda"` yazarsanız Python sizi uyarmaz; program sessizce yanlış çalışır. **Enum** (enumeration, "sayım"), bir değişkenin alabileceği değerleri sabit bir küme olarak tanımlamanızı sağlar:

**Dosya:** `kod/bolum07/siparis.py`

```python
from dataclasses import dataclass, field
from enum import StrEnum


class SiparisDurumu(StrEnum):
    BEKLIYOR = "bekliyor"
    ODENDI = "ödendi"
    KARGODA = "kargoda"
    TESLIM_EDILDI = "teslim edildi"
    IPTAL = "iptal"


# Hangi durumdan hangi durumlara geçilebilir?
GECISLER = {
    SiparisDurumu.BEKLIYOR: {SiparisDurumu.ODENDI, SiparisDurumu.IPTAL},
    SiparisDurumu.ODENDI: {SiparisDurumu.KARGODA, SiparisDurumu.IPTAL},
    SiparisDurumu.KARGODA: {SiparisDurumu.TESLIM_EDILDI},
    SiparisDurumu.TESLIM_EDILDI: set(),
    SiparisDurumu.IPTAL: set(),
}


class GecersizGecisHatasi(Exception):
    pass


@dataclass
class Siparis:
    siparis_no: str
    urunler: list[str]
    durum: SiparisDurumu = SiparisDurumu.BEKLIYOR
    gecmis: list[str] = field(default_factory=list)

    def durumu_degistir(self, yeni_durum):
        if yeni_durum not in GECISLER[self.durum]:
            raise GecersizGecisHatasi(f"'{self.durum}' durumundan '{yeni_durum}' durumuna geçilemez")
        self.gecmis.append(f"{self.durum} -> {yeni_durum}")
        self.durum = yeni_durum


siparis = Siparis("S-1001", ["Kitap", "Kalem"])
print(f"Yeni sipariş: {siparis.siparis_no}, durum: {siparis.durum}")

siparis.durumu_degistir(SiparisDurumu.ODENDI)
siparis.durumu_degistir(SiparisDurumu.KARGODA)

try:
    siparis.durumu_degistir(SiparisDurumu.IPTAL)
except GecersizGecisHatasi as hata:
    print(f"Hata: {hata}")

siparis.durumu_degistir(SiparisDurumu.TESLIM_EDILDI)
print(f"Son durum: {siparis.durum}")
print("Geçmiş:")
for adim in siparis.gecmis:
    print(f"  {adim}")

print(SiparisDurumu.KARGODA == "kargoda")     # StrEnum, metinle karşılaştırılabilir
print([d.name for d in SiparisDurumu])
```

*Çıktı:*

```text
Yeni sipariş: S-1001, durum: bekliyor
Hata: 'kargoda' durumundan 'iptal' durumuna geçilemez
Son durum: teslim edildi
Geçmiş:
  bekliyor -> ödendi
  ödendi -> kargoda
  kargoda -> teslim edildi
True
['BEKLIYOR', 'ODENDI', 'KARGODA', 'TESLIM_EDILDI', 'IPTAL']
```

- **`class SiparisDurumu(StrEnum):`** her bir sabitin aynı zamanda bir metin olduğu bir enum tanımlar. `SiparisDurumu.KARGODA` yazdığınızda, yazım hatası yaparsanız (`SiparisDurumu.KARGOOD`) Python hemen `AttributeError` verir. Düz metinlerde bu hata gözden kaçardı. Düzenleyiciniz de yazarken seçenekleri önerir.
- Enum üyelerinin bir **adı** (`KARGODA`) ve bir **değeri** (`"kargoda"`) vardır. Gelenek olarak adlar tamamen büyük harfle yazılır; büyük harf, Python'da "bu bir sabittir, değiştirmeyin" anlamına gelir. `StrEnum` olduğu için üyeler metinlerle karşılaştırılabilir ve f-string içinde değerleriyle görünür.
- `GECISLER` sözlüğü, hangi durumdan hangi durumlara geçilebileceğini tanımlıyor. Kargodaki bir sipariş iptal edilemez; program bunu yakaladı. Bu tür bir "durumlar ve aralarındaki izinli geçişler" yapısına **durum makinesi** (state machine) denir.
- Bir enum'u `for` ile dolaşarak bütün seçenekleri alabilirsiniz.

Bu küçük program, kitabın ilerisi için önemli iki fikri barındırıyor. Birincisi, bir sürecin **adımlar ve geçişlerden** oluşan bir yapı olarak modellenebilmesi; LangGraph'ın grafları da tam olarak budur. İkincisi, bir siparişin "ödendi → kargoda → teslim edildi" yolculuğunun günler sürebilmesi. Program bu arada kapanırsa, sipariş hangi durumdaydı? Ödeme alınmış mıydı? Temporal'ın çözdüğü problem tam olarak bu: Günler süren süreçleri, ne olursa olsun kaldığı yerden devam ettirmek.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `TypeError: ... takes 1 positional argument but 2 were given` | Metot tanımında `self` unutulmuş | Her metodun ilk parametresi `self` olmalı |
| `NameError: name 'bakiye' is not defined` (metot içinde) | Nitelik `self.` olmadan kullanılmış | `self.bakiye` yazın |
| Bütün nesneler aynı listeyi paylaşıyor | Liste sınıf gövdesinde tanımlanmış ya da varsayılan değer olarak verilmiş | Listeyi `__init__` içinde `self.liste = []` ile ya da dataclass'ta `field(default_factory=list)` ile oluşturun |
| `print(nesne)` anlamsız bir adres yazıyor | `__repr__` tanımlanmamış | `__repr__` yazın ya da `@dataclass` kullanın |
| `ValueError: mutable default <class 'list'> for field ... is not allowed` | Dataclass alanına `= []` verilmiş | `field(default_factory=list)` |
| Alt sınıfta üst sınıfın nitelikleri yok | Alt sınıfın `__init__`'inde `super().__init__(...)` çağrılmamış | `super().__init__(...)`'i çağırın |

## Özet

- **Sınıf** bir şablondur; **nesne** o şablondan üretilmiş bir örnektir. Python'da her değer bir nesnedir.
- `__init__` nesneyi hazırlar; `self` üzerinde çalışılan nesneyi temsil eder. **Nitelikler** nesnenin verisi, **metotlar** davranışıdır.
- `__repr__`, `__eq__`, `__len__` gibi **özel metotlar**, nesnelerinizin Python'un yerleşik işlemleriyle çalışmasını sağlar.
- **Kalıtım** ile bir sınıf diğerinden türer, davranışını devralır ve gerektiğinde **ezer**. `super()` üst sınıfa erişir. "Bir X midir?" sorusunun cevabı hayırsa kalıtım yerine **bileşim** kullanın.
- **`@dataclass`**, veri taşıyan sınıflar için `__init__`, `__repr__` ve `__eq__` üretir. Değiştirilebilir varsayılanlar için `field(default_factory=...)`, değiştirilemez nesneler için `frozen=True` kullanılır. Temporal, girdi ve çıktılar için dataclass'ları önerir.
- **Enum** (`StrEnum`), sabit seçenek kümelerini yazım hatalarına karşı korur.

## Alıştırmalar

1. **Dikdörtgen.** `en` ve `boy` nitelikleri olan bir `Dikdortgen` sınıfı yazın. `alan()` ve `cevre()` metotları ile `kare_mi()` metodu (en ve boy eşitse `True`) olsun. `__repr__` metodu `Dikdortgen(en=3, boy=4)` biçiminde bir metin döndürsün.
2. **Kalıtım.** `BankaHesabi`'ndan türeyen bir `KrediliHesap` sınıfı yazın. Kurucu metot ek olarak bir `kredi_limiti` alsın. `cek` metodunu ezin: Bakiye eksiye düşebilsin, ama `-kredi_limiti`'nin altına inemesin.
3. **Kütüphane.** `Kitap` adında bir dataclass yazın: `baslik`, `yazar`, `yil` ve varsayılanı `False` olan `odunc_verildi` alanları olsun. `Kitap` nesnelerinin listesini tutan bir `Kutuphane` dataclass'ı yazın; `ekle`, `odunc_ver(baslik)` ve `mevcut_kitaplar()` metotları olsun. Ödünç verilmiş bir kitabı tekrar ödünç vermeye çalışmak bir hata fırlatsın.
4. **Trafik lambası.** `KIRMIZI`, `SARI`, `YESIL` değerlerine sahip bir `Isik` enum'u tanımlayın. Bir ışığı alıp bir sonrakini döndüren `sonraki(isik)` fonksiyonu yazın (kırmızı → yeşil → sarı → kırmızı). Döngüyle 6 adım ilerleyip her adımı yazdırın.

Çözümler: `kod/cozumler/bolum07.py`
