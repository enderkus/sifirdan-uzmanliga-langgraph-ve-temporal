# Bölüm 10: Eşzamansız Python

Bir restoranda tek bir garson olduğunu düşünün. Birinci masanın siparişini alıyor, mutfağa iletiyor ve... yemek hazır olana kadar mutfak kapısında bekliyor. On dakika sonra yemeği masaya götürüyor, ancak ondan sonra ikinci masaya gidiyor. Diğer masalar bu arada aç aç bekliyor. Bu garsonun hiçbir zaman ikiden fazla masaya yetişemeyeceği açık.

Gerçek bir garson böyle çalışmaz. Siparişi mutfağa iletir, yemek pişerken diğer masalara bakar, yeni siparişler alır, hesapları getirir; mutfaktan "hazır" sesi gelince de ilgili masaya döner. Tek bir garson, beklemeleri akıllıca değerlendirerek onlarca masaya hizmet edebilir.

Programlar da çoğu zaman beklerler: bir web sitesinin yanıt vermesini, bir dosyanın diskten okunmasını, bir veritabanı sorgusunun bitmesini ve bu kitabın konusu açısından en önemlisi, **bir yapay zekâ modelinin yanıt üretmesini**. Bir dil modeli bir yanıtı birkaç saniyede, bazen dakikalarca üretir. Bu sürede programın eli kolu bağlı beklemesi büyük bir israftır. **Eşzamansız programlama** (asynchronous programming), programınıza iyi bir garson gibi çalışmayı öğretir.

Bu bölümde şunları öğreneceksiniz:

- Eşzamanlılık nedir, paralellikten farkı nedir?
- `async def`, `await` ve `asyncio.run`
- Birden fazla işi aynı anda yürütmek: `gather`, `create_task`, `TaskGroup`
- Zaman aşımları ve iptal
- Engelleyici kodun tehlikesi
- `async for` ve `async with`

Bu bölüm Birinci Kısım'ın son ve belki de en kritik bölümü. **Temporal'da bütün iş akışı kodu asenkron yazılır**; LangGraph'ın da her metodunun asenkron bir ikizi vardır (`invoke` için `ainvoke`, `stream` için `astream`).

## 10.1 Eşzamanlılık ve paralellik

Bu iki terim sık sık karıştırılır:

- **Paralellik** (parallelism): Birden fazla işin **gerçekten aynı anda** yapılması. Bunun için birden fazla işçi (birden fazla işlemci çekirdeği) gerekir. İki aşçının aynı anda iki ayrı yemek pişirmesi gibi.
- **Eşzamanlılık** (concurrency): Birden fazla işin **aynı zaman diliminde ilerlemesi**; ama tek bir işçinin işler arasında akıllıca geçiş yapmasıyla. Tek garsonun birden fazla masaya bakması gibi.

Python'un `asyncio` modülü eşzamanlılık sağlar: Tek bir işçi, bir işte beklemek gerektiğinde (ağdan yanıt, zamanlayıcı...) o işi bir kenara bırakıp başka bir işe geçer. Bu yaklaşım, işlerin çoğunun **beklemekle** geçtiği durumlarda (İngilizcede I/O-bound, "girdi/çıktıya bağlı" denir) son derece verimlidir. Yapay zekâ ajanları tam olarak böyledir: Zamanlarının neredeyse tamamı model ve araç yanıtlarını beklemekle geçer.

Buna karşılık işin kendisi yoğun hesaplama gerektiriyorsa (milyonlarca sayıyı çarpmak gibi; CPU-bound, "işlemciye bağlı"), eşzamanlılık yardımcı olmaz, çünkü ortada değerlendirilecek bir bekleme yoktur. O durumlarda paralellik gerekir; bu kitabın konusu dışında.

## 10.2 İlk eşzamansız fonksiyonunuz

**Dosya:** `kod/bolum10/ilk_coroutine.py`

```python
import asyncio


async def selamla(ad):
    print(f"Merhaba {ad}, biraz bekle...")
    await asyncio.sleep(1)          # 1 saniye bekle, ama beklerken başkalarına yol ver
    print(f"...tamam {ad}, bekleme bitti.")
    return f"{ad} selamlandı"


async def main():
    sonuc = await selamla("Deniz")
    print(sonuc)


asyncio.run(main())
```

*Çıktı:*

