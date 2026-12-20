# Bölüm 1: Yola Çıkmadan Önce

Bu bölümde bilgisayarınızı programlamaya hazırlayacak ve ilk Python programınızı yazıp çalıştıracaksınız. Henüz "değişken", "fonksiyon" gibi kavramlara girmeyeceğiz; amacımız zemini sağlamlaştırmak. Bölümün sonunda şunları biliyor olacaksınız:

- Program, programlama dili ve yorumlayıcı nedir?
- Terminal (komut satırı) nedir, nasıl kullanılır?
- Python ve `uv` nasıl kurulur?
- Bir Python projesi nasıl oluşturulur, bir program nasıl çalıştırılır?
- Hata mesajları nasıl okunur?

## 1.1 Program nedir?

Bir yemek tarifini düşünün:

1. Fırını 180 dereceye ısıt.
2. Bir kapta üç yumurtayı çırp.
3. Bir su bardağı şekeri ekle ve karıştır.
4. Karışım köpürene kadar çırpmaya devam et.

Bu tarif, belli bir amaca (kek yapmaya) ulaşmak için **sırayla** uygulanan **açık talimatlardan** oluşur. Bazı talimatlar bir koşula bağlıdır ("köpürene kadar"), bazıları bir şeyi tekrar eder ("çırpmaya devam et").

Bir **program** (program) da tam olarak budur: bilgisayara ne yapacağını adım adım söyleyen talimatlar dizisi. Aradaki tek fark, bilgisayarın inanılmaz derecede hızlı ama bir o kadar da *harfiyen* çalışmasıdır. Bir aşçı "bir tutam tuz" talimatını yorumlayabilir; bilgisayar yorumlayamaz. Ona her şeyi kesin ve eksiksiz söylemeniz gerekir.

Bilgisayarın donanımı aslında yalnızca sıfırlar ve birlerden oluşan çok ilkel komutları anlar. Bu komutlarla doğrudan program yazmak, bir romanı Mors alfabesiyle yazmaya benzer. Bu yüzden insanlar **programlama dilleri** (programming languages) icat etmiştir: İnsanın okuyup yazabileceği, ama aynı zamanda kesin kuralları olan yapay diller. Python bunlardan biridir.

Python ile yazdığınız metne **kaynak kod** (source code) ya da kısaca **kod** denir. Kaynak kodu bilgisayarın anlayacağı talimatlara çeviren programa da **yorumlayıcı** (interpreter) denir. Python yorumlayıcısı, yazdığınız kodu satır satır okur ve uygular. Yani "Python'u kurmak" dediğimizde aslında bu yorumlayıcıyı kurmaktan söz ediyoruz.

## 1.2 Neden Python?

Yüzlerce programlama dili var. Bu kitabın Python ile ilerlemesinin üç nedeni var:

1. **Okunabilirlik.** Python kodu, İngilizce bilen birinin neredeyse düz metin gibi okuyabileceği kadar sadedir. Yeni başlayanlar için en dostane dillerden biridir.
2. **Yapay zekânın ortak dili.** Yapay zekâ ve veri bilimi dünyasının büyük çoğunluğu Python kullanır. LangGraph'ın da Temporal'ın da birinci sınıf Python desteği vardır.
3. **Zengin ekosistem.** Hemen her iş için başkalarının yazıp paylaştığı hazır kod paketleri bulunur. Tekerleği yeniden icat etmezsiniz.

## 1.3 Terminal ile tanışma

Bilgisayarı çoğunlukla fareyle, pencerelere ve simgelere tıklayarak kullanırız. Buna **grafik arayüz** denir. Programcılar ise sık sık bilgisayarla yazışarak konuşur: Bir komut yazarsınız, Enter'a basarsınız, bilgisayar komutu uygular ve sonucu yazıyla gösterir. Bu yazışmanın yapıldığı pencereye **terminal** (terminal) ya da **komut satırı** (command line) denir.

