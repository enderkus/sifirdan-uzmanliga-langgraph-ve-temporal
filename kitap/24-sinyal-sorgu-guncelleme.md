# Bölüm 24: Sinyaller, Sorgular, Güncellemeler ve Zamanlayıcılar

Şimdiye kadarki workflow'lar başlatıldıktan sonra dış dünyayla yalnızca activity'ler aracılığıyla konuştu; başlatıcı da yalnızca sonucu bekledi. Oysa gerçek iş süreçleri konuşmalarla doludur: Bir masraf talebi yöneticinin onayını bekler, bir müşteri sepetine ürün ekler, bir destek ekranı "bu talep şu an hangi aşamada?" diye sorar, bir abonelik üç gün sonra hatırlatma gönderir.

17\. bölümde LangGraph'ta bunun bir yolunu görmüştük: `interrupt` ile graf durur, dışarıdan `Command(resume=...)` ile sürdürülür. Temporal'da çalışan bir workflow ile konuşmanın üç yolu ve zamanı yönetmenin dayanıklı araçları vardır. Bu bölümde şunları öğreneceksiniz:

- **Dayanıklı zamanlayıcılar**: günler süren beklemeler
- **Sinyaller** (signals): workflow'a tek yönlü mesaj göndermek
- **Sorgular** (queries): workflow'un durumunu okumak
- **Güncellemeler** (updates): workflow'u değiştirip cevap almak
- Bir koşulu zaman sınırıyla beklemek: `workflow.wait_condition`
- Workflow'u iptal etmek ve temizlik yapmak

## 24.1 Dayanıklı zamanlayıcılar

Workflow kodunda `await asyncio.sleep(...)` yazdığınızda, Temporal bunu sıradan bir uyku olarak değil, sunucuda saklanan bir **zamanlayıcı** (timer) olarak uygular:

**Dosya:** `kod/bolum24/zamanlayici.py`

```python
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


@activity.defn
async def hatirlatma_gonder(mesaj: str) -> None:
    print(f"  [bildirim] {mesaj}")


@workflow.defn
class DenemeSuresi:
    """Ücretsiz deneme süresi boyunca kullanıcıya hatırlatmalar gönderir."""

    @workflow.run
    async def run(self, kullanici: str, gun_uzunlugu_sn: float) -> str:
        gun = timedelta(seconds=gun_uzunlugu_sn)        # gerçekte timedelta(days=1)
        for kalan_gun in (3, 2, 1):
            await workflow.execute_activity(
                hatirlatma_gonder, f"{kullanici}, deneme sürenizin bitmesine {kalan_gun} gün kaldı",
                start_to_close_timeout=timedelta(seconds=10),
            )
            await asyncio.sleep(gun.total_seconds())    # dayanıklı zamanlayıcı
        return f"{kullanici} için deneme süresi bitti"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="deneme-kuyrugu", workflows=[DenemeSuresi],
                      activities=[hatirlatma_gonder]):
        tutamac = await client.start_workflow(DenemeSuresi.run, args=["Zeynep", 1.0],
                                              id="deneme-zeynep", task_queue="deneme-kuyrugu")
        print(await tutamac.result())
        zamanlayicilar = [o for o in [olay async for olay in tutamac.fetch_history_events()]
                          if o.WhichOneof("attributes").startswith("timer")]
        print(f"Olay geçmişindeki zamanlayıcı olayları: {len(zamanlayicilar)} "
              f"({', '.join(sorted({o.WhichOneof('attributes').removesuffix('_event_attributes') for o in zamanlayicilar}))})")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
  [bildirim] Zeynep, deneme sürenizin bitmesine 3 gün kaldı
  [bildirim] Zeynep, deneme sürenizin bitmesine 2 gün kaldı
  [bildirim] Zeynep, deneme sürenizin bitmesine 1 gün kaldı
Zeynep için deneme süresi bitti
Olay geçmişindeki zamanlayıcı olayları: 6 (timer_fired, timer_started)
```