```text
Merhaba Deniz, biraz bekle...
...tamam Deniz, bekleme bitti.
Deniz selamlandı
```

Üç yeni kavram var:

**`async def`** ile tanımlanan fonksiyonlara **eşyordam** (coroutine) denir. Bir eşyordam, tıpkı önceki bölümde gördüğümüz üreteçler gibi, **duraklatılıp kaldığı yerden sürdürülebilen** bir fonksiyondur.

**`await`** (bekle) ifadesi, "bu işin bitmesini bekle; ama beklerken olay döngüsü başka işlere bakabilir" demektir. `await asyncio.sleep(1)`, programı 1 saniye *kilitlemez*; yalnızca bu eşyordamı 1 saniyeliğine kenara koyar. `await` yalnızca `async def` ile tanımlanmış fonksiyonların içinde kullanılabilir.

**`asyncio.run(main())`**, eşzamansız dünyanın kapısıdır. **Olay döngüsünü** (event loop) başlatır, verilen eşyordamı çalıştırır ve bitince döngüyü kapatır. Olay döngüsü, garsonun beynidir: Hangi işin beklediğini, hangisinin devam etmeye hazır olduğunu takip eder ve işler arasında geçiş yapar. Normal (senkron) koddan asenkron koda geçişi genellikle programın en başında, bir kez `asyncio.run` ile yaparsınız.

Bu örnekte tek bir iş olduğu için bir kazanç görmedik; program yine 1 saniye bekledi. Eşzamanlılığın gücü, birden fazla iş olduğunda ortaya çıkar. Ama önce çok yaygın bir hatayı görelim.

### `await`'i unutmak

**Dosya:** `kod/bolum10/await_unutmak.py`

```python
import asyncio


async def veri_getir():
    await asyncio.sleep(0.1)
    return {"sicaklik": 18}


async def main():
    veri = veri_getir()             # HATA: await unutuldu!
    print(veri)
    print(type(veri))


asyncio.run(main())
```

*Çıktı:*

```text
<coroutine object veri_getir at 0x...>
<class 'coroutine'>
.../lib/python3.13/asyncio/events.py:89: RuntimeWarning: coroutine 'veri_getir' was never awaited
  self._context.run(self._callback, *self._args)
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
```

`async def` ile tanımlanmış bir fonksiyonu `await` olmadan çağırdığınızda fonksiyon **çalışmaz**. Bunun yerine bir eşyordam nesnesi oluşturulur (önceki bölümde üreteç fonksiyonunu çağırınca bir üreteç nesnesi oluşması gibi). `veri` değişkeninde beklediğiniz sözlük değil, bu nesne var. Python program sonunda bir **uyarı** (warning) verir: "`veri_getir` eşyordamı hiç beklenmedi." (Bellek adresini `0x...` olarak kısalttım; sizde bir sayı göreceksiniz.)

Bu uyarıyı gördüğünüzde aklınıza ilk gelmesi gereken şey: **Bir yerde `await` unuttum.**

## 10.3 Aynı anda birden fazla iş

Şimdi garson benzetmemizi koda dökelim. Üç masanın siparişini önce sırayla, sonra eşzamanlı olarak hazırlayacağız:

**Dosya:** `kod/bolum10/sirali_ve_eszamanli.py`

```python
import asyncio
import time


async def siparis_hazirla(masa, sure):
    print(f"  Masa {masa}: sipariş mutfağa iletildi ({sure} sn)")
    await asyncio.sleep(sure)       # mutfak hazırlarken garson boşta değil
    print(f"  Masa {masa}: sipariş hazır")
    return f"masa {masa}"


async def sirali():
    bas = time.perf_counter()
    sonuclar = []
    for masa, sure in [(1, 1.0), (2, 1.5), (3, 0.5)]:
        sonuclar.append(await siparis_hazirla(masa, sure))
    return sonuclar, time.perf_counter() - bas


async def eszamanli():
    bas = time.perf_counter()
    sonuclar = await asyncio.gather(
        siparis_hazirla(1, 1.0),
        siparis_hazirla(2, 1.5),
        siparis_hazirla(3, 0.5),
    )
    return sonuclar, time.perf_counter() - bas


async def main():
    print("Sıralı (garson her masada mutfağı bekliyor):")
    sonuclar, sure = await sirali()
    print(f"Sonuç: {sonuclar}, süre: {sure:.1f} sn\n")

    print("Eşzamanlı (garson siparişleri iletip diğer masalara geçiyor):")
    sonuclar, sure = await eszamanli()
    print(f"Sonuç: {sonuclar}, süre: {sure:.1f} sn")


asyncio.run(main())
```

