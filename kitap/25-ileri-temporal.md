# Bölüm 25: İleri Temporal

Temel yapı taşlarını öğrendiniz: workflow'lar, activity'ler, yeniden denemeler, mesajlar ve zamanlayıcılar. Bu bölüm, bu yapı taşlarıyla büyük ve uzun ömürlü sistemler kurarken karşılaşacağınız desenleri anlatıyor:

- **Alt workflow'lar** (child workflows): büyük işleri bağımsız parçalara bölmek
- **Saga deseni**: birden fazla adımdan oluşan bir işi, bir adım başarısız olduğunda tutarlı biçimde geri almak
- **Continue-as-new**: sonsuza kadar çalışan workflow'ların geçmişini sınırlı tutmak
- **Sürümleme** (versioning): çalışan workflow'lar varken kodu güvenle değiştirmek
- **Zamanlamalar** (schedules): workflow'ları düzenli aralıklarla çalıştırmak

## 25.1 Alt workflow'lar

Bir workflow, activity çalıştırdığı gibi başka bir workflow da başlatabilir. Başlatılan workflow'a **alt workflow** (child workflow), başlatana **ana workflow** (parent workflow) denir:

**Dosya:** `kod/bolum25/alt_is_akislari.py`

```python
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "rapor-kuyrugu"


@dataclass
class Bolge:
    ad: str
    magazalar: list[str]


@activity.defn
async def satis_getir(magaza: str) -> float:
    await asyncio.sleep(0.5)
    return float(len(magaza) * 1000)          # sahte satış verisi


@workflow.defn
class BolgeRaporu:
    """Alt workflow: bir bölgenin bütün mağazalarının satışlarını toplar."""

    @workflow.run
    async def run(self, bolge: Bolge) -> str:
        satislar = await asyncio.gather(*[
            workflow.execute_activity(satis_getir, m, start_to_close_timeout=timedelta(seconds=10))
            for m in bolge.magazalar
        ])
        toplam = f"{sum(satislar):,.0f}".replace(",", ".")          # Türkçe binlik ayracı
        return f"{bolge.ad}: {len(satislar)} mağaza, toplam {toplam} TL"


@workflow.defn
class GenelRapor:
    """Ana workflow: her bölge için bir alt workflow başlatır ve sonuçları birleştirir."""

    @workflow.run
    async def run(self, bolgeler: list[Bolge]) -> list[str]:
        ana_kimlik = workflow.info().workflow_id
        return list(await asyncio.gather(*[
            workflow.execute_child_workflow(BolgeRaporu.run, b, id=f"{ana_kimlik}-{b.ad.lower()}")
            for b in bolgeler
        ]))


async def main():
    client = await Client.connect("localhost:7233")
    bolgeler = [
        Bolge("Ege", ["İzmir Alsancak", "Manisa", "Aydın Merkez"]),
        Bolge("Marmara", ["Kadıköy", "Bursa Nilüfer"]),
        Bolge("Akdeniz", ["Antalya Lara", "Mersin", "Adana", "Hatay"]),
    ]
    async with Worker(client, task_queue=KUYRUK, workflows=[GenelRapor, BolgeRaporu], activities=[satis_getir]):
        for satir in await client.execute_workflow(GenelRapor.run, bolgeler, id="rapor-2026-12", task_queue=KUYRUK):
            print(satir)
        ana = client.get_workflow_handle("rapor-2026-12")
        ana_olay = len([o async for o in ana.fetch_history_events()])
        alt_olay = len([o async for o in client.get_workflow_handle("rapor-2026-12-akdeniz").fetch_history_events()])
        print(f"\nAna workflow'un geçmişi: {ana_olay} olay; 'rapor-2026-12-akdeniz' alt workflow'unun: {alt_olay} olay")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Ege: 3 mağaza, toplam 32.000 TL
Marmara: 2 mağaza, toplam 20.000 TL
Akdeniz: 4 mağaza, toplam 28.000 TL

Ana workflow'un geçmişi: 20 olay; 'rapor-2026-12-akdeniz' alt workflow'unun: 20 olay
```

`workflow.execute_child_workflow`, `execute_activity`'nin workflow karşılığıdır: Alt workflow'u başlatır ve sonucunu bekler. Üç bölge için üç alt workflow `asyncio.gather` ile paralel başladı; her biri de kendi mağazaları için paralel activity'ler çalıştırdı. Alt workflow'ların kimliklerini ana workflow'un kimliğinden türettik (`rapor-2026-12-akdeniz`); böylece web arayüzünde ve kodda kolayca bulunurlar.

Peki aynı işi doğrudan activity'lerle yapmak varken neden alt workflow? Bir alt workflow tam teşekküllü bir workflow'dur ve bu üç fayda sağlar:

- **Ayrı olay geçmişi.** Her workflow'un olay geçmişinin bir üst sınırı vardır (Temporal, geçmiş 51.200 olayı ya da 50 MB'ı aştığında workflow'u sonlandırır; 10.240 olaydan ya da 10 MB'tan itibaren uyarmaya başlar). On bin mağazalı bir raporu tek bir workflow'da yapmaya çalışmak bu sınıra dayanır. Alt workflow'lara bölündüğünde her biri kendi geçmişini taşır; ana workflow'un geçmişinde her alt workflow için yalnızca birkaç olay bulunur. Çıktıda ana workflow'un 23 olayı, Akdeniz alt workflow'unun 20 olayı olduğunu görüyorsunuz.
- **Bağımsız yaşam döngüsü ve yeniden kullanım.** `BolgeRaporu` tek başına da başlatılabilir, sorgulanabilir, iptal edilebilir. Başka ana workflow'lar da onu kullanabilir.
- **Farklı worker'lar.** `execute_child_workflow`'a `task_queue` verirseniz, alt workflow başka bir görev kuyruğunu dinleyen, başka bir ekibin işlettiği worker'larda çalışabilir.

Ana workflow kapanırsa alt workflow'lara ne olacağını `parent_close_policy` parametresi belirler: varsayılan `TERMINATE` (sonlandır), `REQUEST_CANCEL` (iptal isteği gönder) ya da `ABANDON` (kendi hâline bırak, çalışmaya devam etsin).

> **Ne zaman alt workflow, ne zaman activity?** Varsayılan olarak activity kullanın; alt workflow ek bir yük getirir. Bir parça kendi başına uzun süren, kendi zamanlayıcıları ya da mesajları olan, çok sayıda adım içeren ya da başka yerlerde de kullanılacak bir süreçse alt workflow'a dönüştürün.

## 25.2 Saga: Tutarlı biçimde geri almak

Bir seyahat planı düşünün: uçak bileti, otel ve araç kiralama, üç ayrı şirketin üç ayrı sistemi. Uçak ve otel ayrıldıktan sonra araç kiralama başarısız olursa ne yapmalı? Müşteri arabasız bir seyahat istemiyor; uçak ve otel rezervasyonları iptal edilmeli. Ama bu üç sistem tek bir veritabanı işlemiyle (transaction) geri alınamaz; her birinin kendi "iptal et" işlemi vardır.

**Saga** deseni bunun çözümüdür: Her adım için bir **telafi edici** (compensating) adım tanımlarsınız. Bir adım başarısız olduğunda, o ana kadar başarıyla yapılmış adımların telafileri **ters sırayla** çalıştırılır:

**Dosya:** `kod/bolum25/saga.py`

```python
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

KUYRUK = "seyahat-kuyrugu"


@dataclass
class Seyahat:
    yolcu: str
    sehir: str
    arac_istiyor: bool


# --- Rezervasyon activity'leri ve telafi edici karşılıkları ---
@activity.defn
async def ucak_ayir(s: Seyahat) -> str:
    print(f"  + uçak ayrıldı ({s.sehir})")
    return "UCAK-77"


@activity.defn
async def ucak_iptal(kod: str) -> None:
    print(f"  - uçak iptal edildi ({kod})")


@activity.defn
async def otel_ayir(s: Seyahat) -> str:
    print(f"  + otel ayrıldı ({s.sehir})")
    return "OTEL-12"


@activity.defn
async def otel_iptal(kod: str) -> None:
    print(f"  - otel iptal edildi ({kod})")


@activity.defn
async def arac_kirala(s: Seyahat) -> str:
    raise ApplicationError(f"{s.sehir} için uygun araç yok", non_retryable=True)


@workflow.defn
class SeyahatPlani:
    @workflow.run
    async def run(self, s: Seyahat) -> str:
        secenekler = {"start_to_close_timeout": timedelta(seconds=10),
                      "retry_policy": RetryPolicy(maximum_attempts=3)}
        telafiler = []              # yapılan her işin geri alınma adımı, yapılış sırasıyla
        try:
            ucak = await workflow.execute_activity(ucak_ayir, s, **secenekler)
            telafiler.append((ucak_iptal, ucak))
            otel = await workflow.execute_activity(otel_ayir, s, **secenekler)
            telafiler.append((otel_iptal, otel))
            if s.arac_istiyor:
                await workflow.execute_activity(arac_kirala, s, **secenekler)
            return f"{s.yolcu} için seyahat hazır"
        except ActivityError as hata:
            workflow.logger.warning("Seyahat planı başarısız, telafi ediliyor: %s", hata.cause)
            for telafi, kod in reversed(telafiler):     # ters sırayla geri al
                await workflow.execute_activity(telafi, kod, **secenekler)
            return f"{s.yolcu} için seyahat iptal edildi: {hata.cause}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[SeyahatPlani],
                      activities=[ucak_ayir, ucak_iptal, otel_ayir, otel_iptal, arac_kirala]):
        for s in (Seyahat("Aylin", "Van", arac_istiyor=False), Seyahat("Kerem", "Kars", arac_istiyor=True)):
            print(f"{s.yolcu}:")
            print(f"  => {await client.execute_workflow(SeyahatPlani.run, s, id=f'seyahat-{s.yolcu}', task_queue=KUYRUK)}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Aylin:
  + uçak ayrıldı (Van)
  + otel ayrıldı (Van)
  => Aylin için seyahat hazır
Kerem:
  + uçak ayrıldı (Kars)
  + otel ayrıldı (Kars)
  - otel iptal edildi (OTEL-12)
  - uçak iptal edildi (UCAK-77)
  => Kerem için seyahat iptal edildi: Kars için uygun araç yok
```