Örnek hızlı bitsin diye bir "gün"ü bir saniye yaptık; gerçek uygulamada `timedelta(days=1)` yazardınız. Olay geçmişindeki altı zamanlayıcı olayı (üç `timer_started`, üç `timer_fired`) beklemelerin sunucuda kaydedildiğini gösteriyor.

Bunun anlamı şu: Workflow bir günlük bir uykudayken worker'ı kapatabilir, sunucuyu yeniden başlatabilir, yeni bir sürüm yükleyebilirsiniz. Zamanlayıcı sunucuda durur. Süre dolduğunda sunucu bir workflow görevi oluşturur, o an çalışan bir worker görevi alır, workflow'u yeniden oynatarak uykudan sonraki satıra kadar getirir ve devam eder. Uyuyan bir workflow hiçbir kaynak tüketmez: Ne bellekte tutulur ne de bir iş parçacığı onu bekler. Milyonlarca workflow aynı anda uyuyabilir.

> **Uyarı:** Workflow kodunda `time.sleep` asla kullanılmaz (22. bölümdeki kurallar); yalnızca `asyncio.sleep` (ya da eşdeğeri `workflow.sleep`) dayanıklı bir zamanlayıcıya dönüşür.

26\. bölümde, günler süren bu tür workflow'ları zamanı "ileri sararak" birkaç saniyede test etmeyi öğreneceğiz.

## 24.2 Sinyaller ve sorgular: Bir onay akışı

Bir çalışanın masraf talebini düşünelim: Talep oluşturulur, yönetici onaylar ya da reddeder; üç gün içinde kimse karar vermezse talep otomatik olarak reddedilir. Bu sırada çalışan, talebinin hangi aşamada olduğunu görmek ister.

**Dosya:** `kod/bolum24/onay_akisi.py`

```python
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "masraf-kuyrugu"


@dataclass
class Masraf:
    calisan: str
    aciklama: str
    tutar: float
    onay_suresi_sn: float = 3 * 24 * 3600          # timedelta JSON'a çevrilemez; saniye taşıyoruz


@dataclass
class Karar:
    onaylandi: bool
    yonetici: str
    not_: str = ""


@activity.defn
async def odeme_yap(masraf: Masraf) -> str:
    return f"{masraf.calisan} hesabına {masraf.tutar} TL ödendi"


@workflow.defn
class MasrafOnayi:
    def __init__(self) -> None:
        self.karar: Karar | None = None
        self.asama = "onay bekleniyor"

    @workflow.signal
    async def karar_ver(self, karar: Karar) -> None:          # dışarıdan gelen tek yönlü mesaj
        self.karar = karar

    @workflow.query
    def durum(self) -> str:                                   # salt okunur bilgi
        return self.asama

    @workflow.run
    async def run(self, masraf: Masraf) -> str:
        bekleme_suresi = timedelta(seconds=masraf.onay_suresi_sn)
        try:
            # Bir karar gelene kadar ya da süre dolana kadar bekle (dayanıklı bir bekleme)
            await workflow.wait_condition(lambda: self.karar is not None, timeout=bekleme_suresi)
        except asyncio.TimeoutError:
            self.asama = "zaman aşımı"
            return f"Otomatik ret: {bekleme_suresi.total_seconds():.0f} sn içinde karar verilmedi"

        if not self.karar.onaylandi:
            self.asama = "reddedildi"
            return f"Reddedildi ({self.karar.yonetici}): {self.karar.not_}"

        self.asama = "ödeniyor"
        sonuc = await workflow.execute_activity(odeme_yap, masraf, start_to_close_timeout=timedelta(seconds=10))
        self.asama = "tamamlandı"
        return f"Onaylandı ({self.karar.yonetici}). {sonuc}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[MasrafOnayi], activities=[odeme_yap]):
        # 1) Yönetici onaylıyor
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Selin", "İzmir fuarı konaklama", 4800.0),
            id="masraf-101", task_queue=KUYRUK,
        )
        print(f"masraf-101 durumu: {await tutamac.query(MasrafOnayi.durum)}")
        await tutamac.signal(MasrafOnayi.karar_ver, Karar(True, "Burak Bey"))
        print(f"masraf-101 sonucu: {await tutamac.result()}")
        print(f"masraf-101 durumu: {await tutamac.query(MasrafOnayi.durum)}\n")

        # 2) Yönetici reddediyor
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Okan", "Yeni koltuk", 15000.0),
            id="masraf-102", task_queue=KUYRUK,
        )
        await tutamac.signal(MasrafOnayi.karar_ver, Karar(False, "Burak Bey", "Bütçe bu çeyrek dolu"))
        print(f"masraf-102 sonucu: {await tutamac.result()}\n")

        # 3) Kimse karar vermiyor (örnek hızlı bitsin diye onay süresi 3 sn)
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Ece", "Kitap", 350.0, onay_suresi_sn=3),
            id="masraf-103", task_queue=KUYRUK,
        )
        print(f"masraf-103 sonucu: {await tutamac.result()}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
masraf-101 durumu: onay bekleniyor
masraf-101 sonucu: Onaylandı (Burak Bey). Selin hesabına 4800.0 TL ödendi
masraf-101 durumu: tamamlandı

masraf-102 sonucu: Reddedildi (Burak Bey): Bütçe bu çeyrek dolu

masraf-103 sonucu: Otomatik ret: 3 sn içinde karar verilmedi
```