*Çıktı:*

```text
Sıralı (garson her masada mutfağı bekliyor):
  Masa 1: sipariş mutfağa iletildi (1.0 sn)
  Masa 1: sipariş hazır
  Masa 2: sipariş mutfağa iletildi (1.5 sn)
  Masa 2: sipariş hazır
  Masa 3: sipariş mutfağa iletildi (0.5 sn)
  Masa 3: sipariş hazır
Sonuç: ['masa 1', 'masa 2', 'masa 3'], süre: 3.0 sn

Eşzamanlı (garson siparişleri iletip diğer masalara geçiyor):
  Masa 1: sipariş mutfağa iletildi (1.0 sn)
  Masa 2: sipariş mutfağa iletildi (1.5 sn)
  Masa 3: sipariş mutfağa iletildi (0.5 sn)
  Masa 3: sipariş hazır
  Masa 1: sipariş hazır
  Masa 2: sipariş hazır
Sonuç: ['masa 1', 'masa 2', 'masa 3'], süre: 1.5 sn
```

Sıralı sürümde her sipariş bir öncekinin bitmesini bekledi: 1 + 1.5 + 0.5 = 3 saniye. Eşzamanlı sürümde ise üç sipariş de neredeyse aynı anda mutfağa iletildi; toplam süre en uzun siparişin süresi kadar, yani 1.5 saniye oldu. İşin miktarı aynı; değişen tek şey, beklemelerin üst üste bindirilmesi.

**`asyncio.gather(...)`** verilen bütün eşyordamları eşzamanlı olarak çalıştırır, hepsinin bitmesini bekler ve sonuçları **verdiğiniz sırayla** bir liste olarak döndürür. Siparişlerin hazır olma sırası 3, 1, 2 oldu; ama sonuç listesi yine `['masa 1', 'masa 2', 'masa 3']` sırasında.

Bu farkın yapay zekâ uygulamalarındaki karşılığı çok somuttur: Bir ajan üç farklı web sayfasını özetleyecekse, üç model çağrısını sırayla yapmak 3 kat uzun sürer. LangGraph, aynı anda çalışabilecek düğümleri sizin için otomatik olarak eşzamanlı yürütür; 19. bölümde bunu göreceğiz.

### Görevler ve görev grupları

`gather`'ın yanında iki araç daha bilmeniz gerekiyor:

**Dosya:** `kod/bolum10/gorev_grubu.py`

```python
import asyncio


async def dosya_indir(ad, sure):
    await asyncio.sleep(sure)
    if ad == "bozuk.pdf":
        raise ValueError(f"{ad} indirilemedi")
    return f"{ad} ({sure} sn)"


async def main():
    # 1) create_task: görevi hemen başlat, sonucunu sonra al
    gorev = asyncio.create_task(dosya_indir("rapor.pdf", 0.3))
    print("Görev başlatıldı, bu arada başka işler yapılabilir...")
    print(f"Sonuç: {await gorev}")

    # 2) TaskGroup: bir grup görevi birlikte başlat, hepsinin bitmesini bekle
    async with asyncio.TaskGroup() as grup:
        g1 = grup.create_task(dosya_indir("a.pdf", 0.2))
        g2 = grup.create_task(dosya_indir("b.pdf", 0.1))
    print(f"Grup bitti: {g1.result()}, {g2.result()}")

    # 3) Gruptaki bir görev hata verirse, diğerleri iptal edilir ve hata yükselir
    try:
        async with asyncio.TaskGroup() as grup:
            grup.create_task(dosya_indir("c.pdf", 1.0))
            grup.create_task(dosya_indir("bozuk.pdf", 0.1))
    except* ValueError as hatalar:
        for hata in hatalar.exceptions:
            print(f"Hata: {hata}")

    # 4) gather(return_exceptions=True): hatalar da sonuç listesine konur
    sonuclar = await asyncio.gather(
        dosya_indir("d.pdf", 0.1),
        dosya_indir("bozuk.pdf", 0.1),
        return_exceptions=True,
    )
    for sonuc in sonuclar:
        durum = "HATA" if isinstance(sonuc, Exception) else "TAMAM"
        print(f"  [{durum}] {sonuc}")


asyncio.run(main())
```