Kod son derece okunaklı: Her başarılı adımdan sonra onun telafisi bir listeye ekleniyor; bir `ActivityError` yakalanırsa liste ters çevrilip telafiler sırayla çalıştırılıyor. Kerem'in seyahatinde araç kiralama başarısız olunca önce otel, sonra uçak iptal edildi.

Bu desenin Temporal'da bu kadar sade olmasının sebebi dayanıklı yürütme. Sıradan bir programda telafilerin ortasında süreç çökerse otel iptal edilmiş ama uçak iptal edilmemiş kalabilirdi; bunu önlemek için telafilerin durumu da ayrıca kaydedilmeliydi. Temporal'da `telafiler` listesi workflow'un durumunun bir parçasıdır: Çöküşten sonra workflow yeniden oynatıldığında liste aynı biçimde yeniden oluşur ve telafiler kaldığı yerden devam eder. Telafi activity'leri de yeniden denenir; bu yüzden onlar da eşgüdümlü olmalıdır (zaten iptal edilmiş bir rezervasyonu iptal etmek hata vermemeli).

24\. bölümdeki iptal örneği de aslında küçük bir sagaydı: İptal isteği gelince ayrılan oda serbest bırakılıyordu. Gerçek sistemlerde ikisini birleştirirsiniz: `except` bloğu hem `ActivityError`'ı hem `asyncio.CancelledError`'ı yakalar ve aynı telafileri çalıştırır.

## 25.3 Continue-as-new: Sonsuz workflow'lar

Bazı workflow'lar hiç bitmez: Bir kullanıcının sohbet oturumu, bir cihazın durumunu izleyen bir süreç, her gün bir şey yapan bir abonelik. Ama her workflow'un olay geçmişi bir üst sınıra sahiptir ve yeniden oynatma süresi geçmiş uzadıkça artar. Çözüm, workflow'un belirli aralıklarla kendini **yeni bir çalıştırma olarak yeniden başlatmasıdır**. Buna **continue-as-new** ("yeni olarak devam et") denir:

**Dosya:** `kod/bolum25/yeniden_baslat.py`

```python
import asyncio
from dataclasses import dataclass, field

from temporalio import workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "oturum-kuyrugu"
TUR_BASINA_MESAJ = 3          # gerçekte binlerce; örnek kısa olsun diye 3


@dataclass
class OturumDurumu:
    kullanici: str
    toplam_mesaj: int = 0
    ozet: str = ""            # önceki turlardan taşınan özet bilgi
    tur: int = 1
    bekleyen: list[str] = field(default_factory=list)


@workflow.defn
class SohbetOturumu:
    def __init__(self) -> None:
        self.gelen: list[str] = []
        self.kapat = False

    @workflow.signal
    def mesaj(self, metin: str) -> None:
        self.gelen.append(metin)

    @workflow.signal
    def bitir(self) -> None:
        self.kapat = True

    @workflow.run
    async def run(self, durum: OturumDurumu) -> str:
        self.gelen = durum.bekleyen + self.gelen              # önceki turdan devreden mesajlar
        islenen = 0
        while True:
            await workflow.wait_condition(lambda: bool(self.gelen) or self.kapat)
            while self.gelen and islenen < TUR_BASINA_MESAJ:
                metin = self.gelen.pop(0)
                durum.toplam_mesaj += 1
                durum.ozet = metin                            # gerçekte: bir LLM activity'siyle özetleme
                islenen += 1
            if self.kapat and not self.gelen:
                return f"{durum.kullanici}: {durum.toplam_mesaj} mesaj, {durum.tur} tur. Son konu: {durum.ozet}"
            if islenen >= TUR_BASINA_MESAJ:
                await workflow.wait_condition(workflow.all_handlers_finished)
                workflow.logger.info("Tur %d bitti, yeni turla devam ediliyor", durum.tur)
                durum.tur += 1
                durum.bekleyen = self.gelen                   # işlenmemiş mesajları yeni tura taşı
                workflow.continue_as_new(durum)               # geçmişi sıfırla, aynı kimlikle devam et


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[SohbetOturumu]):
        tutamac = await client.start_workflow(SohbetOturumu.run, OturumDurumu("Derya"),
                                              id="oturum-derya", task_queue=KUYRUK)
        for i in range(1, 8):
            await client.get_workflow_handle("oturum-derya").signal(SohbetOturumu.mesaj, f"{i}. mesaj")
            await asyncio.sleep(0.2)
        await client.get_workflow_handle("oturum-derya").signal(SohbetOturumu.bitir)
        print(await tutamac.result())            # tutamaç, zincirdeki son çalıştırmanın sonucunu bekler

        await asyncio.sleep(1)                   # görünürlük (listeleme) kayıtları biraz gecikebilir
        calistirmalar = [w async for w in client.list_workflows('WorkflowId = "oturum-derya"')]
        print(f"'oturum-derya' kimliğiyle {len(calistirmalar)} çalıştırma: "
              f"{sorted(w.status.name for w in calistirmalar)}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Derya: 7 mesaj, 3 tur. Son konu: 7. mesaj
'oturum-derya' kimliğiyle 3 çalıştırma: ['COMPLETED', 'CONTINUED_AS_NEW', 'CONTINUED_AS_NEW']
```