Workflow sınıfında üç yeni şey var:

**`@workflow.signal`** ile işaretlenen `karar_ver`, bir **sinyal işleyicisi**. Sinyal, workflow'a dışarıdan gönderilen **tek yönlü** bir mesajdır: Gönderen, mesajın workflow'a ulaştığından emin olur (sinyal olay geçmişine kaydedilir), ama bir cevap almaz. İşleyici burada yalnızca kararı bir özelliğe yazıyor. Workflow sınıflarının `__init__` metodunda hazırlanan özellikler (`self.karar`, `self.asama`), workflow'un durumunu tutmanın doğal yoludur; yeniden oynatma sırasında da aynı değerleri alırlar.

**`@workflow.query`** ile işaretlenen `durum`, bir **sorgu işleyicisi**. Sorgu, workflow'un durumunu **okumak** içindir: Workflow'u değiştirmez, olay geçmişine kaydedilmez. Bu yüzden sorgu işleyicileri `async` olmayan, sıradan metotlardır ve içlerinde activity çağrılamaz, beklenemez. Çıktıda görüldüğü gibi, tamamlanmış bir workflow da sorgulanabilir: Worker, workflow'u geçmişinden yeniden oynatarak son durumunu hesaplar.

**`workflow.wait_condition(koşul, timeout=...)`**, verilen fonksiyon `True` döndürene kadar workflow'u bekletir. Koşul, her sinyal ya da başka bir olaydan sonra yeniden değerlendirilir. `timeout` verilirse ve süre koşul sağlanmadan dolarsa `asyncio.TimeoutError` fırlatılır. Bu tek satır, "bir karar gelene kadar ya da üç gün dolana kadar bekle" kuralını tam olarak ifade ediyor; arkasında yine dayanıklı bir zamanlayıcı var.

Client tarafında, 22. bölümde tanıdığımız tutamaç kullanılıyor: `tutamac.signal(MasrafOnayi.karar_ver, Karar(...))` sinyal gönderir, `tutamac.query(MasrafOnayi.durum)` sorgular. Tutamaç elinizde değilse workflow kimliğiyle alırsınız: Örneğin bir web uygulamasında yöneticinin "Onayla" düğmesi, `client.get_workflow_handle("masraf-101").signal(...)` çağıran bir isteğe bağlanabilir.

Üç senaryo da beklendiği gibi bitti. Üçüncüsünde onay süresini üç saniyeye indirdik; kimse karar vermediği için `wait_condition` zaman aşımına uğradı ve talep otomatik reddedildi.