*Çıktı:*

```text
Görev başlatıldı, bu arada başka işler yapılabilir...
Sonuç: rapor.pdf (0.3 sn)
Grup bitti: a.pdf (0.2 sn), b.pdf (0.1 sn)
Hata: bozuk.pdf indirilemedi
  [TAMAM] d.pdf (0.1 sn)
  [HATA] bozuk.pdf indirilemedi
```

1. **`asyncio.create_task(...)`**, bir eşyordamı bir **görev** (task) olarak hemen başlatır ve beklemeden devam eder. Görev arka planda ilerlerken siz başka işler yapabilir, sonucuna ihtiyaç duyduğunuzda `await gorev` ile alabilirsiniz.
2. **`asyncio.TaskGroup`** (Python 3.11 ile geldi), bir grup görevi birlikte yönetir. `async with` bloğu, içinde başlatılan bütün görevler bitmeden sona ermez. Asıl değeri hata durumunda ortaya çıkar: Gruptaki bir görev hata verirse diğer görevler **otomatik olarak iptal edilir** ve hata yukarıya iletilir. Üçüncü denemede `c.pdf`'in indirilmesi 1 saniye sürecekti, ama `bozuk.pdf` 0.1 saniyede hata verince `c.pdf` iptal edildi; program 1 saniye beklemedi.
3. `TaskGroup` hataları bir **istisna grubu** (exception group) içinde toplar, çünkü birden fazla görev aynı anda hata vermiş olabilir. `except*` yazımı (yıldıza dikkat), bir istisna grubunun içindeki belirli türdeki hataları yakalar.
4. **`gather(..., return_exceptions=True)`**, hataları fırlatmak yerine onları sonuç listesine koyar. Bazı işler başarısız olsa bile diğerlerinin sonuçlarını kullanmak istediğinizde idealdir.

Hangisini ne zaman kullanmalı? Sonuçların hepsine ihtiyacınız varsa ve bir hata bütün işi anlamsız kılıyorsa `TaskGroup`; bazı başarısızlıklara tahammül edebiliyorsanız `gather(return_exceptions=True)`; bir işi başlatıp sonra ilgilenecekseniz `create_task`.

## 10.4 Zaman aşımı ve iptal

Ağ üzerinden yapılan her çağrının bir sınırı olmalıdır. Karşıdaki servis hiç yanıt vermezse programınız sonsuza kadar beklememelidir. `asyncio.timeout` bunun için tasarlanmış bir bağlam yöneticisidir:

**Dosya:** `kod/bolum10/zaman_asimi.py`

```python
import asyncio


async def yavas_servis():
    try:
        await asyncio.sleep(5)
        return "yanıt"
    except asyncio.CancelledError:
        print("  (servis çağrısı iptal edildi, kaynaklar temizleniyor)")
        raise                        # iptali yutmayın, yukarı iletin


async def main():
    try:
        async with asyncio.timeout(0.5):
            sonuc = await yavas_servis()
            print(sonuc)
    except TimeoutError:
        print("Servis 0.5 saniyede yanıt vermedi, vazgeçildi.")


asyncio.run(main())
```

*Çıktı:*

```text
  (servis çağrısı iptal edildi, kaynaklar temizleniyor)
Servis 0.5 saniyede yanıt vermedi, vazgeçildi.
```

Süre dolunca `asyncio`, bekleyen eşyordamı **iptal eder** (cancel). İptal, eşyordamın beklediği noktada bir `asyncio.CancelledError` istisnası olarak kendini gösterir. Eşyordam bu istisnayı yakalayıp temizlik yapabilir (bağlantıyı kapatmak gibi), ama sonra onu **mutlaka yeniden fırlatmalıdır** (`raise`). İptali yutan bir eşyordam, kendisini durdurmak isteyenlere direnmiş olur ve beklenmedik davranışlara yol açar. Dışarıdaki kod ise bir `TimeoutError` alır.

İptal kavramı Temporal'da da önemli bir yer tutar: Bir iş akışı iptal edildiğinde, çalışan işlerine bu şekilde iptal sinyali iletilir.

## 10.5 Engelleyici kodun tehlikesi

