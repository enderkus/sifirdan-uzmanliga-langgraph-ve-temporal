# Bölüm 8: Tip İpuçları ve Veri Doğrulama

Python'da bir değişkenin tipini önceden söylemek zorunda değilsiniz: `yas = 30` yazarsınız, Python `yas`'ın bir tam sayı olduğunu kendisi anlar. Bu esneklik başlangıçta büyük kolaylıktır. Ama programlar büyüdükçe bir soru giderek önem kazanır: "Bu fonksiyon tam olarak ne bekliyor, ne döndürüyor?" Bu bölümde bu soruyu cevaplamanın modern araçlarını öğreneceksiniz:

- Tip ipuçlarının yazımı ve ne işe yaradığı
- Koleksiyon tipleri, `X | None`, `Literal`
- Tip denetleyicilerle hataları program çalışmadan yakalamak
- `TypedDict`: Anahtarları belli sözlükler
- `Annotated`: Tiplere ek bilgi iliştirmek
- Pydantic: Veriyi çalışma anında doğrulamak ve JSON şeması üretmek

Bu bölüm, İkinci Kısım'a geçmeden önceki son büyük hazırlık. LangGraph'ta bir ajanın durumunu `TypedDict` ile, o durumun nasıl birleştirileceğini `Annotated` ile tanımlayacağız. Yapay zekâ modellerine verilen araçların şemaları ve modelden yapılandırılmış veri isteme işi ise Pydantic'e dayanır. Bu kavramları burada, yapay zekâ karmaşasından uzakta, sakin sakin öğrenmek büyük avantaj.

## 8.1 Tip ipucu nedir?

**Tip ipucu** (type hint ya da type annotation), bir değişkenin, parametrenin ya da dönüş değerinin hangi tipte olması gerektiğini belirten bir nottur. Yazımı basittir: Addan sonra iki nokta üst üste ve tip; fonksiyonun dönüş tipi için de `->` oku:

**Dosya:** `kod/bolum08/tip_ipuclari.py`

```python
def ortalama(sayilar: list[float]) -> float:
    """Sayıların ortalamasını döndürür."""
    return sum(sayilar) / len(sayilar)


def kullanici_bul(kullanici_id: int) -> str | None:
    """Kullanıcının adını döndürür; bulunamazsa None."""
    kullanicilar = {1: "Ayşe", 2: "Mehmet"}
    return kullanicilar.get(kullanici_id)


print(ortalama([80.0, 90.5, 70.0]))
print(kullanici_bul(1))
print(kullanici_bul(99))

# Tip ipuçları çalışma anında ZORLANMAZ. Bu satır "yanlış" ama Python itiraz etmez:
print(kullanici_bul("1"))
print(ortalama.__annotations__)
```

*Çıktı:*

```text
80.16666666666667
Ayşe
None
None
{'sayilar': list[float], 'return': <class 'float'>}
```

`def ortalama(sayilar: list[float]) -> float:` satırı şunu söylüyor: "Bu fonksiyon, ondalıklı sayılardan oluşan bir liste alır ve bir ondalıklı sayı döndürür." Fonksiyonun gövdesine bakmadan, yalnızca tanım satırını okuyarak onu nasıl kullanacağınızı anlarsınız.

Çıktının son iki satırı çok önemli bir gerçeği gösteriyor: **Python, tip ipuçlarını çalışma anında zorlamaz.** `kullanici_bul("1")` çağrısı, tam sayı bekleyen bir fonksiyona metin veriyor, ama Python itiraz etmedi; fonksiyon çalıştı ve (sözlükte `"1"` diye bir anahtar olmadığı için) `None` döndürdü. Tip ipuçları Python için bir **not**tur; kuralı uygulayan bir bekçi değil. Python onları yalnızca saklar: Son satırda gördüğünüz `__annotations__` özelliği, fonksiyonun ipuçlarını bir sözlük olarak tutar.

Peki zorlanmıyorsa neden yazıyoruz? Dört güçlü sebep var:

1. **Belgeleme.** Tip ipuçları, kodun her zaman güncel kalan belgesidir.
2. **Düzenleyici desteği.** VS Code, bir değişkenin tipini bildiğinde size doğru önerileri sunar ve hataların altını yazarken çizer.
3. **Tip denetleyiciler.** Birazdan göreceğimiz araçlar, kodunuzu çalıştırmadan okuyup tip uyumsuzluklarını bulur.
4. **Kütüphaneler onları okur.** En önemlisi bu. Pydantic, LangGraph ve Temporal gibi modern kütüphaneler, `__annotations__` aracılığıyla tip ipuçlarınızı okur ve **davranışlarını onlara göre belirler**. Dataclass'ların alanları nasıl tanıdığını önceki bölümde görmüştünüz. LangGraph durumunuzun alanlarını, Pydantic verinin nasıl doğrulanacağını, LangChain bir aracın hangi parametreleri aldığını tip ipuçlarından öğrenir. Yani bu kitapta tip ipuçları süs değil, işlevsel bir zorunluluk.

## 8.2 Tiplerin dili

Temel tipler bildiğiniz adlarla yazılır: `int`, `float`, `str`, `bool`. Değişkenlere de ipucu verebilirsiniz, ama Python genellikle tipi kendisi çıkarabildiği için bu daha az yaygındır:

```python
>>> sehir: str = "Ankara"
>>> nufus: int = 5_800_000
>>> nufus
5800000
```

(Sayılardaki alt çizgi yalnızca okunabilirlik içindir; Python onu yok sayar. `5_800_000`, `5800000` ile aynıdır.)

### Koleksiyonlar

Koleksiyonların tipini yazarken içlerindeki elemanların tipini köşeli parantezle belirtirsiniz:

| İpucu | Anlamı |
|---|---|
| `list[str]` | Metinlerden oluşan liste |
| `dict[str, int]` | Anahtarları metin, değerleri tam sayı olan sözlük |
| `tuple[float, float]` | İki ondalıklı sayıdan oluşan demet |
| `set[int]` | Tam sayı kümesi |
| `list[dict[str, str]]` | Metin–metin sözlüklerinden oluşan liste |

### Birden fazla olası tip: `|` ve `None`

Bir değer birkaç farklı tipte olabiliyorsa tipleri dikey çizgiyle (`|`, "veya") ayırırsınız. En yaygın kullanımı, "bir değer ya da hiçbir şey" durumudur: `str | None`, "bir metin ya da `None`" demektir. `kullanici_bul` fonksiyonunun dönüş tipi tam olarak buydu: Kullanıcıyı bulursa adını, bulamazsa `None` döndürüyor.

Eski kodlarda aynı anlamı taşıyan `Optional[str]` yazımını da görebilirsiniz; `typing` modülünden gelir ve `str | None` ile aynı şeydir.

### `Any`: "Her şey olabilir"

Bir değerin tipini gerçekten bilmiyorsanız ya da önemsemiyorsanız `typing` modülündeki `Any`'yi kullanırsınız. `Any`, tip denetleyiciye "burada denetim yapma" der. İdareli kullanın; her `Any`, tip ipuçlarının sağladığı güvenceden bir parça eksiltir.

### `Literal`: Yalnızca belirli değerler

Bazen bir parametrenin tipi `str`'dir, ama yalnızca birkaç belirli metni alabilir. `Literal` tam olarak bunu ifade eder:

```python
>>> from typing import Literal
>>> def isik_yak(renk: Literal["kırmızı", "sarı", "yeşil"]) -> str:
...     return f"{renk} ışık yandı"
...
>>> isik_yak("yeşil")
'yeşil ışık yandı'
```

`Literal`, önceki bölümdeki `Enum`'un hafif bir alternatifidir. LangGraph'ta onu sık sık göreceksiniz: Bir ajanın bir sonraki adımda hangi düğüme gideceğine karar veren fonksiyonlar, dönüş tiplerini `Literal["araclar", "bitir"]` gibi yazar. LangGraph bu ipucunu okuyup grafın çizimini bile buna göre yapar.

### Fonksiyon tipi: `Callable`