> **Neden `timedelta` değil de saniye?** Onay süresini `Masraf` dataclass'ına `onay_suresi_sn` adında bir sayı olarak koyduk. İlk denememde süreyi doğrudan bir `timedelta` nesnesi olarak göndermiştim ve başlatıcı `TypeError: Object of type timedelta is not JSON serializable` hatası verdi: Varsayılan veri dönüştürücü (22. bölüm) `timedelta`'yı tanımıyor. Süreleri saniye cinsinden bir sayı olarak taşımak en basit çözüm.

### LangGraph'taki `interrupt` ile karşılaştırma

Bu akış 17. bölümdeki insan onayına çok benziyor. Farklar öğretici:

- LangGraph'ta graf `interrupt` ile **durur** ve çalışması biter; birinin onu `Command(resume=...)` ile yeniden başlatması gerekir. Temporal'da workflow **beklemeye devam eder**; sinyal geldiğinde kendiliğinden ilerler.
- "Üç gün içinde karar gelmezse otomatik reddet" kuralı LangGraph'ta grafın dışında, ayrı bir zamanlayıcı sistemiyle yazılmalıdır. Temporal'da bu, `wait_condition`'ın `timeout` parametresidir.
- LangGraph'ta durumu okumak için checkpointer'dan `get_state` kullanılır; Temporal'da workflow'un kendisi bir sorgu işleyicisiyle cevap verir.

## 24.3 Güncellemeler: Değiştir ve cevap al

Sinyal tek yönlüdür; gönderen, mesajın işlenip işlenmediğini ya da ne sonuç doğurduğunu öğrenemez. Sorgu ise yalnızca okur. Bazen ikisinin birleşimine ihtiyaç vardır: Bir alışveriş sepetine ürün eklemek ve yeni toplamı hemen görmek; eklenemiyorsa nedenini öğrenmek. Bunun için **güncellemeler** (updates) kullanılır:

**Dosya:** `kod/bolum24/sepet_guncelleme.py`

```python
import asyncio
from dataclasses import dataclass, field

from temporalio import workflow
from temporalio.client import Client, WorkflowUpdateFailedError
from temporalio.exceptions import ApplicationError
from temporalio.worker import Worker

KUYRUK = "sepet-kuyrugu"
FIYATLAR = {"kahve": 180.0, "fincan": 95.0, "değirmen": 1250.0}


@dataclass
class SepetDurumu:
    urunler: list[str] = field(default_factory=list)
    toplam: float = 0.0


@workflow.defn
class AlisverisSepeti:
    def __init__(self) -> None:
        self.sepet = SepetDurumu()
        self.odendi = False

    @workflow.update
    async def urun_ekle(self, urun: str) -> float:          # iki yönlü: değiştirir ve cevap döner
        self.sepet.urunler.append(urun)
        self.sepet.toplam += FIYATLAR[urun]
        return self.sepet.toplam

    @urun_ekle.validator
    def urun_ekle_dogrula(self, urun: str) -> None:          # güncelleme kabul edilmeden önce çalışır
        if self.odendi:
            raise ApplicationError("Sepet ödendi, artık ürün eklenemez")
        if urun not in FIYATLAR:
            raise ApplicationError(f"'{urun}' katalogda yok")

    @workflow.query
    def icerik(self) -> SepetDurumu:
        return self.sepet

    @workflow.signal
    def ode(self) -> None:
        self.odendi = True

    @workflow.run
    async def run(self, musteri: str) -> str:
        await workflow.wait_condition(lambda: self.odendi)
        await workflow.wait_condition(workflow.all_handlers_finished)   # yarım kalan işleyici olmasın
        return f"{musteri}: {len(self.sepet.urunler)} ürün, {self.sepet.toplam} TL ödendi"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[AlisverisSepeti]):
        sepet = await client.start_workflow(AlisverisSepeti.run, "Mert", id="sepet-mert", task_queue=KUYRUK)

        for urun in ("kahve", "fincan", "çaydanlık", "fincan"):
            try:
                toplam = await sepet.execute_update(AlisverisSepeti.urun_ekle, urun)
                print(f"+ {urun:<10} -> toplam {toplam} TL")
            except WorkflowUpdateFailedError as hata:
                print(f"x {urun:<10} -> reddedildi: {hata.cause}")

        print(f"Sepet: {await sepet.query(AlisverisSepeti.icerik)}")
        await sepet.signal(AlisverisSepeti.ode)
        print(await sepet.result())


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
+ kahve      -> toplam 180.0 TL
+ fincan     -> toplam 275.0 TL
x çaydanlık  -> reddedildi: 'çaydanlık' katalogda yok
+ fincan     -> toplam 370.0 TL
Sepet: SepetDurumu(urunler=['kahve', 'fincan', 'fincan'], toplam=370.0)
Mert: 3 ürün, 370.0 TL ödendi
```

