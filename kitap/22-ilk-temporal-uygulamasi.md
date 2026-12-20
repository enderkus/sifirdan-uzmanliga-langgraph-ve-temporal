# Bölüm 22: İlk Temporal Uygulaması

21\. bölümde Temporal'ın neden var olduğunu ve nasıl çalıştığını gördük, kurulumu tek dosyalık bir örnekle denedik. Bu bölümde gerçek bir uygulamanın nasıl düzenlendiğini öğreneceğiz: 21. bölümün başında çöken sipariş programını Temporal ile yeniden yazacak, worker'ı işin tam ortasında öldürecek ve siparişin kaldığı yerden devam ettiğini kendi gözlerimizle göreceğiz.

Bu bölümde şunları öğreneceksiniz:

- Bir Temporal projesini dosyalara ayırmak: paylaşılan tanımlar, activity'ler, workflow'lar, worker, başlatıcı
- Workflow'lara ve activity'lere veri taşımak
- Workflow başlatmanın yolları ve workflow kimliklerinin gücü
- Bir worker çöktüğünde gerçekte ne olduğu
- Belirlenimcilik kuralları ve Temporal'ın kum havuzu
- Senkron (engelleyici) activity'ler

## 22.1 Projenin düzeni

Gerçek bir uygulamada worker ile workflow'u başlatan program **ayrı süreçlerdir**; çoğu zaman ayrı makinelerde çalışırlar. Worker'lar sürekli çalışır ve görev kuyruğunu dinler; başlatıcı ise bir web sunucusunun içinde, bir müşteri "Satın al" düğmesine bastığında çalışan kod olabilir. Bu yüzden kodu beş dosyaya ayırıyoruz:

| Dosya | İçerik | Kim kullanır? |
|---|---|---|
| `paylasilan.py` | Görev kuyruğu adı, veri sınıfları | Herkes |
| `aktiviteler.py` | Activity fonksiyonları | Worker |
| `is_akislari.py` | Workflow sınıfları | Worker (ve tipleri için başlatıcı) |
| `calisan.py` | Worker'ı başlatan program | Worker süreci |
| `baslat.py` | Workflow başlatan program | Client süreci |

### Paylaşılan tanımlar

**Dosya:** `kod/bolum22/paylasilan.py`

```python
"""Worker'ın ve başlatıcının birlikte kullandığı tanımlar."""
from dataclasses import dataclass

GOREV_KUYRUGU = "siparis-kuyrugu"


@dataclass
class Siparis:
    siparis_no: str
    musteri: str
    tutar: float
    urunler: list[str]


@dataclass
class SiparisSonucu:
    siparis_no: str
    odeme_kodu: str
    kargo_takip_no: str
```