İlk bakışta eski moda görünebilir, ama terminal programcının en güçlü aracıdır. Bu kitap boyunca programları terminalden çalıştıracağız.

Terminali açmak için:

- **Windows:** Başlat menüsüne "PowerShell" yazın ve **Windows PowerShell**'i açın. (Windows 11'de **Terminal** uygulaması da aynı işi görür.)
- **macOS:** Spotlight'ı açın (⌘ + Boşluk), "Terminal" yazın ve Enter'a basın.
- **Linux:** Genellikle Ctrl + Alt + T kısayolu ile açılır.

Karşınıza, bir **istem** (prompt) ve yanıp sönen bir imleç çıkacak. İstem, bilgisayarın "Sizi dinliyorum" deme biçimidir; genellikle kullanıcı adınızı ve bulunduğunuz klasörü gösterir. Kitapta istemi `$` işaretiyle gösteriyoruz.

### Klasörler arasında gezinmek

Terminal her an bir klasörün "içinde" çalışır; buna **çalışma dizini** (working directory) denir. Dizin (directory), klasörün teknik adıdır. İlk birkaç komutu deneyelim. Her komutu yazdıktan sonra Enter'a basın.

Bulunduğunuz klasörü görmek için:

```bash
$ pwd
```

`pwd`, "print working directory" (çalışma dizinini yazdır) demektir. Ekranda `/Users/ayse` ya da `C:\Users\ayse` gibi bir yol göreceksiniz.

Klasördeki dosyaları listelemek için:

```bash
$ ls
```

`ls`, "list" kısaltmasıdır. (Eski Windows komut isteminde bunun karşılığı `dir`'dir; PowerShell ikisini de anlar.)

Yeni bir klasör oluşturmak ve içine girmek için:

```bash
$ mkdir projeler
$ cd projeler
```

`mkdir` "make directory" (dizin oluştur), `cd` ise "change directory" (dizin değiştir) demektir. Bir üst klasöre dönmek için `cd ..` yazarsınız (iki nokta, "bir üst klasör" anlamına gelir).

> **İpucu:** Terminalde bir dosya ya da klasör adının ilk birkaç harfini yazıp **Tab** tuşuna basarsanız, terminal adın geri kalanını sizin için tamamlar. Yukarı ok tuşu ise önceki komutları geri getirir. Bu iki alışkanlık size saatler kazandıracak.

## 1.4 uv ile Python kurulumu

Python'u kurmanın birkaç yolu var. Bu kitapta **uv** adlı aracı kullanacağız. uv; Python'un kendisini kurar, projelerinizi yönetir ve başkalarının yazdığı kod paketlerini indirir. Eskiden bu işler için üç dört ayrı araç gerekirdi; uv hepsini tek başına ve çok hızlı yapar.

uv'yi kurmak için terminale işletim sisteminize uygun komutu yazın.

**macOS ve Linux:**

```bash
$ curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell):**

```bash
$ powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Kurulum bitince terminali **kapatıp yeniden açın** (yeni kurulan programların tanınması için bu gerekir) ve uv'nin çalıştığını kontrol edin:

```bash
$ uv --version
uv 0.13.10
```

Sürüm numarası sizde farklı olabilir; önemli olan bir hata mesajı yerine sürüm numarası görmeniz. Şimdi Python'u kuralım:

```bash
$ uv python install 3.13
```

Bu komut Python'un 3.13 sürümünü indirip kurar. Bilgisayarınızda başka bir Python zaten varsa endişelenmeyin; uv kendi kurduğu sürümü diğerlerine karışmadan yönetir.

> **Not:** Python'u python.org sitesinden indirip kurmak da mümkündür. O yolu seçerseniz, kitaptaki `uv run dosya.py` komutlarının yerine `python dosya.py` (Windows'ta bazen `py dosya.py`) yazmanız gerekir. Ama uv ile ilerlemenizi öneririm; özellikle paket yönetiminde işinizi çok kolaylaştıracak.

## 1.5 Kod düzenleyici