`workflow.continue_as_new(durum)` çağrıldığında mevcut çalıştırma `CONTINUED_AS_NEW` durumuyla kapanır ve **aynı workflow kimliğiyle**, verilen argümanla yeni bir çalıştırma başlar. Yeni çalıştırmanın geçmişi boştur. Dışarıdan bakan biri için hiçbir şey değişmemiştir: Sinyaller aynı kimliğe gönderilmeye devam eder ve zincirdeki o anki çalıştırmaya ulaşır; tutamacın `result()` metodu zincirin sonundaki çalıştırmanın sonucunu bekler. Örnekte yedi mesaj, her biri en fazla üç mesaj işleyen üç çalıştırmaya yayıldı.

Dikkat edilmesi gereken üç nokta:

- **Durumu taşımak.** Yeni çalıştırma eskisinin değişkenlerini görmez; devam etmesi için gereken her şey argüman olarak verilmelidir. Bu yüzden durumu tek bir dataclass'ta (`OturumDurumu`) topladık. Toplam mesaj sayısı, özet ve tur numarası her turda taşındı. Bir sohbet ajanında bu, 16. bölümde gördüğümüz **özetleme** tekniğinin ta kendisidir: Uzun mesaj geçmişinin yerine bir özet taşınır.
- **Yarım kalan mesajlar.** Continue-as-new anında henüz işlenmemiş sinyaller kaybolmamalı. Önce `workflow.all_handlers_finished`'i bekledik, sonra işlenmemiş mesajları (`self.gelen`) da yeni çalıştırmaya taşıdık.
- **Ne zaman?** Örnekte sabit bir sayı kullandık. Gerçek uygulamalarda Temporal'ın kendi önerisine bakabilirsiniz: Geçmiş büyüdüğünde `workflow.info().is_continue_as_new_suggested()` `True` döner.

## 25.4 Sürümleme: Çalışan workflow'lar varken kodu değiştirmek

Temporal'ın gücü workflow'ların günlerce, aylarca yaşayabilmesidir. Bunun bir sonucu var: Kodunuzu değiştirip worker'ı yeniden başlattığınızda, eski kodla başlamış ve hâlâ çalışan workflow'lar **yeni kodla yeniden oynatılır**. Değişiklik eski geçmişle çelişiyorsa sorun çıkar. Bunu bir deneyle görelim. Bir fatura workflow'unun ilk sürümü tutarı hesaplayıp muhasebe onayını bekliyor. İkinci sürümde, tutar hesaplanmadan önce müşterinin vergi numarasının doğrulanması isteniyor:

**Dosya:** `kod/bolum25/surumleme.py`