- **`@workflow.update`** ile işaretlenen `urun_ekle`, workflow'un durumunu değiştirir **ve** bir değer döndürür. Client tarafında `execute_update`, güncelleme işlenene kadar bekler ve dönen değeri verir. Güncelleme işleyicileri `async` olabilir, yani içlerinde activity çağırabilir ve bekleyebilirler.
- **`@urun_ekle.validator`** ile işaretlenen doğrulayıcı, güncelleme **kabul edilmeden önce** çalışır. Bir istisna fırlatırsa güncelleme reddedilir ve **olay geçmişine hiç yazılmaz**; client `WorkflowUpdateFailedError` alır. Katalogda olmayan "çaydanlık" böyle reddedildi. Doğrulayıcılar durumu değiştirmemeli, yalnızca kontrol etmelidir.
- `run` metodu, ödeme sinyali gelene kadar bekliyor. Sonra **`workflow.all_handlers_finished`** koşulunu bekliyor: Workflow biterken hâlâ çalışan bir güncelleme ya da sinyal işleyicisi varsa, onların yarıda kesilmemesini sağlar. İşleyicileri `async` olan ve içinde activity çağıran workflow'larda bu satırı eklemeyi alışkanlık hâline getirin.

### Hangisi ne zaman?

| | Sinyal | Sorgu | Güncelleme |
|---|---|---|---|
| Workflow'u değiştirir mi? | Evet | Hayır | Evet |
| Gönderene cevap döner mi? | Hayır | Evet | Evet |
| Olay geçmişine yazılır mı? | Evet | Hayır | Evet (kabul edilirse) |
| Reddedilebilir mi? | Hayır | — | Evet, doğrulayıcı ile |
| İşleyici `async` olabilir mi? | Evet | Hayır | Evet |
| Örnek | "Onaylandı", "iptal et", yeni veri geldi | "Şu an hangi aşamada?" | "Ürünü ekle ve toplamı söyle" |

Kısa bir kural: Cevaba ihtiyacınız yoksa sinyal, yalnızca okuyorsanız sorgu, değiştirip sonucunu öğrenmeniz gerekiyorsa güncelleme.