Kodu herhangi bir metin düzenleyicide yazabilirsiniz, ama programcılar için tasarlanmış bir **kod düzenleyici** (code editor) işinizi çok kolaylaştırır: Kodu renklendirir, hataları altını çizerek gösterir, yazarken önerilerde bulunur.

Bu kitap için **Visual Studio Code** (kısaca VS Code) öneriyorum. Ücretsizdir ve her işletim sisteminde çalışır:

1. code.visualstudio.com adresinden indirip kurun.
2. VS Code'u açın, sol kenardaki eklentiler simgesine (dört kareli simge) tıklayın.
3. Arama kutusuna "Python" yazın ve Microsoft'un **Python** eklentisini kurun.

VS Code'un içinde bir terminal de vardır: Üst menüden **Terminal → New Terminal** ile açabilirsiniz. Böylece kodu yazdığınız pencereden ayrılmadan programı çalıştırabilirsiniz.

## 1.6 İlk projeniz

Bir **proje** (project), bir programa ait bütün dosyaları bir arada tutan klasördür. uv ile yeni bir proje oluşturalım. Terminalde, az önce oluşturduğunuz `projeler` klasöründe olduğunuzdan emin olun ve şunu yazın:

```bash
$ uv init --no-package merhaba
Initialized project `merhaba` at `/Users/ayse/projeler/merhaba`
$ cd merhaba
```

`--no-package` seçeneği, uv'ye "bu basit bir program, başkalarının kuracağı bir kütüphane değil" der. (uv'nin bazı sürümleri bu seçenek olmadan farklı bir klasör düzeni oluşturur; seçeneği yazarak hepimiz aynı düzende oluruz.) uv sizin için şu dosyaları hazırladı:

```text
merhaba/
├── .python-version     ← Bu projenin hangi Python sürümünü kullandığı
├── README.md           ← Projeyi tanıtan açıklama dosyası (şimdilik boş)
├── main.py             ← Örnek bir Python dosyası
└── pyproject.toml      ← Projenin kimlik kartı: adı, sürümü, bağımlılıkları
```

Python dosyalarının adı `.py` ile biter. Bu uzantı, işletim sistemine ve düzenleyiciye "bu bir Python kaynak kodu" der. Klasörü VS Code'da açın (**File → Open Folder**) ve `main.py` dosyasına bakın:

```python
def main():
    print("Hello from merhaba!")


if __name__ == "__main__":
    main()
```

Şimdilik bu kodun ayrıntılarını anlamanız gerekmiyor; birkaç bölüm sonra her satırını açıklayabilecek durumda olacaksınız. Onu çalıştıralım:

```bash
$ uv run main.py
Using CPython 3.13.12 interpreter at: ...
Creating virtual environment at: .venv
Hello from merhaba!
```

İlk çalıştırmada uv, `.venv` adlı bir klasör oluşturduğunu söyledi. Bu klasörün ne olduğunu birazdan açıklayacağım. Son satır ise programın çıktısı: `Hello from merhaba!`

## 1.7 Python ile sohbet: Etkileşimli kabuk

Python'u denemenin en hızlı yolu, onunla doğrudan "sohbet etmektir". Terminale şunu yazın:

```bash
$ uv run python
```

Ekranda Python'un sürüm bilgisi ve ardından `>>>` işareti belirir. Bu, Python'un **etkileşimli kabuğudur** (interactive shell). İngilizcede buna **REPL** de denir: Read (oku), Evaluate (değerlendir), Print (yazdır), Loop (tekrarla). Yazdığınız her satırı okur, çalıştırır, sonucu gösterir ve bir sonraki satırı bekler.

Birkaç şey deneyin:

```python
>>> 2 + 3
5
>>> 10 * 4
40
>>> print("Merhaba!")
Merhaba!
```