5\. bölümde fonksiyonların da birer değer olduğunu görmüştük. Bir parametre bir fonksiyon bekliyorsa tipi `collections.abc` modülündeki `Callable` ile yazılır: `Callable[[int], str]`, "bir tam sayı alıp metin döndüren fonksiyon" demektir. Kitapta okumanız yeterli olacak, yazmanız nadiren gerekecek.

## 8.3 Tip denetleyiciler

Tip ipuçlarını gerçekten denetleyen araçlara **tip denetleyici** (type checker) denir. Bunlar kodunuzu çalıştırmaz; okur ve tiplerin birbiriyle uyumlu olup olmadığını kontrol eder. En bilinenleri **mypy** ve **Pyright**'tır. VS Code'un Python eklentisi (Pylance) arka planda Pyright kullanır; bu yüzden tip hatalarını düzenleyicide kırmızı dalgalı çizgiler olarak zaten görürsünüz.

İki bariz hata içeren şu dosyaya bakalım:

**Dosya:** `kod/bolum08/mypy_ornegi.py`

```python
def kdv_ekle(tutar: float, oran: float = 0.20) -> float:
    return tutar * (1 + oran)


def etiket(urun: str, tutar: float) -> str:
    return urun + ": " + kdv_ekle(tutar) + " TL"


fiyat = kdv_ekle("100")
```

mypy'yi projenize bir geliştirme aracı olarak ekleyip çalıştırabilirsiniz:

```bash
$ uv add --dev mypy
$ uv run mypy mypy_ornegi.py
mypy_ornegi.py:6: error: Unsupported operand types for + ("str" and "float")  [operator]
mypy_ornegi.py:9: error: Argument 1 to "kdv_ekle" has incompatible type "str"; expected "float"  [arg-type]
Found 2 errors in 1 file (checked 1 source file)
```