> **Sinyalle başlatmak:** "Workflow çalışmıyorsa başlat, çalışıyorsa ona sinyal gönder" ihtiyacı çok yaygındır (örneğin bir kullanıcının ilk mesajı onun sohbet workflow'unu başlatır, sonrakiler sinyal olarak gider). Bunun için `start_workflow`'un `start_signal` ve `start_signal_args` parametreleri kullanılır; işlem tek adımda ve güvenle yapılır.

## 24.4 İptal ve sonlandırma

Bir workflow'u dışarıdan durdurmanın iki yolu vardır:

- **Sonlandırma** (`tutamac.terminate(...)`): Workflow'u anında, kodu hiç çalıştırmadan durdurur. 22. bölümde takılı kalan workflow'u böyle durdurmuştuk. Workflow'a temizlik yapma fırsatı vermez; acil durumlar içindir.
- **İptal** (`tutamac.cancel()`): Workflow'a bir iptal isteği gönderir. İstek, workflow'un o an beklediği yerde (bir zamanlayıcı, bir activity, bir koşul) `asyncio.CancelledError` olarak ortaya çıkar. Workflow bunu yakalayıp temizlik yapabilir:

**Dosya:** `kod/bolum24/iptal.py`

```python
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client, WorkflowFailureError
from temporalio.worker import Worker


@activity.defn
async def oda_ayir(otel: str) -> str:
    print(f"  {otel}: oda ayrıldı")
    return f"REZ-{otel[:3].upper()}"


@activity.defn
async def ayirmayi_birak(rezervasyon: str) -> None:
    print(f"  {rezervasyon}: ayırma bırakıldı (temizlik)")


@workflow.defn
class Rezervasyon:
    @workflow.run
    async def run(self, otel: str) -> str:
        rez = await workflow.execute_activity(oda_ayir, otel, start_to_close_timeout=timedelta(seconds=10))
        try:
            await asyncio.sleep(timedelta(hours=24).total_seconds())   # müşterinin ödeme yapmasını bekle
            return f"{rez} kesinleşti"
        except asyncio.CancelledError:
            # İptal geldi: yarım kalan işi temizle, sonra iptali kabul et
            await workflow.execute_activity(ayirmayi_birak, rez, start_to_close_timeout=timedelta(seconds=10))
            raise


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="rez-kuyrugu", workflows=[Rezervasyon],
                      activities=[oda_ayir, ayirmayi_birak]):
        tutamac = await client.start_workflow(Rezervasyon.run, "Kapadokya Taş Otel",
                                              id="rez-kapadokya", task_queue="rez-kuyrugu")
        await asyncio.sleep(1)
        print("Müşteri vazgeçti, workflow iptal ediliyor...")
        await tutamac.cancel()
        try:
            await tutamac.result()
        except WorkflowFailureError as hata:
            print(f"Sonuç: {type(hata.cause).__name__}")
        print(f"Durum: {(await tutamac.describe()).status.name}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
  Kapadokya Taş Otel: oda ayrıldı
Müşteri vazgeçti, workflow iptal ediliyor...
  REZ-KAP: ayırma bırakıldı (temizlik)
Sonuç: CancelledError
Durum: CANCELED
```

Workflow odayı ayırdı ve müşterinin ödemesini beklemek için 24 saatlik bir uykuya daldı. İptal isteği uykuyu `CancelledError` ile kesti; workflow `except` bloğunda ayırmayı bırakan bir activity çalıştırdı ve hatayı yeniden fırlattı. Böylece workflow `CANCELED` durumunda bitti; başlatıcı `WorkflowFailureError` aldı ve nedeni `CancelledError`'dı.

`CancelledError`'ı yakalayıp yeniden fırlatmak, 10. bölümde asyncio'da öğrendiğimiz kuralın aynısıdır: İptali yutmayın, yalnızca temizlik için yakalayın. Yeniden fırlatmazsanız workflow iptal edilmemiş gibi devam eder.

Bu desen, bir sonraki bölümde göreceğimiz **saga** deseninin küçük bir örneği: Yapılmış işleri, bir şeyler ters gittiğinde **telafi edici** işlerle geri almak.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `TypeError: Object of type timedelta is not JSON serializable` | Workflow'a ya da activity'ye `timedelta` gibi dönüştürücünün tanımadığı bir nesne verildi | Süreleri saniye olarak taşıyın; dataclass'lara temel tipler koyun |
| Sorgu işleyicisinde hata: activity çağrılamıyor ya da `await` kullanılamıyor | Sorgular salt okunur ve senkrondur | Durumu sinyal ya da güncellemeyle değiştirin; sorgu yalnızca okusun |
| Workflow sinyalle değişen bir değeri hiç görmüyor | Değer `run` içinde yerel değişkende tutuluyor | Durumu `self.xxx` özelliklerinde tutun; `__init__`'te hazırlayın |
| Güncelleme reddedildiğinde workflow'un durumu yarı değişmiş | Kontrol, güncelleme işleyicisinin içinde ve değişiklikten sonra yapılmış | Kontrolleri doğrulayıcıya (`@x.validator`) taşıyın |
| Workflow biterken bir işleyicinin activity'si yarıda kaldı | `run` metodu işleyicilerin bitmesini beklemeden döndü | `await workflow.wait_condition(workflow.all_handlers_finished)` |
| İptal edilen workflow çalışmaya devam ediyor | `CancelledError` yakalandı ama yeniden fırlatılmadı | Temizlikten sonra `raise` |
| Workflow'da `time.sleep` kullanıldı | Engelleyici uyku; dayanıklı değil, kum havuzu da izin vermez | `await asyncio.sleep(...)` |

## Özet

- Workflow içindeki `asyncio.sleep`, sunucuda saklanan **dayanıklı bir zamanlayıcıdır**: Günler sürebilir, worker'lar ve sunucu yeniden başlasa bile doğru zamanda biter; uyuyan workflow kaynak tüketmez.
- **Sinyal** workflow'a tek yönlü mesaj gönderir; **sorgu** durumunu değiştirmeden okur; **güncelleme** durumu değiştirip cevap döndürür ve bir **doğrulayıcı** ile reddedilebilir.
- `workflow.wait_condition(koşul, timeout=...)` bir koşulu zaman sınırıyla bekler; insan onayı gibi akışlar ve "süre dolarsa varsayılanı uygula" kuralları bununla tek satırda yazılır.
- Workflow'un durumu sınıf özelliklerinde tutulur; işleyiciler bu özellikleri değiştirir. `workflow.all_handlers_finished` işleyicilerin yarıda kalmamasını sağlar.
- `cancel` workflow'a temizlik fırsatı verir (`CancelledError` yakalanır, temizlik yapılır, yeniden fırlatılır); `terminate` anında durdurur.

## Alıştırmalar

1. **İki aşamalı onay.** Masraf onay akışını, 10.000 TL'nin üzerindeki talepler için hem yöneticinin hem de finans müdürünün onayını gerektirecek şekilde değiştirin. Her onaylayıcı aynı sinyali kendi adıyla göndersin; workflow iki farklı kişiden onay gelene kadar beklesin. Sorgu, hangi onayların geldiğini ve hangilerinin beklendiğini göstersin.
2. **Sepetten çıkarma.** Alışveriş sepetine bir `urun_cikar` güncellemesi ekleyin. Sepette olmayan bir ürünü çıkarmaya çalışmak doğrulayıcıda reddedilsin. Sepet 10 dakika boyunca hiç güncellenmezse (her güncellemede sıfırlanan bir süre), workflow sepeti "terk edildi" olarak bitirsin. (İpucu: `wait_condition`'ı bir döngü içinde, her seferinde son güncelleme zamanını kontrol ederek kullanabilirsiniz; örnekte süreyi birkaç saniyeye indirin.)
3. **İlerleme sorgusu.** 23. bölümdeki `belgeleri_isle` benzeri, birkaç activity'yi sırayla çalıştıran bir workflow yazın ve `ilerleme` adında, "3/10 belge işlendi" gibi bir metin döndüren bir sorgu ekleyin. Başlatıcı, workflow çalışırken her yarım saniyede bir sorgulayıp ilerlemeyi ekrana yazsın.
4. **Sinyalle başlatma.** Bir müşteri destek sohbeti için, her mesajı bir sinyal olarak alan ve mesajları bir listede biriktiren bir workflow yazın. Başlatıcı, aynı müşteri kimliğiyle `start_signal` kullanarak üç mesaj göndersin: İlk mesaj workflow'u başlatsın, sonrakiler çalışan workflow'a ulaşsın. Son durumda listede üç mesaj olduğunu sorguyla doğrulayın.

Çözümler: `kod/cozumler/bolum24.py`