```python
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.worker import Worker

KUYRUK = "fatura-kuyrugu"
SECENEK = {"start_to_close_timeout": timedelta(seconds=10)}


@activity.defn
async def vergi_no_dogrula(musteri: str) -> bool:      # sürüm 2'de eklenen yeni adım
    return True


@activity.defn
async def tutar_hesapla(musteri: str) -> float:
    return 1000.0


@activity.defn
async def fatura_gonder(tutar: float) -> str:
    return f"{tutar:.0f} TL fatura gönderildi"


class OnayBekleyen:
    def __init__(self) -> None:
        self.onaylandi = False

    @workflow.signal
    def onayla(self) -> None:
        self.onaylandi = True


# --- Sürüm 1: worker'da çalışan ilk kod ---
@workflow.defn(name="FaturaAkisi")
class FaturaAkisiV1(OnayBekleyen):
    @workflow.run
    async def run(self, musteri: str) -> str:
        tutar = await workflow.execute_activity(tutar_hesapla, musteri, **SECENEK)
        await workflow.wait_condition(lambda: self.onaylandi)          # muhasebe onayı bekleniyor
        return await workflow.execute_activity(fatura_gonder, tutar, **SECENEK)


# --- Sürüm 2, yanlış yol: yeni adımı doğrudan eklemek ---
@workflow.defn(name="FaturaAkisi")
class FaturaAkisiV2Bozuk(OnayBekleyen):
    @workflow.run
    async def run(self, musteri: str) -> str:
        await workflow.execute_activity(vergi_no_dogrula, musteri, **SECENEK)          # YENİ
        tutar = await workflow.execute_activity(tutar_hesapla, musteri, **SECENEK)
        await workflow.wait_condition(lambda: self.onaylandi)
        return await workflow.execute_activity(fatura_gonder, tutar, **SECENEK) + " (vergi no doğrulandı)"


# --- Sürüm 2, doğru yol: değişikliği bir yamayla işaretlemek ---
@workflow.defn(name="FaturaAkisi")
class FaturaAkisiV2(OnayBekleyen):
    @workflow.run
    async def run(self, musteri: str) -> str:
        ek = ""
        if workflow.patched("vergi-dogrulama"):          # yamadan sonra başlayan çalıştırmalarda True
            await workflow.execute_activity(vergi_no_dogrula, musteri, **SECENEK)
            ek = " (vergi no doğrulandı)"
        tutar = await workflow.execute_activity(tutar_hesapla, musteri, **SECENEK)
        await workflow.wait_condition(lambda: self.onaylandi)
        return await workflow.execute_activity(fatura_gonder, tutar, **SECENEK) + ek


AKTIVITELER = [vergi_no_dogrula, tutar_hesapla, fatura_gonder]


async def baslat(client: Client, kimlik: str) -> None:
    await client.start_workflow("FaturaAkisi", "Ayşe", id=kimlik, task_queue=KUYRUK,
                                id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)  # tekrarlanabilsin


async def sonucu_bekle(client: Client, kimlik: str, sure: float = 4) -> str:
    tutamac = client.get_workflow_handle(kimlik)
    try:
        return await asyncio.wait_for(tutamac.result(), timeout=sure)
    except TimeoutError:
        son_hata = "?"
        async for olay in tutamac.fetch_history_events():
            if olay.HasField("workflow_task_failed_event_attributes"):
                son_hata = olay.workflow_task_failed_event_attributes.failure.message
        return f"TAKILDI -> {son_hata[:70]}..."


async def main():
    client = await Client.connect("localhost:7233")

    print("1) Sürüm 1 çalışıyor; iki fatura başlatılıyor, ikisi de onay bekliyor.")
    async with Worker(client, task_queue=KUYRUK, workflows=[FaturaAkisiV1], activities=AKTIVITELER):
        await baslat(client, "fatura-eski-1")
        await baslat(client, "fatura-eski-2")
        await asyncio.sleep(1)

    print("2) Worker, yeni adımı doğrudan ekleyen sürüm 2 ile yeniden başlatıldı.")
    async with Worker(client, task_queue=KUYRUK, workflows=[FaturaAkisiV2Bozuk], activities=AKTIVITELER):
        await client.get_workflow_handle("fatura-eski-1").signal("onayla")
        print(f"   fatura-eski-1: {await sonucu_bekle(client, 'fatura-eski-1')}")

    print("3) Worker, yamalı sürüm 2 ile yeniden başlatıldı.")
    async with Worker(client, task_queue=KUYRUK, workflows=[FaturaAkisiV2], activities=AKTIVITELER):
        await baslat(client, "fatura-yeni")
        await client.get_workflow_handle("fatura-eski-2").signal("onayla")
        await client.get_workflow_handle("fatura-yeni").signal("onayla")
        for kimlik in ("fatura-eski-2", "fatura-yeni"):
            print(f"   {kimlik}: {await sonucu_bekle(client, kimlik)}")
        # Takılan workflow'un görevi geri çekilmeli olarak yeniden deneniyor; sıradaki denemeyi bekleyelim
        bas = asyncio.get_running_loop().time()
        sonuc = await sonucu_bekle(client, "fatura-eski-1", sure=60)
        print(f"   fatura-eski-1: {sonuc} (yaklaşık {asyncio.get_running_loop().time() - bas:.0f} sn sonra)")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
1) Sürüm 1 çalışıyor; iki fatura başlatılıyor, ikisi de onay bekliyor.
2) Worker, yeni adımı doğrudan ekleyen sürüm 2 ile yeniden başlatıldı.
2026-12-20T01:01:21.737288Z  WARN temporalio_sdk_core::worker::workflow: Failing workflow task run_id=01a290f7-adce-72c4-97c3-637b7a30d84b failure=Failure { failure: Some(Failure { message: "[TMPRL1100] Nondeterminism error: Activity type o …(satır kısaltıldı)
   fatura-eski-1: TAKILDI -> [TMPRL1100] Nondeterminism error: Activity type of scheduled event 'tu...
3) Worker, yamalı sürüm 2 ile yeniden başlatıldı.
   fatura-eski-2: 1000 TL fatura gönderildi
   fatura-yeni: 1000 TL fatura gönderildi (vergi no doğrulandı)
   fatura-eski-1: 1000 TL fatura gönderildi (yaklaşık 6 sn sonra)
```