Görev kuyruğunun adını tek bir yerde tanımlamak, worker ile başlatıcının farklı adlar kullanması gibi sinsi bir hatayı önler (21. bölümün hata tablosunu hatırlayın: Worker'sız kalan bir workflow sessizce sonsuza kadar bekler).

Workflow'lara ve activity'lere veri, 7. bölümde gördüğümüz **dataclass**'larla taşınıyor. Temporal, bu nesneleri sunucuya gönderirken JSON'a çevirir ve worker'da yeniden nesneye dönüştürür; bu işi yapan bileşene **veri dönüştürücü** (data converter) denir. Varsayılan dönüştürücü; metinleri, sayıları, listeleri, sözlükleri, dataclass'ları ve bunların iç içe birleşimlerini tanır. Pydantic modellerini kullanmak isterseniz istemciyi `Client.connect(..., data_converter=pydantic_data_converter)` ile bağlarsınız (`from temporalio.contrib.pydantic import pydantic_data_converter`).

> **İpucu: Tek bir veri sınıfı kullanın.** Bir workflow'a beş ayrı argüman vermek yerine, beş alanlı tek bir dataclass vermek tavsiye edilir. Yarın altıncı bir alan eklemeniz gerektiğinde, varsayılan değeri olan bir alan ekleyerek bunu çalışmakta olan workflow'ları bozmadan yapabilirsiniz.

### Activity'ler

**Dosya:** `kod/bolum22/aktiviteler.py`

```python
"""Activity'ler: dış dünyayla konuşan, başarısız olabilecek işler."""
import asyncio
import os
from pathlib import Path

from temporalio import activity

from paylasilan import Siparis

OLAY_GUNLUGU = Path("olaylar.log")      # hangi işin, hangi worker'da, kaçıncı denemede yapıldığı


def gunluge_yaz(mesaj: str) -> None:
    calisan = os.environ.get("CALISAN_ADI", "worker")
    deneme = activity.info().attempt
    with OLAY_GUNLUGU.open("a", encoding="utf-8") as dosya:
        dosya.write(f"[{calisan}] {mesaj} (deneme {deneme})\n")


@activity.defn
async def karttan_cek(siparis: Siparis) -> str:
    await asyncio.sleep(1)                       # ödeme servisine istek atıyormuş gibi
    gunluge_yaz(f"karttan {siparis.tutar} TL çekildi")
    return f"ODEME-{siparis.siparis_no}"


@activity.defn
async def stok_ayir(siparis: Siparis) -> None:
    await asyncio.sleep(1)
    gunluge_yaz(f"{len(siparis.urunler)} ürün için stok ayrıldı")


@activity.defn
async def kargoya_ver(siparis: Siparis) -> str:
    gunluge_yaz("kargo kaydı başladı")
    await asyncio.sleep(2)                       # yavaş bir kargo servisi
    gunluge_yaz("kargoya verildi")
    return f"KARGO-{siparis.siparis_no}"
```

Üç activity, siparişin üç adımı. Gerçek servislere bağlanmak yerine biraz bekleyip yaptıklarını bir **olay günlüğü** dosyasına yazıyorlar. Günlüğe hangi worker'da çalıştıklarını ve kaçıncı denemede olduklarını da yazıyoruz. `activity.info()`, çalışan activity hakkında bilgi verir; `attempt` alanı kaçıncı deneme olduğunu söyler. Bu bilgiler çökme deneyinde işimize yarayacak.

### Workflow

**Dosya:** `kod/bolum22/is_akislari.py`

```python
"""Workflow: siparişin adımlarını ve sırasını tarif eder."""
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from aktiviteler import kargoya_ver, karttan_cek, stok_ayir
    from paylasilan import Siparis, SiparisSonucu


@workflow.defn
class SiparisAkisi:
    @workflow.run
    async def run(self, siparis: Siparis) -> SiparisSonucu:
        workflow.logger.info("Sipariş işleniyor: %s", siparis.siparis_no)
        zaman_asimi = timedelta(seconds=5)

        odeme_kodu = await workflow.execute_activity(karttan_cek, siparis, start_to_close_timeout=zaman_asimi)
        await workflow.execute_activity(stok_ayir, siparis, start_to_close_timeout=zaman_asimi)
        takip_no = await workflow.execute_activity(kargoya_ver, siparis, start_to_close_timeout=zaman_asimi)

        return SiparisSonucu(siparis.siparis_no, odeme_kodu, takip_no)
```

Siparişin iş mantığının tamamı bu kadar: Üç activity'yi sırayla çalıştır, sonuçlarını bir `SiparisSonucu` nesnesinde topla. Yeniden deneme yok, kayıt yok, kurtarma kodu yok; hepsini Temporal üstleniyor. 21. bölümün başındaki düz koda ne kadar benzediğine dikkat edin.

İki yeni şey var:

- **`workflow.unsafe.imports_passed_through()`**: Temporal, workflow dosyasını bir kum havuzunda yeniden içe aktarır (22.5'te anlatacağız). Bu blok içinde içe aktarılan modüller kum havuzuna yeniden yüklenmeden, olduğu gibi "geçirilir". Activity'leri ve veri sınıflarını içeren modülleri böyle içe aktarmak hem daha hızlıdır hem de bu modüllerin içindeki kum havuzuna uygun olmayan kodun (dosya işlemleri gibi) sorun çıkarmasını önler. Adındaki "unsafe" (güvensiz) kelimesi, bu modüllerin workflow içinde belirlenimci kullanılacağının sorumluluğunu sizin aldığınızı hatırlatır.
- **`workflow.logger`**: Workflow içinden günlük yazmak için kullanılır. Sıradan bir günlükçüden farkı, yeniden oynatma sırasında susmasıdır; aksi hâlde bir worker workflow'u her yeniden oynattığında aynı mesajlar tekrar tekrar yazılırdı. Activity'ler için de `activity.logger` vardır.

### Worker

**Dosya:** `kod/bolum22/calisan.py`

```python
"""Worker: görev kuyruğunu dinler, workflow ve activity kodunu çalıştırır."""
import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from aktiviteler import kargoya_ver, karttan_cek, stok_ayir
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU


async def main():
    client = await Client.connect("localhost:7233")
    worker = Worker(
        client,
        task_queue=GOREV_KUYRUGU,
        workflows=[SiparisAkisi],
        activities=[karttan_cek, stok_ayir, kargoya_ver],
    )
    print("Worker çalışıyor. Durdurmak için Ctrl+C.")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
```

Worker'a hangi workflow'ları ve activity'leri çalıştırabileceğini söylüyoruz. `worker.run()`, worker'ı siz durdurana kadar (Ctrl+C) çalıştırır. Bir worker'ı kaydedilmemiş bir workflow ya da activity için görev alırsa o görevi işleyemez; bu yüzden yeni bir activity eklediğinizde onu bu listeye de eklemeyi unutmayın.

### Başlatıcı

**Dosya:** `kod/bolum22/baslat.py`

```python
"""Başlatıcı: Temporal'dan bir workflow çalıştırmasını başlatmasını ister."""
import asyncio

from temporalio.client import Client

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    siparis = Siparis("S-1001", "Deniz Yılmaz", 750.0, ["kitap", "ayraç"])

    sonuc = await client.execute_workflow(
        SiparisAkisi.run, siparis, id=f"siparis-{siparis.siparis_no}", task_queue=GOREV_KUYRUGU
    )
    print(f"Sonuç: {sonuc}")
    print(f"\nOlay günlüğü:\n{OLAY_GUNLUGU.read_text(encoding='utf-8')}")
    OLAY_GUNLUGU.unlink()


if __name__ == "__main__":
    asyncio.run(main())
```

## 22.2 Çalıştırmak

Üç terminale ihtiyacınız var:

1. Birincisinde Temporal sunucusu çalışıyor olmalı: `temporal server start-dev`
2. İkincisinde worker'ı başlatın: `uv run calisan.py`
3. Üçüncüsünde siparişi başlatın: `uv run baslat.py`

*Çıktı:*

```text
Sonuç: SiparisSonucu(siparis_no='S-1001', odeme_kodu='ODEME-S-1001', kargo_takip_no='KARGO-S-1001')

Olay günlüğü:
[worker] karttan 750.0 TL çekildi (deneme 1)
[worker] 2 ürün için stok ayrıldı (deneme 1)
[worker] kargo kaydı başladı (deneme 1)
[worker] kargoya verildi (deneme 1)
```

Başlatıcı, workflow bitene kadar bekledi ve sonucu bir `SiparisSonucu` nesnesi olarak aldı: Temporal dataclass'ı JSON'a çevirip sunucuda sakladı, sonra başlatıcıda yeniden nesneye dönüştürdü. Olay günlüğü, her activity'nin bir kez ve ilk denemede çalıştığını gösteriyor.

Web arayüzünde (`http://localhost:8233`) `siparis-S-1001` kimlikli workflow'u açın. Girdinin ve sonucun JSON hâlini, üç activity'nin olaylarını ve her birinin ne kadar sürdüğünü görebilirsiniz.

### `execute_workflow` ve `start_workflow`

`execute_workflow`, workflow'u başlatır ve **bitmesini bekler**. Birkaç saniyelik işler için uygundur. Ama Temporal'ın asıl gücü saatler, günler süren işlerdedir; başlatıcının bu kadar beklemesi anlamsızdır. O zaman `start_workflow` kullanılır: Workflow'u başlatır ve hemen bir **tutamaç** (handle) döndürür. Tutamaç, o workflow çalıştırmasına ait bir uzaktan kumanda gibidir:

```python
tutamac = await client.start_workflow(SiparisAkisi.run, siparis, id="siparis-S-1001", task_queue=GOREV_KUYRUGU)
# ... başka işler ...
sonuc = await tutamac.result()           # bitmesini bekle
durum = await tutamac.describe()         # durumunu sor (RUNNING, COMPLETED, FAILED...)
```

Tutamaç elinizde değilse, workflow kimliğiyle her zaman yeniden alabilirsiniz: `client.get_workflow_handle("siparis-S-1001")`. Başka bir programdan, başka bir günde, başka bir makinede. 24. bölümde tutamaçla çalışan bir workflow'a mesaj göndermeyi ve ondan bilgi istemeyi de göreceğiz.

## 22.3 Workflow kimliklerinin gücü

Workflow kimliğini rastgele seçmedik: `siparis-S-1001`, iş anlamı taşıyan bir kimlik. Temporal aynı kimlikle **aynı anda yalnızca bir** workflow çalıştırmasına izin verir. Bu, sipariş gibi işlerde çok değerli bir garantidir:

**Dosya:** `kod/bolum22/ayni_siparis.py`

```python
import asyncio

from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis


async def siparis_baslat(client: Client, siparis: Siparis) -> None:
    try:
        await client.start_workflow(
            SiparisAkisi.run, siparis,
            id=f"siparis-{siparis.siparis_no}",                    # iş anlamı taşıyan kimlik
            task_queue=GOREV_KUYRUGU,
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,  # biten kimlik de tekrar kullanılamasın
        )
        print(f"{siparis.siparis_no}: başlatıldı")
    except WorkflowAlreadyStartedError:
        print(f"{siparis.siparis_no}: REDDEDİLDİ, bu sipariş zaten işlendi ya da işleniyor")


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    siparis = Siparis("S-3003", "Ece Kara", 420.0, ["defter"])

    await siparis_baslat(client, siparis)
    await siparis_baslat(client, siparis)        # kullanıcı "Satın al"a iki kez bastı

    await client.get_workflow_handle("siparis-S-3003").result()
    print("İlk çalıştırma bitti.")
    await siparis_baslat(client, siparis)        # bir gün sonra aynı istek yeniden geldi

    odemeler = OLAY_GUNLUGU.read_text(encoding="utf-8").count("karttan") if OLAY_GUNLUGU.exists() else 0
    print(f"Bu programın yol açtığı karttan çekim sayısı: {odemeler}")
    OLAY_GUNLUGU.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
S-3003: başlatıldı
S-3003: REDDEDİLDİ, bu sipariş zaten işlendi ya da işleniyor
İlk çalıştırma bitti.
S-3003: REDDEDİLDİ, bu sipariş zaten işlendi ya da işleniyor
Bu programın yol açtığı karttan çekim sayısı: 1
```

Müşterinin "Satın al" düğmesine iki kez basması, ağdaki bir aksaklık yüzünden isteğin iki kez gelmesi ya da bir yeniden deneme mekanizmasının isteği tekrarlaması... Hepsinde ikinci başlatma `WorkflowAlreadyStartedError` ile reddedildi ve kart yalnızca bir kez çekildi. Varsayılan olarak, biten bir workflow'un kimliği yeniden kullanılabilir; `id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE` ile bunu da engelledik, böylece aynı sipariş bir gün sonra bile yeniden işlenemez.

Bu programı ikinci kez çalıştırırsanız (sunucuyu yeniden başlatmadan) üç başlatma da reddedilir: Sunucu `S-3003`'ün işlendiğini hatırlıyor.

## 22.4 Çökme deneyi

Şimdi bölümün en önemli deneyine geldik. Bir siparişi başlatıp worker'ı, kargo adımının ortasında hiçbir uyarı vermeden öldüreceğiz (Linux ve macOS'taki `kill -9`'un yaptığı gibi: süreç temizlik yapma fırsatı bile bulamaz). Sonra yeni bir worker başlatıp ne olduğunu izleyeceğiz.

Bunu elle de yapabilirsiniz: Worker'ı başlatın, `baslat.py`'yi çalıştırın ve olay günlüğünde "kargo kaydı başladı" satırını görür görmez worker'ın terminalinde Ctrl+C'ye basın; birkaç saniye sonra worker'ı yeniden başlatın. Ben deneyi tekrarlanabilir kılmak için onu küçük bir programla otomatikleştirdim:

**Dosya:** `kod/bolum22/cokme_deneyi.py`

```python
"""Deney: Worker'ı işin ortasında öldürüp yerine yenisini başlatıyoruz."""
import asyncio
import os
import signal
import subprocess
import sys
from pathlib import Path

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis

KLASOR = Path(__file__).parent


def worker_baslat(ad: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "calisan.py"], cwd=KLASOR,
        env={**os.environ, "CALISAN_ADI": ad}, stdout=subprocess.DEVNULL,
    )


async def gunlukte_bekle(metin: str) -> None:
    while not (OLAY_GUNLUGU.exists() and metin in OLAY_GUNLUGU.read_text(encoding="utf-8")):
        await asyncio.sleep(0.1)


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")

    worker_a = worker_baslat("worker-A")
    tutamac = await client.start_workflow(
        SiparisAkisi.run, Siparis("S-2002", "Can Demir", 1200.0, ["kulaklık"]),
        id="siparis-S-2002", task_queue=GOREV_KUYRUGU,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,   # deney tekrarlanabilsin diye
    )
    print("Workflow başlatıldı.")

    await gunlukte_bekle("kargo kaydı başladı")
    worker_a.send_signal(signal.SIGKILL)          # kill -9: hiçbir temizlik yapmadan, anında
    worker_a.wait()
    print("worker-A kargo adımının ortasında öldürüldü.")

    durum = (await tutamac.describe()).status
    print(f"Workflow'un durumu: {durum.name}")

    await asyncio.sleep(2)
    print("worker-B başlatılıyor...")
    worker_b = worker_baslat("worker-B")
    try:
        sonuc = await tutamac.result()
        print(f"Sonuç: {sonuc}")
    finally:
        worker_b.send_signal(signal.SIGINT)
        worker_b.wait()

    print(f"\nOlay günlüğü:\n{OLAY_GUNLUGU.read_text(encoding='utf-8')}")
    OLAY_GUNLUGU.unlink()


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Workflow başlatıldı.
worker-A kargo adımının ortasında öldürüldü.
Workflow'un durumu: RUNNING
worker-B başlatılıyor...
Sonuç: SiparisSonucu(siparis_no='S-2002', odeme_kodu='ODEME-S-2002', kargo_takip_no='KARGO-S-2002')

Olay günlüğü:
[worker-A] karttan 1200.0 TL çekildi (deneme 1)
[worker-A] 1 ürün için stok ayrıldı (deneme 1)
[worker-A] kargo kaydı başladı (deneme 1)
[worker-B] kargo kaydı başladı (deneme 2)
[worker-B] kargoya verildi (deneme 2)
```

Adım adım ne olduğuna bakalım:

1. **worker-A** ödemeyi aldı, stoku ayırdı ve kargo kaydına başladı. Her tamamlanan activity'nin sonucu sunucudaki olay geçmişine yazıldı.
2. worker-A öldürüldüğünde workflow'un durumu hâlâ `RUNNING`'di. Sunucu açısından hiçbir şey kaybolmadı; yalnızca o an kimse işi yapmıyordu.
3. **worker-B** başladığında sunucudan workflow görevini aldı ve workflow kodunu **baştan** çalıştırdı. Kod `karttan_cek`'i çağırmak istediğinde Temporal geçmişe baktı: "Bu zaten yapıldı, sonucu `ODEME-S-2002`." Activity yeniden çalıştırılmadı; aynısı `stok_ayir` için de oldu. Kod, birkaç milisaniyede kargo adımına ulaştı.
4. Kargo activity'si ise yarıda kalmıştı: Başlamış ama bitmemişti. Temporal bunu, activity'nin `start_to_close_timeout` süresi (5 saniye) dolduğunda fark etti ve activity'yi **yeniden denedi**. Bu sefer iş worker-B'ye düştü; günlükteki "deneme 2" ifadesi bunu gösteriyor.
5. Müşterinin kartından yalnızca **bir kez** para çekildi ve sipariş tamamlandı.

Bu deneyde 21. bölümdeki bütün altyapı ihtiyaçlarının karşılandığını görüyorsunuz: ilerlemenin kaydı, yarıda kalan işin fark edilmesi, yeniden deneme ve başka bir makinede devam. Biz bunların hiçbiri için kod yazmadık.

### Activity'ler en az bir kez çalışır

Günlükte dikkat çeken bir ayrıntı var: "kargo kaydı başladı" satırı **iki kez** yazılmış. worker-A kargo işine başlamış, ama bitiremeden ölmüştü; worker-B işi baştan yaptı. Temporal workflow'un kendisi için "kaldığı yerden devam" garantisi verir, ama tek bir activity'nin **içi** için veremez: Yarıda kalan bir activity baştan çalıştırılır. Bu yüzden activity'lerin **en az bir kez** (at least once) çalıştığı söylenir.

Sonuç: Activity'lerinizi, iki kez çalışmaları sorun yaratmayacak biçimde, yani **eşgüdümlü** (idempotent) yazmalısınız. Eşgüdümlü bir işlem, bir kez yapılsa da birden fazla kez yapılsa da aynı sonucu doğurur. Bunun en yaygın yolu, dış servise her işlem için benzersiz bir **eşgüdüm anahtarı** (idempotency key) göndermektir; ödeme servislerinin çoğu bunu destekler: "Bu anahtarla zaten bir ödeme aldıysan, ikincisini alma, ilkinin sonucunu döndür." Anahtar olarak workflow kimliği ile activity'nin adını birleştirmek iyi bir başlangıçtır (`siparis-S-2002-karttan_cek` gibi); `activity.info()` her ikisini de verir. 23. bölümde activity'leri ve hataları daha ayrıntılı ele alacağız.

## 22.5 Belirlenimcilik ve kum havuzu

21\. bölümde workflow kodunun belirlenimci olması gerektiğini söylemiştik: Yeniden oynatıldığında aynı kararları vermeli. Temporal'ın Python kütüphanesi bu kurala uyup uymadığınızı denetlemek için workflow kodunu bir **kum havuzunda** (sandbox) çalıştırır. Kum havuzu, workflow dosyasını yalıtılmış bir ortamda yeniden içe aktarır ve belirlenimci olmayan bazı işlemleri yasaklar. Bakalım bir kuralı çiğnediğimizde ne oluyor:

**Dosya:** `kod/bolum22/kural_ihlali.py`

```python
import asyncio
import random
from datetime import datetime

from temporalio import workflow
from temporalio.client import Client
from temporalio.worker import Worker


@workflow.defn
class KuralDisiAkis:
    @workflow.run
    async def run(self) -> str:
        indirim = random.choice([5, 10, 15])                 # YANLIŞ: her yeniden oynatmada farklı
        return f"{datetime.now():%H:%M} itibarıyla indirim %{indirim}"   # YANLIŞ: saat de öyle


@workflow.defn
class KuralaUygunAkis:
    @workflow.run
    async def run(self) -> str:
        indirim = workflow.random().choice([5, 10, 15])       # Temporal'ın belirlenimci rastgelesi
        saat = workflow.now()                                 # olay geçmişine kaydedilen zaman
        return f"Kurala uygun akış: {saat:%Y} kampanyasında indirim %{indirim}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="kural-kuyrugu", workflows=[KuralDisiAkis, KuralaUygunAkis]):
        print(await client.execute_workflow(KuralaUygunAkis.run, id="kurala-uygun", task_queue="kural-kuyrugu"))

        tutamac = await client.start_workflow(KuralDisiAkis.run, id="kural-disi", task_queue="kural-kuyrugu")
        try:
            await asyncio.wait_for(tutamac.result(), timeout=5)
        except TimeoutError:
            print(f"\n5 saniye geçti; workflow'un durumu: {(await tutamac.describe()).status.name}")
            async for olay in tutamac.fetch_history_events():
                if olay.HasField("workflow_task_failed_event_attributes"):
                    mesaj = olay.workflow_task_failed_event_attributes.failure.message
                    print(f"Olay geçmişindeki hata:\n  {mesaj.split('. ')[0]}.")
                    break
            await tutamac.terminate("örnek bitti")
            print("Workflow elle sonlandırıldı.")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Kurala uygun akış: 2026 kampanyasında indirim %5
2026-12-20T01:00:45.734869Z  WARN temporalio_sdk_core::worker::workflow: Failing workflow task run_id=01a290f7-251e-7b6a-8fd6-889b56d3d4bc failure=Failure { failure: Some(Failure { message: "Cannot access random.choice.__call__ from inside  …(satır kısaltıldı)

5 saniye geçti; workflow'un durumu: RUNNING
Olay geçmişindeki hata:
  Cannot access random.choice.__call__ from inside a workflow.
Workflow elle sonlandırıldı.
```

`KuralaUygunAkis` sorunsuz çalıştı. `KuralDisiAkis` ise `random.choice`'u çağırdığı anda durdu. Çıktının ilk satırı, worker'ın yazdığı (kitapta kısaltılmış) bir uyarı: "workflow görevi başarısız oluyor". Bu tür çok uzun günlük satırlarını kitapta kısalttım; kendi ekranınızda tamamını, hatanın tam yerini gösteren yığın izi dahil göreceksiniz.

Asıl dikkat çekici olan, workflow'un durumu: `FAILED` değil, `RUNNING`. Workflow kodundaki bir Python hatası (bir `ApplicationError` dışındaki istisnalar; 23. bölümde göreceğiz) workflow'u başarısız kılmaz; yalnızca o **workflow görevini** başarısız kılar. Temporal görevi bir süre sonra tekrar dener, hata devam ettikçe workflow bekler. İlk bakışta tuhaf görünebilir, ama son derece kullanışlı bir davranıştır: Hatalı bir kod yüzünden binlerce sipariş başarısız olmaz; askıda kalır. Siz hatayı düzeltip worker'ı yeni kodla yeniden başlattığınızda, bekleyen workflow'lar kaldıkları yerden devam eder. Biz burada workflow'u `terminate` ile elle sonlandırdık; bu, workflow'u anında ve kalıcı olarak durdurur.

### Workflow kodunun kuralları

| Yapmayın | Yerine |
|---|---|
| `datetime.now()`, `time.time()` | `workflow.now()` (olay geçmişindeki zaman) |
| `random.random()`, `random.choice(...)` | `workflow.random()` (her çalıştırmaya özgü, belirlenimci) |
| `uuid.uuid4()` | `workflow.uuid4()` |
| `time.sleep(...)` | `await asyncio.sleep(...)` (dayanıklı bir zamanlayıcıya dönüşür; 24. bölüm) |
| Dosya okumak/yazmak, ağ istekleri, veritabanı, LLM çağrıları | Bir activity'de yapın |
| İş parçacıkları (threads), `asyncio.to_thread` | Activity'ler |
| Değişebilir global değişkenler | Workflow sınıfının özellikleri (`self.xxx`) |
| Bir metin kümesi (`set`) üzerinde sırası önemli bir döngü | Listeye çevirip sıralayın (`sorted(kume)`) |

Son madde sinsi bir tuzaktır: Python, güvenlik nedeniyle metinlerin özet (hash) değerlerini her süreçte farklı hesaplar; bu yüzden metinlerden oluşan bir kümenin dolaşım sırası iki farklı worker'da farklı olabilir. Küme üzerinde dolaşıp sırayla activity başlatan bir workflow, başka bir worker'da yeniden oynatıldığında activity'leri farklı sırada istemeye kalkar. Kum havuzu bunu yakalayamaz.

Kum havuzu bütün hataları yakalayamaz; yalnızca bilinen tehlikeli fonksiyonları engeller. 26. bölümde, workflow kodunuzu kaydedilmiş geçmişlere karşı yeniden oynatarak belirlenimciliği test etmeyi öğreneceğiz.

## 22.6 Senkron activity'ler

Şimdiye kadarki activity'lerin hepsi `async def` ile tanımlıydı. Ama kullandığınız kütüphanelerin hepsi asenkron değildir: Bir PDF kütüphanesi, eski bir veritabanı sürücüsü ya da `requests` gibi bir HTTP kütüphanesi engelleyicidir. 10. bölümde gördüğümüz gibi, engelleyici bir çağrıyı asenkron bir fonksiyonun içinde yapmak, olay döngüsünü (ve dolayısıyla worker'ın bütün işlerini) dondurur.

Bu durumda activity'yi sıradan bir `def` ile yazarsınız ve worker'a, senkron activity'leri çalıştıracağı bir **iş parçacığı havuzu** verirsiniz:

**Dosya:** `kod/bolum22/senkron_activity.py`

```python
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


@activity.defn
def pdf_olustur(rapor_adi: str) -> str:          # async değil: sıradan, engelleyici bir fonksiyon
    time.sleep(1)                                # engelleyici bir kütüphane çağrısı gibi
    return f"{rapor_adi}.pdf hazır"


@workflow.defn
class RaporAkisi:
    @workflow.run
    async def run(self, raporlar: list[str]) -> list[str]:
        # Üç activity'yi aynı anda başlatıp hepsinin bitmesini bekliyoruz (10. bölümdeki gather)
        gorevler = [
            workflow.execute_activity(pdf_olustur, ad, start_to_close_timeout=timedelta(seconds=10))
            for ad in raporlar
        ]
        return list(await asyncio.gather(*gorevler))


async def main():
    client = await Client.connect("localhost:7233")
    with ThreadPoolExecutor(max_workers=10) as havuz:
        async with Worker(
            client, task_queue="rapor-kuyrugu", workflows=[RaporAkisi], activities=[pdf_olustur],
            activity_executor=havuz,             # senkron activity'ler bu iş parçacığı havuzunda çalışır
        ):
            bas = time.perf_counter()
            sonuc = await client.execute_workflow(
                RaporAkisi.run, ["ocak", "subat", "mart"], id="rapor-ilk-ceyrek", task_queue="rapor-kuyrugu"
            )
            print(f"{sonuc} ({time.perf_counter() - bas:.0f} sn)")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
['ocak.pdf hazır', 'subat.pdf hazır', 'mart.pdf hazır'] (1 sn)
```

Her biri bir saniye süren üç PDF, havuzdaki üç ayrı iş parçacığında aynı anda üretildi ve toplam süre bir saniye oldu. Workflow tarafında ise 10. bölümdeki `asyncio.gather`'ı kullandık: Workflow içinde `asyncio.gather`, birden fazla activity'yi paralel başlatıp hepsinin sonucunu beklemenin standart yoludur ve belirlenimcidir.

> **Hangisi?** Kullandığınız kütüphane asenkronsa (`httpx`'in asenkron istemcisi, `ChatAnthropic`'in `ainvoke`'u gibi) `async def`, değilse `def` + `activity_executor`. Asla `async def` bir activity içinde engelleyici bir çağrı yapmayın.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Workflow `RUNNING`'de takılı; worker çıktısında `Failing workflow task` uyarıları | Workflow kodunda bir istisna (ör. kum havuzu ihlali, yazım hatası) | Uyarıdaki hatayı düzeltin ve worker'ı yeniden başlatın; workflow kaldığı yerden devam eder |
| `Cannot access datetime.datetime.now.__call__ from inside a workflow` | Workflow içinde belirlenimci olmayan bir fonksiyon | `workflow.now()`, `workflow.random()`, `workflow.uuid4()` ya da bir activity |
| Worker başlarken `RuntimeError: Failed validating workflow ...`, altında `Cannot access pathlib.Path.resolve.__call__ ...` gibi bir mesaj | Workflow dosyasının üst düzeyinde (fonksiyonların dışında) kum havuzunun yasakladığı bir işlem var | O kodu `imports_passed_through()` bloğuna, bir fonksiyonun içine ya da ayrı bir modüle taşıyın |
| `WorkflowAlreadyStartedError` | Aynı kimlikle çalışan (ya da yeniden kullanım politikası izin vermeyen) bir workflow var | Kimliği değiştirin ya da bu davranışı bilerek kullanın (çift işlemi önlemek için) |
| Activity hiç çalışmıyor; olay geçmişinde `activity_task_scheduled`'da kalıyor | Activity, worker'ın `activities` listesinde yok | Worker'a ekleyin ve yeniden başlatın |
| Worker'ın bütün işleri yavaşlıyor, zaman aşımları başlıyor | `async def` activity içinde engelleyici bir çağrı (`time.sleep`, `requests.get`...) | Asenkron kütüphane kullanın ya da activity'yi `def` yapıp `activity_executor` verin |
| `TypeError: Object of type ... is not JSON serializable` (ya da benzeri bir dönüştürme hatası) | Workflow'a/activity'ye veri dönüştürücünün tanımadığı bir nesne verildi | Dataclass ya da temel tipler kullanın; Pydantic için `pydantic_data_converter` |
| Bir çökme sonrası e-posta iki kez gitti | Activity'ler en az bir kez çalışır | Activity'yi eşgüdümlü yazın (eşgüdüm anahtarı) |

## Özet

- Bir Temporal projesinde paylaşılan tanımlar, activity'ler, workflow'lar, worker ve başlatıcı ayrı dosyalarda durur; worker ile başlatıcı ayrı süreçlerdir.
- Veriler dataclass'larla taşınır; veri dönüştürücü onları JSON'a çevirir. Tek bir veri sınıfı kullanmak, ileride alan eklemeyi kolaylaştırır.
- `execute_workflow` başlatıp bekler; `start_workflow` bir tutamaç döndürür. Tutamaçla sonuç beklenir, durum sorulur; workflow kimliğiyle tutamaç her zaman yeniden alınabilir.
- Aynı kimlikle aynı anda tek bir workflow çalışabilir; iş anlamı taşıyan kimlikler çift işlemi önler. `id_reuse_policy` biten kimliklerin yeniden kullanımını denetler.
- Bir worker çöktüğünde workflow `RUNNING` kalır; başka bir worker workflow kodunu yeniden oynatır, tamamlanmış activity'leri geçmişten okur ve yarıda kalan activity'yi zaman aşımından sonra yeniden dener.
- Activity'ler en az bir kez çalışır; onları eşgüdümlü yazın.
- Workflow kodu kum havuzunda çalışır; belirlenimci olmayan işlemler yasaktır ve workflow kodundaki hatalar workflow'u başarısız kılmaz, askıya alır. Belirlenimci karşılıklar: `workflow.now()`, `workflow.random()`, `workflow.uuid4()`, `asyncio.sleep`.
- Engelleyici kütüphaneler için `def` activity'ler ve worker'da `activity_executor` kullanılır; paralel activity'ler `asyncio.gather` ile başlatılır.

## Alıştırmalar

1. **Bildirim adımı.** Sipariş workflow'una dördüncü bir activity ekleyin: `musteriye_bildir(siparis, takip_no)`. Bu activity olay günlüğüne "Deniz Yılmaz'a e-posta gönderildi: KARGO-S-1001" gibi bir satır yazsın. Worker'a eklemeyi unutmayın. Activity'nin, bir çökme sonrası iki kez çalışırsa müşteriye iki e-posta göndermemesi için olay günlüğünde aynı anahtarla bir kayıt olup olmadığına bakan basit bir eşgüdüm kontrolü yazın.
2. **Paralel adımlar.** Stok ayırma ve kargo şirketinden fiyat teklifi alma (`kargo_teklifi_al` adında yeni bir activity) birbirinden bağımsızdır. Workflow'u, ödemeden sonra bu ikisini `asyncio.gather` ile paralel çalıştıracak şekilde değiştirin. Toplam sürenin kısaldığını ölçün.
3. **Toplu sipariş.** Beş siparişi `start_workflow` ile art arda başlatan, sonra tutamaçları kullanarak hepsinin sonuçlarını bekleyen bir başlatıcı yazın. Tek bir worker beş siparişi aynı anda işleyebiliyor mu? Toplam süreyi ölçerek cevaplayın.
4. **Belirlenimcilik avı.** Aşağıdaki workflow kodunda belirlenimcilik kuralını çiğneyen üç satırı bulun ve düzeltin:
   ```python
   @workflow.defn
   class KampanyaAkisi:
       @workflow.run
       async def run(self, musteriler: list[str]) -> str:
           baslangic = time.time()
           secilenler = {m for m in musteriler if len(m) > 3}
           for musteri in secilenler:
               await workflow.execute_activity(kupon_gonder, musteri, start_to_close_timeout=timedelta(seconds=10))
           kod = str(uuid.uuid4())[:8]
           return f"{kod}: {len(secilenler)} kupon, {time.time() - baslangic:.0f} sn"
   ```

Çözümler: `kod/cozumler/bolum22.py`