Eşzamanlılığın işlemesi için bütün eşyordamların "nazik" olması, yani beklerken `await` ile olay döngüsüne yol vermesi gerekir. Bir eşyordam içinde `time.sleep` gibi **engelleyici** (blocking) bir işlem yaparsanız, olay döngüsünün tamamı kilitlenir; garson mutfak kapısında donup kalır:

**Dosya:** `kod/bolum10/engelleyici.py`

```python
import asyncio
import time

BASLANGIC = time.perf_counter()


def zaman():
    """Program başladığından beri geçen süre (saniye, bir basamak)."""
    return f"{time.perf_counter() - BASLANGIC:.1f} sn"


def eski_kutuphane_cagrisi():
    """Asenkron olmayan, engelleyici (blocking) bir işlem."""
    time.sleep(1)
    return "eski kütüphanenin sonucu"


async def kalp_atisi():
    for i in range(3):
        print(f"  [{zaman()}] kalp atışı {i + 1}")
        await asyncio.sleep(0.4)


async def kotu_ornek():
    eski_kutuphane_cagrisi()          # olay döngüsünü 1 saniye kilitler!


async def iyi_ornek():
    await asyncio.to_thread(eski_kutuphane_cagrisi)   # ayrı bir iş parçacığında çalıştır


async def main():
    global BASLANGIC
    print("Kötü örnek:")
    await asyncio.gather(kalp_atisi(), kotu_ornek())
    BASLANGIC = time.perf_counter()
    print("İyi örnek:")
    await asyncio.gather(kalp_atisi(), iyi_ornek())


asyncio.run(main())
```

*Çıktı:*

```text
Kötü örnek:
  [0.0 sn] kalp atışı 1
  [1.0 sn] kalp atışı 2
  [1.4 sn] kalp atışı 3
İyi örnek:
  [0.0 sn] kalp atışı 1
  [0.4 sn] kalp atışı 2
  [0.8 sn] kalp atışı 3
```

Kötü örnekte kalp atışları 0.4 saniyede bir gelmesi gerekirken, ikincisi 1.0 saniyede geldi: `time.sleep(1)` olay döngüsünü bir saniye boyunca kilitledi ve kalp atışı görevi çalışamadı. İyi örnekte ise engelleyici fonksiyonu `asyncio.to_thread` ile ayrı bir **iş parçacığına** (thread) gönderdik; olay döngüsü özgür kaldı ve kalp atışları zamanında geldi.

Kural basit: **Asenkron kodda `time.sleep` yerine `await asyncio.sleep` kullanın; asenkron sürümü olmayan yavaş bir kütüphane fonksiyonunu çağırmanız gerekiyorsa `await asyncio.to_thread(fonksiyon, argumanlar)` ile çağırın.** Çoğu modern kütüphane (LangChain dahil) her iki türde de metot sunar; asenkron kodda asenkron olanları tercih edin.

## 10.6 `async for` ve `async with`

Önceki bölümdeki üreteçlerin ve bağlam yöneticilerinin asenkron sürümleri de vardır.

**Asenkron üreteçler**, `async def` içinde `yield` kullanan fonksiyonlardır ve `async for` ile dolaşılır. Her bir değer gelmeden önce bir bekleme olabilir; bir modelin yanıtını ağ üzerinden parça parça almak gibi:

**Dosya:** `kod/bolum10/async_uretec.py`

```python
import asyncio


async def model_yaniti_akit(yanit):
    """Parçaları, her biri için ağdan veri bekliyormuş gibi akıtan asenkron üreteç."""
    for kelime in yanit.split():
        await asyncio.sleep(0.05)
        yield kelime


async def main():
    parcalar = []
    async for parca in model_yaniti_akit("Asenkron üreteçler async for ile dolaşılır"):
        print(f"[{parca}]", end=" ", flush=True)
        parcalar.append(parca)
    print()
    print(f"{len(parcalar)} parça alındı")


asyncio.run(main())
```

*Çıktı:*

```text
[Asenkron] [üreteçler] [async] [for] [ile] [dolaşılır] 
6 parça alındı
```

LangGraph'ta bir ajanın adımlarını eşzamansız olarak akıtmak için tam olarak bu yazımı kullanacağız: `async for parca in graf.astream(...):`.