Üç aşamada neler olduğuna bakalım:

**1. Sürüm 1.** İki fatura başladı, tutarlar hesaplandı ve ikisi de onay beklemeye başladı. Geçmişlerinde "`tutar_hesapla` planlandı ve tamamlandı" yazıyor.

**2. Yanlış güncelleme.** Worker, vergi doğrulamasını doğrudan ekleyen kodla yeniden başladı. `fatura-eski-1`'e onay geldiğinde worker onu yeni kodla yeniden oynattı. Yeni kod ilk olarak `vergi_no_dogrula`'yı istedi; oysa geçmişteki ilk activity `tutar_hesapla`'ydı. Temporal bu çelişkiyi yakaladı: **belirlenimsizlik hatası** (nondeterminism error). Workflow başarısız olmadı, ama takıldı (22. bölümde gördüğümüz davranış). Hata mesajı ne olduğunu açıkça söylüyor: "Planlanmış olayın activity türü ... uyuşmuyor."

**3. Doğru güncelleme.** Worker bu kez değişikliği **`workflow.patched("vergi-dogrulama")`** ile işaretleyen kodla başladı. `patched`, şöyle çalışır:

- Workflow **ilk kez** bu satıra geldiğinde (yani yeni bir çalıştırmada) `True` döndürür ve geçmişe "bu çalıştırma `vergi-dogrulama` yamasıyla çalıştı" diye bir işaret (marker) yazar.
- Yeniden oynatma sırasında geçmişte bu işaret **varsa** `True`, **yoksa** `False` döndürür.

Böylece yamadan önce başlamış `fatura-eski-1` ve `fatura-eski-2` için `False` döndü ve vergi doğrulaması atlandı: Geçmişleriyle uyumlu kaldılar. Yamadan sonra başlayan `fatura-yeni` ise yeni adımı çalıştırdı. En güzeli, ikinci aşamada takılan `fatura-eski-1` de birkaç saniye içinde kendiliğinden toparlandı: Temporal takılan workflow görevini geri çekilmeli olarak yeniden deniyordu ve sıradaki deneme yamalı worker'a düştü.

Bu deneyi hazırlarken öğrendiğim ince bir ayrıntıyı da paylaşayım. İlk denememde yeni adımı onay **beklendikten sonra**, yani geçmişin henüz kaydetmediği bir noktaya eklemiştim; o durumda yamasız kod da hata vermeden çalıştı. Temporal yalnızca yeni kodun **geçmişte kayıtlı olanla çeliştiği** yerde hata verir. Ama buna güvenmeyin: Hangi workflow'un geçmişinin nereye kadar ilerlediğini bilemezsiniz. Çalışan workflow'ları etkileyebilecek her değişikliği bir yamayla işaretleyin.

### Bir yamanın yaşam döngüsü

Yamalar zamanla birikir. Eski workflow'ların hepsi bittiğinde yamayı temizleyebilirsiniz:

1. `if workflow.patched("x"): yeni_kod else: eski_kod` — eski ve yeni çalıştırmalar birlikte varken.
2. Yamadan önce başlamış bütün çalıştırmalar bitince: `workflow.deprecate_patch("x")` çağırıp yalnızca yeni kodu bırakın. Bu çağrı, yeni çalıştırmaların geçmişine işaret yazmaya devam eder, ama artık iki dal yoktur.
3. `deprecate_patch` ile başlamış çalıştırmalar da bitince o satırı tamamen silin.