Gördüğünüz gibi Python bir hesap makinesi gibi çalışabiliyor. `print` ise ekrana bir şey yazdırmanın yoludur; parantezlerin içine yazdığınızı ekrana basar. Tırnak işaretleri, `Merhaba!`'nın Python komutu değil, düz bir metin olduğunu belirtir.

Etkileşimli kabuktan çıkmak için `exit()` yazıp Enter'a basın (ya da Ctrl + D; Windows'ta Ctrl + Z ve ardından Enter).

Etkileşimli kabuk, küçük şeyleri denemek için mükemmeldir: "Bu nasıl çalışıyordu?" diye merak ettiğinizde açın ve deneyin. Ama yazdığınız her şey kabuktan çıkınca kaybolur. Kalıcı programlar için dosyalara yazarız.

## 1.8 İlk betiğiniz

Bir dosyaya yazılmış ve baştan sona çalıştırılan Python programına **betik** (script) denir. VS Code'da `merhaba` klasöründe `merhaba.py` adında yeni bir dosya oluşturun ve içine tek bir satır yazın:

**Dosya:** `kod/bolum01/merhaba.py`

```python
print("Merhaba, dünya!")
```

Dosyayı kaydedin (Ctrl + S, macOS'ta ⌘ + S) ve terminalde çalıştırın:

```bash
$ uv run merhaba.py
```

*Çıktı:*

```text
Merhaba, dünya!
```

Tebrikler, ilk programınızı yazdınız! Biraz daha uzun bir tane deneyelim:

**Dosya:** `kod/bolum01/ilk_program.py`

```python
# Bu benim ilk gerçek programım.
# Diyez (#) işaretiyle başlayan satırlar "yorum"dur; Python onları okumaz.

print("Merhaba! Ben bir Python programıyım.")
print("Biraz hesap yapalım:")
print(7 + 5)
print(12 * 30)       # Bir yılda yaklaşık kaç gün var?
print("Bitti.")
```

*Çıktı:*

```text
Merhaba! Ben bir Python programıyım.
Biraz hesap yapalım:
12
360
Bitti.
```

Bu küçük programda üç önemli şey gözlemleyebilirsiniz:

1. **Satırlar yukarıdan aşağıya, sırayla çalışır.** Python önce ilk `print`'i, sonra ikincisini çalıştırır. Tıpkı bir tarif gibi.
2. **Tırnak içindeki metinler olduğu gibi yazılır, tırnaksız ifadeler hesaplanır.** `print(7 + 5)` ekrana `7 + 5` değil, `12` yazar. `print("7 + 5")` yazsaydınız ekranda `7 + 5` görürdünüz.
3. **`#` ile başlayan kısımlar yorumdur.** Bir satırda `#` işaretinden sonra gelen her şey Python tarafından yok sayılır. Bunlara **yorum** (comment) denir ve kodu okuyan *insanlar* için yazılır. İyi yorumlar kodun *neden* öyle yazıldığını açıklar.

## 1.9 Hata mesajlarını okumak

Programlamanın büyük kısmı hata yapmak ve onları düzeltmektir. Bu bir başarısızlık değil, işin doğasıdır. Deneyimli programcılar da sürekli hata yapar; onları farklı kılan, hata mesajlarını hızlıca okuyup anlayabilmeleridir. Bu yüzden şimdi bilerek hata yapacağız.

`hatali.py` adlı bir dosya oluşturun. İlk satırda kapanış parantezini unutacağız:

**Dosya:** `kod/bolum01/hatali.py`

```python
print("Merhaba"
print("Nasılsın?")
```

Çalıştıralım:

*Çıktı:*

```text
  File "hatali.py", line 1
    print("Merhaba"
         ^
SyntaxError: '(' was never closed
```

Python programı çalıştırmadı bile; daha okurken bir sorun fark etti. Mesajı parça parça okuyalım:

- `File "hatali.py", line 1`: Sorun `hatali.py` dosyasının 1. satırında.
- Altındaki iki satır, sorunlu kodu gösterir ve `^` işaretiyle tam yerini işaret eder.
- `SyntaxError: '(' was never closed`: Hatanın türü ve açıklaması. **Sözdizimi hatası** (syntax error), kodun dilin dilbilgisi kurallarına uymadığı anlamına gelir. Açıklama da ne olduğunu söylüyor: "`(` hiç kapatılmadı."

Şimdi başka türden bir hata deneyelim. `print` yerine yanlışlıkla `prnt` yazalım:

**Dosya:** `kod/bolum01/yazim_hatasi.py`

```python
prnt("Merhaba")
```

*Çıktı:*

```text
Traceback (most recent call last):
  File "yazim_hatasi.py", line 1, in <module>
    prnt("Merhaba")
    ^^^^
NameError: name 'prnt' is not defined. Did you mean: 'print'?
```

Bu sefer program çalışmaya başladı ama 1. satırda takıldı. Bu tür mesajlara **geri izleme** (traceback) denir; hatanın programın neresinde ortaya çıktığını adım adım gösterir. Geri izlemeyi okurken her zaman **en alttaki satırdan** başlayın, çünkü asıl hata oradadır:

- `NameError: name 'prnt' is not defined`: "`prnt` diye bir ad tanımlı değil." Python bu adı tanımıyor.
- `Did you mean: 'print'?`: Python bize bir öneri bile sunuyor: "Bunu mu demek istediniz: `print`?"

Hata mesajları ilk başta korkutucu görünebilir; ama aslında size yardım etmeye çalışan, son derece bilgilendirici notlardır. Bu kitap boyunca karşılaştığımız her hata türünü açıklayacağım. Kendi başınıza bir hatayla karşılaştığınızda şu üç adımı izleyin:

1. En alttaki satırı okuyun: Hatanın **türü** ne, **açıklaması** ne diyor?
2. Satır numarasına bakın ve o satıra gidin.
3. Hâlâ anlamadıysanız, hata mesajının son satırını olduğu gibi bir arama motoruna yazın. Büyük ihtimalle sizden önce binlerce kişi aynı hatayı almış ve çözümü paylaşmıştır.

## 1.10 Sanal ortamlar ve paketler

İlk `uv run` komutunda uv'nin `.venv` adında bir klasör oluşturduğunu söylemiştim. Bu klasör bir **sanal ortamdır** (virtual environment).

Bunu anlamak için önce **paket** (package) kavramına bakalım. Paket, başkalarının yazıp paylaştığı, sizin de kendi programınızda kullanabileceğiniz hazır kod topluluğudur. LangGraph bir pakettir, Temporal'ın Python kütüphanesi bir pakettir. Python dünyasında yüz binlerce paket vardır ve hepsi **PyPI** (Python Package Index, Python Paket Dizini) adlı merkezi bir depoda saklanır.

Şimdi iki projeniz olduğunu düşünün: Biri bir paketin 1.0 sürümüne, diğeri aynı paketin 2.0 sürümüne ihtiyaç duyuyor. Paketleri bilgisayarın geneline kurarsanız bu iki proje çatışır. Sanal ortam bu sorunu çözer: Her projenin kendine ait, yalıtılmış bir paket kutusu olur. Bir projeye kurduğunuz paket diğerlerini etkilemez.

uv, sanal ortamları sizin yerinize yönetir. Bir projeye paket eklemek için `uv add` komutunu kullanırsınız:

```bash
$ uv add requests
```

Bu komut `requests` paketini (internetten veri çekmeye yarayan popüler bir paket) projenin sanal ortamına kurar ve `pyproject.toml` dosyasının bağımlılıklar listesine ekler:

```toml
dependencies = [
    "requests>=2.34.2",
]
```

**Bağımlılık** (dependency), projenizin çalışmak için ihtiyaç duyduğu paket demektir. `pyproject.toml` dosyası bu listeyi tuttuğu için projenizi başka bir bilgisayara taşıdığınızda tek bir komutla aynı paketleri kurabilirsiniz:

```bash
$ uv sync
```

`uv run` komutu da programınızı her zaman bu sanal ortamın içinde çalıştırır. Yani `uv run merhaba.py` dediğinizde, programınız projenin kendi Python'unu ve kendi paketlerini kullanır.

> **Not:** `.venv` klasörünü elle düzenlemeyin ve başka bir bilgisayara kopyalamayın. Bozulursa silin; `uv sync` onu yeniden oluşturur.

## 1.11 Kitabın kod deposunu hazırlamak

Bu kitaptaki bütün örnekler ve alıştırma çözümleri, kitapla birlikte gelen kod deposunda bulunur. Depo şöyle düzenlenmiştir:

```text
langgraph-temporal-kitap/
├── pyproject.toml     ← Test edilmiş paket sürümlerinin listesi
├── kod/
│   ├── bolum01/       ← Her bölümün örnekleri kendi klasöründe
│   ├── bolum02/
│   ├── ...
│   └── cozumler/      ← Alıştırma çözümleri
└── araclar/
    └── kontrol.py     ← Bütün örnekleri çalıştırıp denetleyen araç
```

Depo klasörüne girip tek bir komutla kitapta kullanılan bütün paketleri, test edilmiş sürümleriyle kurabilirsiniz:

```bash
$ cd langgraph-temporal-kitap
$ uv sync
```

Ardından herhangi bir örneği çalıştırabilirsiniz:

```bash
$ uv run kod/bolum01/merhaba.py
Merhaba, dünya!
```

Yine de ilk bölümlerde örnekleri kendi `merhaba` projenizde, elinizle yazarak denemenizi öneririm. Depo, takıldığınızda karşılaştırma yapmanız içindir.

## Özet

- **Program**, bilgisayara ne yapacağını adım adım söyleyen talimatlar dizisidir. **Kaynak kod**, bu talimatların bir programlama diliyle yazılmış hâlidir. **Yorumlayıcı**, Python kodunu okuyup çalıştıran programdır.
- **Terminal**, bilgisayarla yazışarak konuştuğunuz penceredir. `pwd`, `ls`, `mkdir` ve `cd` temel gezinme komutlarıdır.
- **uv**, Python'u kuran, projeleri ve paketleri yöneten araçtır. `uv init --no-package` proje oluşturur, `uv run` program çalıştırır, `uv add` paket ekler, `uv sync` bağımlılıkları kurar.
- **Etkileşimli kabuk** (`>>>`) küçük denemeler, **betik** dosyaları kalıcı programlar içindir.
- `print(...)` ekrana yazdırır. `#` ile başlayan **yorumlar** Python tarafından yok sayılır.
- Hata mesajlarını **en alttan** okuyun: hatanın türü, açıklaması ve satır numarası size neredeyse her zaman sorunu söyler.
- **Sanal ortam**, her projenin paketlerini yalıtılmış biçimde tutar; **bağımlılıklar** `pyproject.toml` dosyasında listelenir.

## Alıştırmalar

1. **Kartvizit.** Adınızı, mesleğinizi (ya da hayalinizdeki mesleği) ve şehrinizi ayrı satırlara yazdıran bir `kartvizit.py` programı yazın. Her satırın başına ne olduğunu açıklayan bir yorum ekleyin.
2. **Hesap makinesi.** Etkileşimli kabuğu açın ve şunları hesaplayın: 365 günde kaç saat vardır? 1000 sayısının yarısının üç katı kaçtır? Sonra aynı hesapları `print` ile yapan bir betik yazın.
3. **Bilerek bozmak.** `ilk_program.py` dosyasını üç farklı şekilde bozun: bir tırnak işaretini silin, `print`'in bir harfini değiştirin, bir satırın başına boşluk ekleyin. Her seferinde hata mesajını okuyun ve hatanın türünü bir kenara not edin. (Üçüncüsünde karşılaşacağınız hata türünü 3. bölümde ayrıntılı olarak açıklayacağım.)

Çözümler: `kod/cozumler/bolum01.py`