**Asenkron bağlam yöneticileri** ise girişte ve çıkışta asenkron işler yapar (bir ağ bağlantısı kurmak ve kapatmak gibi) ve `async with` ile kullanılır. `asyncio.timeout` ve `asyncio.TaskGroup`'u zaten `async with` ile kullandınız. Temporal'da bir işçiyi de böyle çalıştıracağız: `async with Worker(...):`.

## 10.7 Uygulama: Birden fazla uzmana danışmak

Bölümü, gerçek bir yapay zekâ senaryosuna çok benzeyen bir örnekle bitirelim. Aynı soruyu üç farklı "uzmana" (gerçek hayatta üç farklı model ya da üç farklı araç olabilir) aynı anda soruyoruz. Her uzmanın yanıt süresi farklı; birine ise hiç güvenemiyoruz. Her soruya 1 saniyelik bir süre sınırı koyuyoruz:

**Dosya:** `kod/bolum10/coklu_model.py`

```python
import asyncio
import time

# Üç farklı "uzmana" aynı soruyu soruyoruz; her birinin yanıt süresi farklı.
UZMANLAR = {
    "tarihçi": (0.8, "İstanbul 1453'te fethedildi."),
    "coğrafyacı": (0.5, "İstanbul iki kıtaya yayılır."),
    "yavaş_uzman": (3.0, "Bu yanıt hiç gelmeyecek."),
}


async def uzmana_sor(uzman, soru):
    sure, yanit = UZMANLAR[uzman]
    await asyncio.sleep(sure)        # gerçekte burada bir yapay zekâ API çağrısı olurdu
    return f"{uzman}: {yanit}"


async def zaman_sinirli_sor(uzman, soru, sinir):
    try:
        async with asyncio.timeout(sinir):
            return await uzmana_sor(uzman, soru)
    except TimeoutError:
        return f"{uzman}: (zaman aşımı)"


async def main():
    soru = "İstanbul hakkında bir bilgi ver."
    bas = time.perf_counter()
    yanitlar = await asyncio.gather(*(zaman_sinirli_sor(u, soru, 1.0) for u in UZMANLAR))
    for yanit in yanitlar:
        print(yanit)
    print(f"Toplam süre: {time.perf_counter() - bas:.1f} sn")


asyncio.run(main())
```

*Çıktı:*

```text
tarihçi: İstanbul 1453'te fethedildi.
coğrafyacı: İstanbul iki kıtaya yayılır.
yavaş_uzman: (zaman aşımı)
Toplam süre: 1.0 sn
```

Toplam süre 1 saniye: İki hızlı uzman zamanında yanıt verdi, yavaş uzman ise zaman aşımına uğradı; ama onun 3 saniyelik gecikmesi programın geri kalanını bekletmedi. Bu küçük program, bölümün bütün fikirlerini barındırıyor: eşzamanlı çalışan eşyordamlar, `gather` ile toplanan sonuçlar, `asyncio.timeout` ile korunan çağrılar, ve `*(... for u in UZMANLAR)` ile bir üreteç ifadesinden açılan argümanlar.

## 10.8 Temporal için bir not: Zaman ve belirlenimcilik

Bu bölümde `asyncio.sleep` ve `time.perf_counter` gibi zamanla ilgili fonksiyonları rahatça kullandık. Temporal'da iş akışı kodu yazarken bu konuda farklı kurallar olacak. Temporal, iş akışınızı çökmelerden sonra kaldığı yerden devam ettirebilmek için onu baştan **yeniden oynatır** (replay); bu yüzden iş akışı kodunun her seferinde aynı kararları vermesi, yani **belirlenimci** (deterministic) olması gerekir. Saati doğrudan okumak, rastgele sayı üretmek ya da ağa erişmek, her yeniden oynatmada farklı sonuç verebileceği için iş akışı kodunda yasaktır.