> **Worker sürümleme.** Yamalara alternatif olarak Temporal, worker'ları sürümlerle (deployment version) etiketleyip her workflow'un başladığı sürümün worker'larında bitmesini sağlayan bir **worker sürümleme** (worker versioning) özelliği de sunar (`temporalio.worker.WorkerDeploymentConfig`). Bu yaklaşımda eski ve yeni kod ayrı worker'larda yan yana çalışır, yama yazmanız gerekmez. Büyük ekipler ve sık dağıtım yapan sistemler için değerlendirmeye değer; ayrıntılar için Temporal belgelerine bakın. 26. bölümde ise değişikliklerinizin eski geçmişlerle uyumlu olup olmadığını dağıtımdan **önce** test etmeyi öğreneceğiz.

## 25.5 Zamanlamalar

"Her sabah 07:00'de günün haberlerini özetleyip e-postayla gönder", "her pazartesi haftalık raporu hazırla", "her saat başı stokları kontrol et". Bunlar için workflow'larınızı dışarıdan bir cron aracıyla başlatmak zorunda değilsiniz; Temporal'ın kendi **zamanlamaları** (schedules) vardır:

**Dosya:** `kod/bolum25/zamanlama.py`

```python
import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.client import (Client, Schedule, ScheduleActionStartWorkflow, ScheduleIntervalSpec,
                               ScheduleSpec)
from temporalio.worker import Worker

KUYRUK = "bulten-kuyrugu"
CALISMALAR: list[str] = []


@workflow.defn
class GunlukBulten:
    @workflow.run
    async def run(self, konu: str) -> str:
        # Gerçek uygulamada: haberleri toplayan, bir LLM ile özetleyen ve e-postayla gönderen activity'ler
        return f"'{konu}' bülteni hazırlandı"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[GunlukBulten]):
        zamanlama = await client.create_schedule(
            "yapay-zeka-bulteni",
            Schedule(
                action=ScheduleActionStartWorkflow(GunlukBulten.run, "yapay zekâ", id="bulten", task_queue=KUYRUK),
                spec=ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(seconds=2))]),
                # gerçekte: ScheduleSpec(cron_expressions=["0 7 * * 1-5"])  -> hafta içi her sabah 07:00
            ),
        )
        print("Zamanlama oluşturuldu; 5 saniye bekleniyor...")
        await asyncio.sleep(5)

        aciklama = await zamanlama.describe()
        son = aciklama.info.recent_actions
        print(f"Zamanlamanın başlattığı çalıştırma sayısı: {len(son)}")
        for eylem in son:
            sonuc = await client.get_workflow_handle(eylem.action.workflow_id).result()
            print(f"  {eylem.action.workflow_id.split('-')[0]}-<zaman damgası>: {sonuc}")
        await zamanlama.delete()
        print("Zamanlama silindi.")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Zamanlama oluşturuldu; 5 saniye bekleniyor...
Zamanlamanın başlattığı çalıştırma sayısı: 3
  bulten-<zaman damgası>: 'yapay zekâ' bülteni hazırlandı
  bulten-<zaman damgası>: 'yapay zekâ' bülteni hazırlandı
  bulten-<zaman damgası>: 'yapay zekâ' bülteni hazırlandı
Zamanlama silindi.
```

`create_schedule`, bir kimlik ve bir `Schedule` nesnesi alır: **eylem** (`ScheduleActionStartWorkflow`: hangi workflow, hangi argümanla, hangi kuyrukta) ve **takvim** (`ScheduleSpec`). Örnekte her iki saniyede bir çalışan bir aralık kullandık; gerçek bir uygulamada `cron_expressions=["0 7 * * 1-5"]` ("hafta içi her gün saat 07:00") gibi bir cron ifadesi yazarsınız. Beş saniyelik beklemede iki ya da üç çalıştırma görmeniz, zamanlamanın oluşturulduğu ana göre değişir.