mypy, program **hiç çalışmadan** iki hatayı da buldu: 6. satırda bir metne ondalıklı sayı eklenmeye çalışılıyor (2. bölümdeki `TypeError`'ın ta kendisi), 9. satırda ise `float` bekleyen fonksiyona metin veriliyor. Bu hatalar normalde ancak o satır çalıştığında, belki de programı kullanan bir müşterinin ekranında ortaya çıkardı. `--dev` seçeneği, mypy'nin programın kendisinin değil, yalnızca geliştirme sürecinin bir bağımlılığı olduğunu belirtir.

Tip denetleyici kullanmak zorunlu değildir; bu kitaptaki örnekleri onsuz da takip edebilirsiniz. Ama büyük projelerde size saatler kazandırır.

## 8.4 `TypedDict`: Şekli belli sözlükler

4\. bölümde sohbet mesajlarını sözlüklerle temsil etmiştik: `{"rol": "kullanici", "icerik": "Merhaba!"}`. `dict[str, str]` ipucu bunu kabaca tarif eder, ama önemli bir bilgiyi kaçırır: Bu sözlükte hangi anahtarlar **olmalı**? `TypedDict`, anahtarları ve her anahtarın değer tipi önceden belli olan sözlükleri tarif etmenizi sağlar:

**Dosya:** `kod/bolum08/typed_dict.py`

```python
from typing import Literal, NotRequired, TypedDict


class Mesaj(TypedDict):
    rol: Literal["kullanici", "asistan", "arac"]
    icerik: str


class SohbetDurumu(TypedDict):
    mesajlar: list[Mesaj]
    kullanici_adi: str
    ozet: NotRequired[str]        # bu anahtar olmayabilir


durum: SohbetDurumu = {
    "mesajlar": [{"rol": "kullanici", "icerik": "Merhaba!"}],
    "kullanici_adi": "Deniz",
}

print(type(durum))                # çalışma anında sıradan bir sözlük
print(durum["mesajlar"][0]["icerik"])
print("ozet" in durum)
print(SohbetDurumu.__annotations__.keys())
```

*Çıktı:*

```text
<class 'dict'>
Merhaba!
False
dict_keys(['mesajlar', 'kullanici_adi', 'ozet'])
```

- `class SohbetDurumu(TypedDict):` yazımı bir sınıf tanımına benziyor ama bir **sözlük şeklini** tarif ediyor. Gövdedeki her satır bir anahtar ve onun değer tipidir.
- Çıktının ilk satırı kritik: `durum`'un tipi düz bir `dict`. `TypedDict` çalışma anında hiçbir şey değiştirmez; yalnızca tip denetleyicilere ve kütüphanelere sözlüğün şeklini anlatır. Bu yüzden `durum["mesajlar"]` gibi bildiğiniz sözlük yazımıyla çalışmaya devam edersiniz.
- `TypedDict`'teki anahtarlar varsayılan olarak **zorunludur**. Bir anahtarın bulunmayabileceğini `NotRequired[...]` ile belirtirsiniz. `ozet` anahtarını hiç vermedik ve bu bir hata sayılmadı.
- `Literal` ile, `rol` anahtarının yalnızca üç değerden birini alabileceğini söyledik.
- TypedDict'ler iç içe kullanılabilir: `SohbetDurumu`, `Mesaj` tipindeki sözlüklerden oluşan bir liste içeriyor.

> **LangGraph'a bir bakış:** 12. bölümde yazacağınız ilk LangGraph programı tam olarak böyle başlayacak: `class Durum(TypedDict): ...`. LangGraph bu sınıfı okur, durumunuzda hangi alanların olduğunu öğrenir; düğümleriniz de bu şekle uyan sözlükleri alıp güncelleme sözlükleri döndürür. Yani `TypedDict`, LangGraph'ta bir ajanın hafızasının şemasıdır.

## 8.5 `Annotated`: Tiplere ek bilgi iliştirmek

Bazen bir tipe, tipin kendisinden fazlasını söyleyen bir not eklemek istersiniz: "Bu bir tam sayı, ama 0 ile 100 arasında olmalı." "Bu bir liste, ama güncellenirken üzerine yazılmamalı, sonuna eklenmeli." `typing` modülündeki `Annotated` bu işi görür:

```python
>>> from typing import Annotated
>>> Yuzde = Annotated[int, "0 ile 100 arasında olmalı"]
>>> Yuzde.__metadata__
('0 ile 100 arasında olmalı',)
```

`Annotated[tip, ek_bilgi1, ek_bilgi2, ...]` yazımının ilk elemanı asıl tiptir; geri kalanlar ise **ek bilgilerdir** (metadata). Python bu ek bilgilerle hiçbir şey yapmaz, yalnızca saklar. Onları okuyup anlamlandırmak kütüphanelerin işidir. Tip denetleyici açısından `Annotated[int, ...]` sadece `int`'tir.

Bunun neden bu kadar güçlü olduğunu görmek için küçük bir deney yapalım. 5. bölümde, durumu adım adım güncelleyen minyatür bir graf yazmıştık. Orada her güncelleme `durum.update(...)` ile, yani eski değerin **üzerine yazılarak** uygulanıyordu. Peki bazı alanların üzerine yazılmasını değil, eski değerle **birleştirilmesini** istersek? Örneğin bir not listesine her adımda yeni notlar *eklensin*, bir sayaç her adımda *artsın*? Bu bilgiyi `Annotated` ile her alanın tipine iliştirebilir ve güncelleme yaparken okuyabiliriz:

**Dosya:** `kod/bolum08/reducer_minyatur.py`

```python
# Annotated ile bir tipe "nasıl birleştirileceği" bilgisini iliştirip,
# bu bilgiyi okuyarak durumu güncelleyen minik bir motor.
# LangGraph'ın reducer (birleştirici) mekanizmasının el yapımı bir minyatürü.
import operator
from typing import Annotated, TypedDict, get_type_hints


class Durum(TypedDict):
    soru: str                                   # birleştirici yok: üzerine yaz
    notlar: Annotated[list[str], operator.add]  # birleştirici: listeleri ekle
    adim_sayisi: Annotated[int, operator.add]   # birleştirici: sayıları topla


def birlestiricileri_bul(durum_tipi):
    """Her alan için Annotated içine yazılmış birleştirici fonksiyonu bulur."""
    ipuclari = get_type_hints(durum_tipi, include_extras=True)
    sonuc = {}
    for alan, ipucu in ipuclari.items():
        ek_bilgiler = getattr(ipucu, "__metadata__", ())
        sonuc[alan] = ek_bilgiler[0] if ek_bilgiler else None
    return sonuc


def guncelle(durum, guncelleme, birlestiriciler):
    yeni = dict(durum)
    for alan, deger in guncelleme.items():
        birlestirici = birlestiriciler[alan]
        if birlestirici is None:
            yeni[alan] = deger                         # varsayılan: üzerine yaz
        else:
            yeni[alan] = birlestirici(yeni[alan], deger)  # ör. operator.add(eski, yeni)
    return yeni


birlestiriciler = birlestiricileri_bul(Durum)
print("Birleştiriciler:", {k: (v.__name__ if v else None) for k, v in birlestiriciler.items()})

durum = {"soru": "Hava nasıl?", "notlar": [], "adim_sayisi": 0}
durum = guncelle(durum, {"notlar": ["şehri sor"], "adim_sayisi": 1}, birlestiriciler)
durum = guncelle(durum, {"notlar": ["hava aracını çağır"], "adim_sayisi": 1}, birlestiriciler)
durum = guncelle(durum, {"soru": "İzmir'de hava nasıl?"}, birlestiriciler)
print(durum)
```

*Çıktı:*

```text
Birleştiriciler: {'soru': None, 'notlar': 'add', 'adim_sayisi': 'add'}
{'soru': "İzmir'de hava nasıl?", 'notlar': ['şehri sor', 'hava aracını çağır'], 'adim_sayisi': 2}
```

Bu kodu dikkatle okuyun, çünkü LangGraph'ın en önemli mekanizmalarından birini neredeyse birebir taklit ediyor:

- `notlar: Annotated[list[str], operator.add]` satırı, "`notlar` bir metin listesidir; güncellenirken `operator.add` ile birleştirilmelidir" diyor. `operator` modülü, Python'un işleçlerini fonksiyon olarak sunar: `operator.add(a, b)`, `a + b` ile aynıdır. İki liste için bu, listeleri uç uca eklemek; iki sayı için toplamak demektir.
- `get_type_hints(Durum, include_extras=True)`, bir sınıfın tip ipuçlarını `Annotated` ek bilgileriyle birlikte verir. `__metadata__` özelliğinden de birleştirici fonksiyonu çekip alıyoruz.
- `guncelle` fonksiyonu, her alan için bir birleştirici varsa `birlestirici(eski, yeni)` sonucunu, yoksa yeni değeri yazıyor.
- Sonuç: `soru` üzerine yazıldı, `notlar` biriktirildi, `adim_sayisi` toplandı. Her adım yalnızca *kendi katkısını* döndürdü (`["şehri sor"]`, `1`); birleştirme işini motor yaptı.

LangGraph'ta bu birleştirici fonksiyonlara **reducer** denir ve yazımı birebir aynıdır: `Annotated[list, operator.add]`. Hatta LangGraph'ın sohbet mesajları için özel bir birleştiricisi bile vardır (`add_messages`). 13. bölümde bunları ayrıntılı göreceğiz; ama artık perde arkasında ne olduğunu biliyorsunuz.

## 8.6 Pydantic: Veriyi gerçekten doğrulamak

Tip ipuçlarının çalışma anında zorlanmadığını gördük. Ama bazen tam olarak buna ihtiyacınız vardır: Dışarıdan gelen veriye (bir kullanıcı formu, bir web servisi yanıtı, bir yapay zekâ modelinin ürettiği JSON) güvenemezsiniz; onu kullanmadan önce gerçekten **doğrulamanız** gerekir. **Pydantic**, tip ipuçlarını okuyarak tam olarak bunu yapan, Python dünyasının en yaygın doğrulama kütüphanesidir.

Pydantic, bu kitapta kullandığımız paketlerin bağımlılığı olarak zaten kurulu gelir; kendi projenize eklemek isterseniz `uv add pydantic` yeterlidir.

**Dosya:** `kod/bolum08/pydantic_temelleri.py`

```python
from pydantic import BaseModel, Field, ValidationError


class Adres(BaseModel):
    sehir: str
    posta_kodu: str = Field(pattern=r"^\d{5}$", description="5 haneli posta kodu")


class Musteri(BaseModel):
    ad: str = Field(min_length=2)
    yas: int = Field(ge=18, le=120, description="Müşterinin yaşı")
    eposta: str
    adres: Adres
    etiketler: list[str] = []


# Doğru veri: metin olarak gelen "34" sayıya çevrilir (dönüştürme, coercion)
veri = {
    "ad": "Elif",
    "yas": "34",
    "eposta": "elif@ornek.com",
    "adres": {"sehir": "Bursa", "posta_kodu": "16000"},
}
musteri = Musteri.model_validate(veri)
print(musteri)
print(type(musteri.yas), musteri.adres.sehir)

# Sözlüğe ve JSON'a dönüştürme
print(musteri.model_dump())
print(musteri.model_dump_json())

# Hatalı veri: Pydantic bütün sorunları tek seferde, ayrıntılı olarak raporlar
hatali = {
    "ad": "E",
    "yas": 15,
    "adres": {"sehir": "Bursa", "posta_kodu": "16"},
}
try:
    Musteri.model_validate(hatali)
except ValidationError as hata:
    print(f"{hata.error_count()} hata bulundu:")
    for ayrinti in hata.errors():
        yer = ".".join(str(p) for p in ayrinti["loc"])
        print(f"  - {yer}: {ayrinti['msg']}")
```

*Çıktı:*

```text
ad='Elif' yas=34 eposta='elif@ornek.com' adres=Adres(sehir='Bursa', posta_kodu='16000') etiketler=[]
<class 'int'> Bursa
{'ad': 'Elif', 'yas': 34, 'eposta': 'elif@ornek.com', 'adres': {'sehir': 'Bursa', 'posta_kodu': '16000'}, 'etiketler': []}
{"ad":"Elif","yas":34,"eposta":"elif@ornek.com","adres":{"sehir":"Bursa","posta_kodu":"16000"},"etiketler":[]}
4 hata bulundu:
  - ad: String should have at least 2 characters
  - yas: Input should be greater than or equal to 18
  - eposta: Field required
  - adres.posta_kodu: String should match pattern '^\d{5}$'
```

Pydantic modelleri, `BaseModel` sınıfından türeyen sınıflardır. Yazımı dataclass'lara çok benzer, ama çok daha fazlasını yapar:

- **Doğrulama ve dönüştürme.** `"yas": "34"` metin olarak geldi, ama alanın tipi `int` olduğu için Pydantic onu sayıya çevirdi. Buna **dönüştürme** (coercion) denir. Çevrilemeyecek bir şey gelseydi (`"otuz dört"`) hata verirdi.
- **`Field` ile kurallar.** `Field(ge=18, le=120)` "18'den büyük ya da eşit, 120'den küçük ya da eşit" demektir (greater or equal, less or equal). `min_length`, metin uzunluğu; `pattern`, bir **düzenli ifadeye** (regular expression, metin kalıplarını tarif eden küçük bir dil) uyma şartı koyar. `r"^\d{5}$"`, "tam olarak 5 rakam" demektir.
- **İç içe modeller.** `adres: Adres` alanı, bir sözlük olarak gelen veriyi otomatik olarak bir `Adres` nesnesine dönüştürdü; `musteri.adres.sehir` ile eriştik.
- **Ayrıntılı hata raporu.** Hatalı veride Pydantic ilk hatada durmadı; **bütün** sorunları tek seferde, her birinin yerini (`adres.posta_kodu`) ve sebebini belirterek raporladı. `ValidationError` yakalanabilir bir istisnadır.
- **Dönüşümler.** `model_validate` bir sözlükten model oluşturur; `model_dump` modeli sözlüğe, `model_dump_json` doğrudan JSON metnine çevirir. Bir JSON metnini doğrudan okumak için `model_validate_json` da vardır.

### JSON şeması: Yapay zekânın okuduğu tarif

Pydantic'in bu kitap için en önemli yeteneği şudur: Bir modeli, **JSON şemasına** (JSON Schema) dönüştürebilir. JSON şeması, bir JSON verisinin nasıl görünmesi gerektiğini tarif eden standart bir biçimdir: hangi alanlar var, tipleri ne, hangileri zorunlu, hangi kurallara uymalı.

**Dosya:** `kod/bolum08/json_sema.py`

```python
import json

from pydantic import BaseModel, Field


class HavaDurumuSorgusu(BaseModel):
    """Bir şehrin hava durumunu sorgular."""

    sehir: str = Field(description="Hava durumu istenen şehir, ör. 'İzmir'")
    gun_sayisi: int = Field(default=1, ge=1, le=7, description="Kaç günlük tahmin")


sema = HavaDurumuSorgusu.model_json_schema()
print(json.dumps(sema, ensure_ascii=False, indent=2))
```

*Çıktı:*

```text
{
  "description": "Bir şehrin hava durumunu sorgular.",
  "properties": {
    "sehir": {
      "description": "Hava durumu istenen şehir, ör. 'İzmir'",
      "title": "Sehir",
      "type": "string"
    },
    "gun_sayisi": {
      "default": 1,
      "description": "Kaç günlük tahmin",
      "maximum": 7,
      "minimum": 1,
      "title": "Gun Sayisi",
      "type": "integer"
    }
  },
  "required": [
    "sehir"
  ],
  "title": "HavaDurumuSorgusu",
  "type": "object"
}
```

Bu çıktıya iyi bakın, çünkü yapay zekâ modelleri dünyayı tam olarak böyle görür. Bir dil modeline "şu aracı kullanabilirsin" dediğinizde, aracın adı, sınıfın belgeleme dizesinden gelen açıklaması (`description`) ve parametrelerinin bu şekilde bir JSON şeması modele gönderilir. Model de aracı çağırmak istediğinde, bu şemaya uyan bir JSON üretir: `{"sehir": "İzmir", "gun_sayisi": 3}`. Şemadaki açıklamalar (`Field(description=...)`), modelin parametrelere ne yazacağına karar verirken okuduğu talimatlardır.

Tersi de geçerlidir: Bir modelden serbest metin yerine **yapılandırılmış veri** istediğinizde (örneğin bir e-postadan gönderen, konu ve aciliyet bilgisini çıkarmak), istediğiniz yapıyı bir Pydantic modeli olarak tanımlarsınız. Model bu şemaya uyan bir JSON üretir, Pydantic de onu doğrulayıp size tertemiz bir Python nesnesi olarak verir. 11. ve 15. bölümlerde ikisini de yapacağız.

## 8.7 Dataclass, TypedDict, Pydantic: Hangisi ne zaman?

Artık veri taşıyan yapılar tanımlamanın üç yolunu biliyorsunuz. Aralarındaki farklar:

| | `TypedDict` | `@dataclass` | Pydantic `BaseModel` |
|---|---|---|---|
| Çalışma anındaki hâli | Düz sözlük | Nesne | Nesne |
| Erişim | `veri["alan"]` | `veri.alan` | `veri.alan` |
| Çalışma anında doğrulama | Yok | Yok | Var |
| Tip dönüştürme | Yok | Yok | Var (`"34"` → `34`) |
| JSON şeması | Yok | Yok | `model_json_schema()` |
| Hız ve hafiflik | En hafif | Hafif | Biraz daha ağır |
| Bu kitapta tipik kullanım | LangGraph durumu | Temporal girdi/çıktıları | Araç şemaları, yapısal çıktı, dış veri |

Genel kural: Veri programınızın içinde dolaşıyor ve kaynağına güveniyorsanız `TypedDict` ya da `dataclass` yeterlidir. Veri dışarıdan geliyorsa (kullanıcıdan, ağdan, bir yapay zekâ modelinden) Pydantic ile doğrulayın.

> **Not:** LangGraph durumu `TypedDict`'in yanı sıra dataclass ya da Pydantic modeli olarak da tanımlanabilir; Temporal da Pydantic modellerini destekler. Kitapta her kütüphanenin en yaygın ve en sade kullanımını tercih edeceğiz.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| "Tip ipucu yazdım ama yanlış tipte değer verince hata almadım" | Python ipuçlarını zorlamaz | Tip denetleyici (mypy, Pylance) kullanın; çalışma anında doğrulama için Pydantic |
| `TypeError: 'type' object is not subscriptable` | Çok eski bir Python sürümünde `list[str]` yazımı | Python 3.10 veya üstünü kullanın |
| `ValidationError` | Pydantic'e kurallara uymayan veri verilmiş | Hata mesajındaki `loc` (yer) ve `msg` (sebep) bilgisini okuyun |
| `KeyError` bir `TypedDict` üzerinde | `TypedDict` çalışma anında düz sözlüktür; anahtar gerçekten yok | `NotRequired` alanlar için `get()` kullanın |
| `Annotated` ek bilgisi "çalışmıyor" | Python ek bilgilerle bir şey yapmaz | Onu okuyacak kütüphane (Pydantic, LangGraph) gerekir |

## Özet

- **Tip ipuçları** (`ad: tip`, `-> tip`) kodun ne beklediğini ve ne döndürdüğünü belgeler. Python onları zorlamaz ama saklar; **kütüphaneler onları okuyarak davranışlarını belirler.**
- `list[str]`, `dict[str, int]`, `str | None`, `Literal["a", "b"]`, `Any` en sık kullanılan ipuçlarıdır.
- **Tip denetleyiciler** (mypy, Pyright/Pylance), tip hatalarını program çalışmadan bulur.
- **`TypedDict`**, anahtarları belli sözlükleri tarif eder; çalışma anında düz bir sözlüktür. LangGraph'ta ajan durumunun şemasıdır.
- **`Annotated[tip, ek_bilgi]`**, bir tipe kütüphanelerin okuyabileceği ek bilgi iliştirir. LangGraph'ın **reducer** mekanizması (`Annotated[list, operator.add]`) bunun üzerine kuruludur.
- **Pydantic**, veriyi çalışma anında doğrular ve dönüştürür; ayrıntılı hata raporları verir ve modellerden **JSON şeması** üretir. Yapay zekâ modelleri araçları ve yapısal çıktıları bu şemalar üzerinden anlar.

## Alıştırmalar

1. **İpucu ekleyin.** 5. bölümün alıştırma çözümlerindeki (`kod/cozumler/bolum05.py`) bütün fonksiyonlara tip ipuçları ekleyin. Sonra `uv run mypy` ile kontrol edin.
2. **Etkinlik kaydı.** Bir etkinliği tarif eden `Etkinlik` adında bir `TypedDict` tanımlayın: `ad` (metin), `tarih` (metin), `katilimcilar` (metin listesi) ve isteğe bağlı `konum`. Üç etkinlikten oluşan bir liste oluşturup katılımcı sayısı en fazla olanı bulan bir fonksiyon yazın.
3. **Birleştiricili durum.** Bu bölümdeki `reducer_minyatur.py` dosyasına iki alan ekleyin: Her güncellemede en büyük değeri tutan `en_yuksek_puan` (ipucu: yerleşik `max` fonksiyonu da iki argümanla çalışır) ve hiçbir birleştiricisi olmayan `son_durum`. Birkaç güncelleme uygulayıp sonucu yazdırın.
4. **Kayıt formu.** Bir kayıt formunu doğrulayan `KayitFormu` Pydantic modeli yazın: `kullanici_adi` (3–20 karakter), `sifre` (en az 8 karakter), `yas` (13 ve üstü), `bulten` (varsayılanı `False` olan mantıksal değer). Bir geçerli ve bir geçersiz veriyle deneyip hataları okunaklı biçimde yazdırın. Ardından modelin JSON şemasını yazdırın.

Çözümler: `kod/cozumler/bolum08.py`