Bunun yerine Temporal size kendi araçlarını verir: Saati `workflow.now()` ile okursunuz; `asyncio.sleep` ise Temporal iş akışında özel bir anlam kazanır ve sunucuda saklanan, **çökmelere dayanıklı bir zamanlayıcıya** dönüşür. Bir iş akışında `await asyncio.sleep(timedelta(days=30).total_seconds())` yazıp 30 gün bekleyebilirsiniz; bilgisayar bu arada yeniden başlasa bile bekleme kaldığı yerden devam eder. Bu bölümde öğrendiğiniz `async`/`await` bilgisi, bu sihrin kapısını açacak. 21. bölümde ayrıntılarına gireceğiz.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `RuntimeWarning: coroutine '...' was never awaited` | Eşyordam `await` olmadan çağrılmış | Çağrının önüne `await` ekleyin |
| `SyntaxError: 'await' outside async function` | `await`, normal bir `def` içinde kullanılmış | Fonksiyonu `async def` yapın |
| Değişkende sonuç yerine `<coroutine object ...>` var | `await` unutulmuş | `sonuc = await fonksiyon()` |
| Eşzamanlı olması gereken işler sırayla çalışıyor | Eşyordam içinde `time.sleep` ya da engelleyici bir çağrı | `await asyncio.sleep`; engelleyici çağrılar için `asyncio.to_thread` |
| `RuntimeError: asyncio.run() cannot be called from a running event loop` | Zaten çalışan bir döngünün içinden (örneğin Jupyter) `asyncio.run` çağrılmış | Orada doğrudan `await main()` yazın |
| Program iptal edilemiyor, takılıyor | `CancelledError` yakalanıp yutulmuş | Temizlikten sonra `raise` ile yeniden fırlatın |

## Özet

- **Eşzamanlılık**, tek bir işçinin bekleme sürelerini değerlendirerek birden fazla işi ilerletmesidir; ağ ve model çağrıları gibi beklemeli işlerde büyük kazanç sağlar.
- `async def` bir **eşyordam** tanımlar; `await` bir işin bitmesini beklerken olay döngüsüne yol verir; `asyncio.run` olay döngüsünü başlatır.
- `await`'siz çağrılan bir eşyordam çalışmaz; "never awaited" uyarısı bunun işaretidir.
- `asyncio.gather` eşyordamları eşzamanlı çalıştırıp sonuçları sırayla verir; `create_task` bir görevi arka planda başlatır; `TaskGroup` görevleri birlikte yönetir ve hata durumunda diğerlerini iptal eder.
- `asyncio.timeout` çağrılara süre sınırı koyar; iptal edilen eşyordam `CancelledError` alır ve onu yutmamalıdır.
- Asenkron kodda **engelleyici çağrılardan kaçının**: `asyncio.sleep` ve `asyncio.to_thread` kullanın.
- `async for` asenkron üreteçleri dolaşır; `async with` asenkron bağlam yöneticilerini kullanır.
- Temporal iş akışları asenkron yazılır ve **belirlenimci** olmak zorundadır; zamanla ilgili işler için Temporal'ın kendi araçları kullanılır.

## Alıştırmalar

1. **Hava durumu panosu.** Beş şehrin hava durumunu "getiren" bir `hava_getir(sehir)` eşyordamı yazın (her biri `asyncio.sleep` ile 0.2 ile 1.0 saniye arasında farklı bir süre beklesin ve sahte bir sıcaklık döndürsün). Beş şehri önce sırayla, sonra `gather` ile getirin ve iki yöntemin sürelerini karşılaştırın.
2. **İlk gelen kazanır.** Aynı veriyi üç farklı "yansı sunucudan" (mirror) isteyen ve **ilk** yanıt veren sunucunun sonucunu kullanıp diğerlerini iptal eden bir program yazın. İpucu: `asyncio.wait(gorevler, return_when=asyncio.FIRST_COMPLETED)` bitenleri ve bekleyenleri ayrı kümeler olarak döndürür; bekleyenleri `gorev.cancel()` ile iptal edin.
3. **Asenkron yeniden deneme.** 6. bölümdeki `yeniden_deneyerek` fonksiyonunun asenkron sürümünü yazın: `async def yeniden_deneyerek(islem, *args, deneme_hakki=5)`. Bekleme için `asyncio.sleep` kullanın ve her denemeye `asyncio.timeout` ile 0.5 saniyelik bir sınır koyun; zaman aşımını da geçici bir hata gibi ele alın.
4. **Sınırlı eşzamanlılık.** Bir yapay zekâ servisi aynı anda en fazla 2 isteğe izin veriyor olsun. 6 isteği gönderen ama aynı anda en fazla 2'sinin çalışmasına izin veren bir program yazın. İpucu: `asyncio.Semaphore(2)` bir bağlam yöneticisi olarak kullanılır (`async with sinirlayici:`); her isteğin başlangıç ve bitişini yazdırarak sınırın işlediğini gözlemleyin.

Çözümler: `kod/cozumler/bolum10.py`