Zamanlamanın başlattığı her workflow, verdiğiniz kimliğe bir zaman damgası eklenerek adlandırılır. Zamanlamalar sunucuda yaşar: Hiçbir worker çalışmasa bile zamanı gelen workflow'lar başlatılır ve worker'lar geri geldiğinde işlenir. Zamanlamayı duraklatabilir (`pause`), elle tetikleyebilir (`trigger`), geçmişe dönük çalıştırabilir (`backfill`) ve aynı anda birden fazla çalıştırma olmasın diye örtüşme politikası (`overlap`) belirleyebilirsiniz. Web arayüzünde de "Schedules" sekmesinden yönetilirler.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Workflow, geçmiş boyutu uyarılarından sonra sonlandırıldı | Tek bir workflow'da çok fazla olay birikti | İşi alt workflow'lara bölün ya da continue-as-new kullanın |
| Telafiler sırasında süreç çöktü, bazı rezervasyonlar açık kaldı (Temporal olmadan) | Telafilerin durumu kaydedilmiyor | Sagayı bir Temporal workflow'u olarak yazın; telafi activity'lerini eşgüdümlü yapın |
| Continue-as-new sonrası sayaçlar sıfırlandı | Durum yeni çalıştırmaya argüman olarak verilmedi | Gerekli her şeyi tek bir dataclass'ta toplayıp `continue_as_new(durum)` ile taşıyın |
| Continue-as-new anında gelen sinyaller kayboldu | İşlenmemiş mesajlar taşınmadı, işleyiciler beklenmedi | `all_handlers_finished`'i bekleyin, bekleyen mesajları argümanla taşıyın |
| `[TMPRL1100] Nondeterminism error: ...` | Çalışan workflow'ların geçmişiyle çelişen bir kod değişikliği | Değişikliği `workflow.patched(...)` ile işaretleyin ya da worker sürümleme kullanın; düzeltilmiş kodu dağıtınca takılan workflow'lar toparlanır |
| Alt workflow'lar ana workflow bitince beklenmedik biçimde sonlandı | Varsayılan `parent_close_policy` `TERMINATE` | Gerekirse `ABANDON` ya da `REQUEST_CANCEL` |

## Özet

- **Alt workflow'lar** büyük işleri kendi geçmişi, yaşam döngüsü ve isteğe bağlı olarak kendi worker'ları olan parçalara böler. Varsayılan olarak activity kullanın; uzun, karmaşık ya da yeniden kullanılacak parçalar için alt workflow'a geçin.
- **Saga** deseninde her adımın bir telafisi vardır; bir adım başarısız olursa yapılmış adımlar ters sırayla telafi edilir. Temporal'ın dayanıklı yürütmesi sayesinde telafiler de yarıda kalmaz.
- **Continue-as-new**, workflow'u aynı kimlikle, boş bir geçmişle yeniden başlatır. Uzun ömürlü workflow'ların geçmişini sınırlı tutar; gerekli durum argüman olarak taşınır.
- Çalışan workflow'lar yeni kodla yeniden oynatılır; geçmişle çelişen değişiklikler belirlenimsizlik hatasına yol açar. Değişiklikleri **`workflow.patched`** ile işaretleyin, eski çalıştırmalar bitince `deprecate_patch` ile temizleyin. Worker sürümleme bir alternatiftir.
- **Zamanlamalar**, workflow'ları cron ifadeleri ya da aralıklarla, sunucu tarafında başlatır.

## Alıştırmalar

1. **Alt workflow ile hata yalıtımı.** `GenelRapor`'daki bölgelerden birinin mağazalarından biri için `satis_getir` kalıcı bir hata fırlatsın (`non_retryable=True`). Ana workflow, başarısız olan alt workflow'u `ChildWorkflowError` olarak yakalasın ve raporu diğer bölgelerle, başarısız bölgeyi "veri alınamadı" diye işaretleyerek tamamlasın. (İpucu: `asyncio.gather(..., return_exceptions=True)`.)
2. **İptale dayanıklı saga.** `SeyahatPlani`'nı, workflow dışarıdan iptal edildiğinde de telafileri çalıştıracak şekilde değiştirin. Araç kiralama activity'sini 5 saniye uyuyacak şekilde yavaşlatın, workflow'u başlatıp 1 saniye sonra iptal edin ve uçak ile otelin iptal edildiğini gösterin. (İpucu: `except (ActivityError, asyncio.CancelledError)`; iptalden sonra telafi activity'lerini çalıştırabilmek için 24. bölümdeki gibi `raise` ile bitirin.)
3. **Özetle taşınan sohbet.** `SohbetOturumu`'ndaki `ozet` alanını, her turun sonunda bir activity ile güncelleyin: Activity, önceki özeti ve bu turun mesajlarını alıp yeni bir özet döndürsün (bir dil modeli kullanabilir ya da basitçe mesajları birleştirip kısaltabilirsiniz). Üç tur sonra özetin bütün turlardan bilgi içerdiğini gösterin.
4. **Yamayı emekliye ayırmak.** `surumleme.py`'ye dördüncü bir aşama ekleyin: Eski faturaların hepsi bittikten sonra worker'ı `workflow.deprecate_patch("vergi-dogrulama")` kullanan ve yalnızca yeni kodu içeren bir sürümle başlatın. Yeni bir fatura başlatıp vergi doğrulamasının çalıştığını gösterin. Ardından worker'ı aynı kodla yeniden başlatın (böylece bellekteki workflow önbelleği boşalır) ve faturayı ancak o zaman onaylayın: Yeniden oynatmanın `deprecate_patch` ile yazılmış işaretle sorunsuz geçtiğini doğrulayın.

Çözümler: `kod/cozumler/bolum25.py`
