# Bölüm 23: Activity'ler, Hatalar ve Yeniden Denemeler

Dış dünya güvenilmezdir. Ağ bağlantıları kopar, servisler bakıma girer, bir API saniyede belirli sayıda isteğe izin verir ve fazlasını reddeder, dil modelleri yoğunluk anlarında "aşırı yüklendim" diye cevap verir. 22. bölümde worker'ın çökmesine karşı Temporal'ın bizi nasıl koruduğunu gördük. Bu bölümde daha sık karşılaşacağınız bir duruma, activity'lerin **başarısız olmasına** odaklanacağız.

Şunları öğreneceksiniz:

- Yeniden deneme politikaları: ne zaman, ne sıklıkla, kaç kez
- Geçici ve kalıcı hatalar; yeniden denenmemesi gereken hatalar
- Activity hatalarını workflow içinde yakalamak ve workflow'u bilerek başarısız kılmak
- Zaman aşımı türleri ve kalp atışları (heartbeat)
- Uzun süren bir activity'yi kaldığı yerden sürdürmek
- Bir dil modelini activity içinde güvenle çağırmak

## 23.1 Yeniden deneme politikaları

Bir activity bir istisna fırlattığında Temporal onu **varsayılan olarak yeniden dener**, hem de sonsuza kadar: ilk denemeden 1 saniye sonra, sonra 2, 4, 8 saniye sonra... bekleme süresi her seferinde ikiye katlanarak, en fazla 100 saniyeye kadar uzar. Bu davranışı bir **yeniden deneme politikasıyla** (retry policy) değiştirebilirsiniz:

**Dosya:** `kod/bolum23/yeniden_deneme.py`

```python
import asyncio
import time
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

BASLANGIC = time.monotonic()


@activity.defn
async def hava_durumu_getir(sehir: str) -> str:
    deneme = activity.info().attempt
    print(f"  {time.monotonic() - BASLANGIC:4.1f} sn: {deneme}. deneme")
    if deneme < 4:                                     # ilk üç denemede servis cevap vermiyor
        raise ConnectionError("hava durumu servisine bağlanılamadı")
    return f"{sehir}: 18°C, parçalı bulutlu"


@workflow.defn
class HavaAkisi:
    @workflow.run
    async def run(self, sehir: str) -> str:
        return await workflow.execute_activity(
            hava_durumu_getir, sehir,
            start_to_close_timeout=timedelta(seconds=5),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=1),     # ilk yeniden denemeden önce bekleme
                backoff_coefficient=2.0,                    # her seferinde beklemeyi ikiye katla
                maximum_interval=timedelta(seconds=10),     # bekleme en fazla bu kadar olsun
                maximum_attempts=5,                         # toplam deneme sayısı (0 = sınırsız)
            ),
        )


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="hava-kuyrugu", workflows=[HavaAkisi], activities=[hava_durumu_getir]):
        sonuc = await client.execute_workflow(HavaAkisi.run, "Trabzon", id="hava-trabzon", task_queue="hava-kuyrugu")
        print(f"Sonuç: {sonuc}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
   0.0 sn: 1. deneme
   1.0 sn: 2. deneme
   3.0 sn: 3. deneme
   7.1 sn: 4. deneme
Sonuç: Trabzon: 18°C, parçalı bulutlu
```

Activity ilk üç denemede `ConnectionError` fırlattı, dördüncüde başarılı oldu. Denemeler arasındaki bekleme 1, 2 ve 4 saniye oldu. Workflow ise bunların hiçbirini fark etmedi: `execute_activity` yalnızca başarılı sonucu döndürdü. Yeniden deneme kodu yazmadık; yalnızca nasıl yapılacağını tarif ettik.

`RetryPolicy`'nin alanları:

| Alan | Anlamı | Varsayılan |
|---|---|---|
| `initial_interval` | İlk yeniden denemeden önceki bekleme | 1 saniye |
| `backoff_coefficient` | Her denemede beklemenin çarpılacağı sayı | 2.0 |
| `maximum_interval` | Beklemenin üst sınırı | `initial_interval`'ın 100 katı |
| `maximum_attempts` | Toplam deneme sayısı (ilk deneme dahil); 0 sınırsız demektir | 0 |
| `non_retryable_error_types` | Yeniden denenmeyecek hata türlerinin adları | boş |

Bekleme süresinin her seferinde katlanarak artmasına **üstel geri çekilme** (exponential backoff) denir. Bir servis aşırı yüklendiği için cevap veremiyorsa, binlerce istemcinin onu her saniye yeniden denemesi durumu daha da kötüleştirir; geri çekilme servise toparlanma fırsatı verir.

> **Not:** Temporal sunucusu yeniden deneme beklemelerini saniye hassasiyetiyle uygular. `initial_interval`'a bir saniyenin altında bir değer verirseniz, bekleme yine de yaklaşık bir saniye olur.

"Sonsuza kadar yeniden dene" varsayılanı ilk bakışta tehlikeli görünebilir, ama Temporal'ın felsefesini yansıtır: Geçici bir sorun yüzünden bir sipariş kaybolmasın; servis bir saat sonra düzelirse iş de bir saat sonra tamamlansın. Yine de pratikte çoğu activity için bir sınır koymak, sonsuza kadar sürecek işleri fark edebilmek açısından iyi bir fikirdir.

## 23.2 Geçici ve kalıcı hatalar

Her hata yeniden denenmeyi hak etmez. İki türü ayırmak gerekir:

- **Geçici hatalar** (transient errors): Bir süre sonra kendiliğinden düzelebilecek sorunlar. Ağ kopması, zaman aşımı, "servis şu an meşgul", hız sınırı aşımı. Bunları yeniden denemek doğrudur.
- **Kalıcı hatalar** (permanent errors): Ne kadar denerseniz deneyin sonucu değişmeyecek sorunlar. Kartın reddedilmesi, geçersiz bir API anahtarı, hatalı biçimlendirilmiş bir istek, var olmayan bir kullanıcı. Bunları yeniden denemek zaman ve para kaybıdır.

Temporal'a bir hatanın kalıcı olduğunu söylemenin yolu, activity içinden `ApplicationError(..., non_retryable=True)` fırlatmaktır:

**Dosya:** `kod/bolum23/hata_turleri.py`

```python
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client, WorkflowFailureError
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker


@dataclass
class Odeme:
    kart_no: str
    tutar: float


@activity.defn
async def odeme_al(odeme: Odeme) -> str:
    deneme = activity.info().attempt
    print(f"  odeme_al: {odeme.kart_no}, {deneme}. deneme")
    if odeme.kart_no.endswith("0000"):
        # Kalıcı hata: Kaç kez denersek deneyelim sonuç değişmez
        raise ApplicationError("Kart reddedildi: yetersiz bakiye", type="KartReddedildi", non_retryable=True)
    if odeme.kart_no.endswith("9999"):
        raise ConnectionError("banka servisi yanıt vermiyor")     # geçici hata, ama hiç düzelmiyor
    return f"ONAY-{odeme.kart_no[-4:]}"


@workflow.defn
class OdemeAkisi:
    @workflow.run
    async def run(self, odeme: Odeme) -> str:
        try:
            return await workflow.execute_activity(
                odeme_al, odeme,
                start_to_close_timeout=timedelta(seconds=5),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )
        except ActivityError as hata:
            neden = hata.cause                              # activity'nin içinde ne olduğu
            tur = neden.type if isinstance(neden, ApplicationError) else type(neden).__name__
            workflow.logger.warning("Ödeme alınamadı: %s", neden)
            if tur == "KartReddedildi":
                return "Sipariş iptal edildi: kart reddedildi"
            # Beklenmeyen bir durum: workflow'u başarısız olarak bitir
            raise ApplicationError(f"Ödeme alınamadı ({tur}): {neden}", non_retryable=True) from hata


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="odeme-kuyrugu", workflows=[OdemeAkisi], activities=[odeme_al]):
        for kart in ("4543-1111", "4543-0000", "4543-9999"):
            print(f"Kart {kart}:")
            try:
                sonuc = await client.execute_workflow(
                    OdemeAkisi.run, Odeme(kart, 300.0), id=f"odeme-{kart}", task_queue="odeme-kuyrugu"
                )
                print(f"  sonuç: {sonuc}")
            except WorkflowFailureError as hata:
                print(f"  WORKFLOW BAŞARISIZ: {hata.cause}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Kart 4543-1111:
  odeme_al: 4543-1111, 1. deneme
  sonuç: ONAY-1111
Kart 4543-0000:
  odeme_al: 4543-0000, 1. deneme
  sonuç: Sipariş iptal edildi: kart reddedildi
Kart 4543-9999:
  odeme_al: 4543-9999, 1. deneme
  odeme_al: 4543-9999, 2. deneme
  odeme_al: 4543-9999, 3. deneme
  WORKFLOW BAŞARISIZ: Ödeme alınamadı (ConnectionError): ConnectionError: banka servisi yanıt vermiyor
```

Üç kart, üç farklı son:

1. **4543-1111** sorunsuz ödendi.
2. **4543-0000** için activity, `non_retryable=True` olan bir `ApplicationError` fırlattı. Temporal yeniden denemedi; hata hemen workflow'a iletildi. Workflow hatayı yakaladı, türüne baktı ve siparişi iptal ederek **başarıyla** bitti. Kartın reddedilmesi bir iş kuralıdır, bir arıza değil; workflow'un bunu ele alıp anlamlı bir sonuç döndürmesi doğru davranıştır.
3. **4543-9999** için activity sıradan bir `ConnectionError` fırlattı. Temporal üç kez denedi (`maximum_attempts=3`), sonra pes edip hatayı workflow'a iletti. Workflow bunun beklenmeyen bir durum olduğuna karar verdi ve kendisi bir `ApplicationError` fırlatarak **başarısız** oldu. Başlatıcı bunu `WorkflowFailureError` olarak aldı.

Koddaki önemli noktalar:

- Activity'nin içindeki hata, workflow'a **`ActivityError`** olarak gelir. Asıl hata, onun `cause` (neden) özelliğindedir. Python'un sıradan istisnaları (`ConnectionError`, `ValueError`...) da sınırı geçerken `ApplicationError`'a dönüştürülür ve `type` alanında orijinal sınıfın adı taşınır; bu yüzden `neden.type` ile her durumda hatanın türünü öğrenebildik.
- `ApplicationError`'a verdiğimiz `type="KartReddedildi"`, hatayı adıyla tanımamızı sağlıyor. Aynı adı yeniden deneme politikasının `non_retryable_error_types` listesine yazarak, bir hatayı activity'yi değiştirmeden de kalıcı ilan edebilirsiniz. Bu, kontrolünüzde olmayan bir kütüphanenin fırlattığı hatalar için kullanışlıdır: `RetryPolicy(non_retryable_error_types=["ValueError"])`.
- Workflow'u **bilerek başarısız kılmak** için workflow içinden bir `ApplicationError` fırlatılır. 22. bölümde gördüğümüz gibi, diğer istisnalar workflow'u başarısız kılmaz, yalnızca workflow görevini başarısız kılıp workflow'u askıya alır. Bu ayrım bilinçlidir: `ApplicationError` "bu iş başarısız oldu" demektir; diğer istisnalar ise "kodda bir hata var, düzeltilene kadar bekle".

## 23.3 Zaman aşımları

Bir activity'nin başarısız olmasının bir yolu da hiç bitmemesidir: Ağ bağlantısı asılı kalır, karşı taraf cevap vermez, kod sonsuz bir döngüye girer. Temporal'da üç tür activity zaman aşımı vardır:

- **`start_to_close_timeout`**: Tek bir denemenin en fazla ne kadar sürebileceği. Aşılırsa deneme başarısız sayılır ve (politika izin veriyorsa) yeniden denenir. 22. bölümdeki çökme deneyinde, ölen worker'daki kargo activity'sinin yeniden denenmesini sağlayan buydu. Hemen her activity için bu zaman aşımını belirtmelisiniz.
- **`schedule_to_close_timeout`**: Bütün denemeler dahil, activity'nin planlanmasından bitmesine kadar geçebilecek toplam süre. "Kaç kez denersen dene, 10 dakika içinde sonuç alamazsan vazgeç" demektir.
- **`heartbeat_timeout`**: Uzun süren activity'lerin "yaşıyorum" sinyalleri arasındaki en uzun süre. Bir sonraki bölümün konusu.

`start_to_close_timeout`'u seçerken activity'nin **normalde** ne kadar sürdüğünü düşünün ve biraz pay bırakın. Bir dil modeli çağrısı genellikle birkaç saniye ile birkaç dakika arasında sürer; bir veritabanı sorgusu milisaniyeler. Çok kısa bir süre, sağlıklı işlerin boşuna yeniden denenmesine; çok uzun bir süre ise, ölmüş bir worker'daki işin çok geç fark edilmesine yol açar.

## 23.4 Kalp atışları: Uzun activity'ler

Bir saat süren bir activity düşünün: binlerce belgeyi işliyor, büyük bir dosyayı indiriyor ya da bir modeli eğitiyor. Worker bu işin otuzuncu dakikasında ölürse ne olur? `start_to_close_timeout` bir saat olduğu için Temporal bunu ancak bir saat dolduğunda fark eder. Üstelik yeniden deneme işi **baştan** başlatır; otuz dakikalık emek boşa gider.

**Kalp atışları** (heartbeats) bu iki sorunu birden çözer. Activity, çalışırken düzenli olarak `activity.heartbeat(...)` çağırarak Temporal'a "hâlâ çalışıyorum" der. İsterseniz bu çağrıya bir ilerleme bilgisi de ekleyebilirsiniz; Temporal son bildirilen bilgiyi saklar ve bir sonraki denemeye verir:

**Dosya:** `kod/bolum23/kalp_atisi.py`

```python
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

ILK_DENEMEDE_COKECEK_BELGE = 6


@activity.defn
async def belgeleri_isle(belge_sayisi: int) -> str:
    info = activity.info()
    # Önceki denemenin son kalp atışında bildirdiği ilerleme (yoksa baştan başla)
    baslangic = info.heartbeat_details[0] + 1 if info.heartbeat_details else 1
    print(f"  {info.attempt}. deneme: {baslangic}. belgeden başlıyor")
    for belge in range(baslangic, belge_sayisi + 1):
        await asyncio.sleep(0.3)                                     # bir belgeyi işlemek
        if info.attempt == 1 and belge == ILK_DENEMEDE_COKECEK_BELGE:
            raise RuntimeError(f"{belge}. belgede bellek doldu")      # beklenmedik bir çöküş
        activity.heartbeat(belge)                                    # "yaşıyorum, şu belgeyi bitirdim"
    return f"{belge_sayisi} belge işlendi"


@activity.defn
async def takilan_islem() -> str:
    print("  takilan_islem başladı ve hiç kalp atışı göndermeden takıldı")
    await asyncio.sleep(3600)
    return "asla buraya gelmeyecek"


@workflow.defn
class BelgeAkisi:
    @workflow.run
    async def run(self, belge_sayisi: int) -> str:
        sonuc = await workflow.execute_activity(
            belgeleri_isle, belge_sayisi,
            start_to_close_timeout=timedelta(minutes=10),    # bütün belgeler için cömert bir süre
            heartbeat_timeout=timedelta(seconds=2),          # ama 2 sn kalp atışı gelmezse sorun var
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1)),
        )
        try:
            await workflow.execute_activity(
                takilan_islem,
                start_to_close_timeout=timedelta(minutes=10),
                heartbeat_timeout=timedelta(seconds=2),
                retry_policy=RetryPolicy(maximum_attempts=1),
            )
        except Exception as hata:
            sonuc += f" | takılan işlem: {type(hata.__cause__).__name__} ({hata.__cause__})"
        return sonuc


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="belge-kuyrugu", workflows=[BelgeAkisi],
                      activities=[belgeleri_isle, takilan_islem]):
        print(await client.execute_workflow(BelgeAkisi.run, 10, id="belgeler", task_queue="belge-kuyrugu"))


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
  1. deneme: 1. belgeden başlıyor
  2. deneme: 6. belgeden başlıyor
  takilan_islem başladı ve hiç kalp atışı göndermeden takıldı
10 belge işlendi | takılan işlem: TimeoutError (activity Heartbeat timeout)
2026-12-20T01:01:01.811073Z  WARN temporalio_sdk_core::worker::activities: Activity not found on completion. This may happen if the activity has already been cancelled but completed anyway. task_token=TaskToken(CiQwMWEyOTBmNC1kN2FlLTc1MjYtO …(satır kısaltıldı)
```

- `belgeleri_isle`, her belgeyi bitirdiğinde belgenin numarasıyla bir kalp atışı gönderiyor. İlk denemede 6. belgede çöktü (bir istisnayı taklit ettik). Temporal activity'yi yeniden denedi; ikinci deneme `activity.info().heartbeat_details` içinde önceki denemenin son kalp atışını (5) buldu ve işe **6. belgeden** başladı. İlk beş belge yeniden işlenmedi.
- `takilan_islem` ise hiç kalp atışı göndermeden takılıyor. `start_to_close_timeout` on dakika olmasına rağmen, `heartbeat_timeout` iki saniye olduğu için Temporal iki saniye sonra bir sorun olduğunu anladı ve denemeyi "kalp atışı zaman aşımı" (`TimeoutError`, `Heartbeat timeout`) ile başarısız saydı. Ölü bir worker'daki iş de tam olarak böyle, saatler yerine saniyeler içinde fark edilir.

Çıktının son satırındaki uyarının bir hikâyesi var: Takılan activity, sunucu onu zaman aşımına uğramış saydığı hâlde worker'da hâlâ uyuyordu; çünkü worker'ın sunucudan haber alabileceği tek kanal kalp atışlarıydı. Program biterken worker kapandı, activity'yi iptal edip sunucuya bildirmeye çalıştı ve sunucu "bu activity'yi tanımıyorum, o çoktan bitti" diye cevap verdi. Uyarı zararsızdır, ama bir şey öğretir: Kalp atışları aynı zamanda **iptal haberlerinin** activity'ye ulaşma yoludur. Uzun bir activity, kalp atışı gönderdiği sürece workflow'un iptal edildiğini ya da kendisinin zaman aşımına uğradığını öğrenebilir (`asyncio.CancelledError` alır); göndermezse öğrenemez.

> **Kalp atışlarını ne sıklıkla göndermeli?** Kütüphane kalp atışlarını kendi içinde toplayıp sunucuya belirli aralıklarla gönderir, yani sık çağırmak sunucuyu yormaz. Kural olarak her anlamlı iş biriminden (bir belge, bir sayfa, bir parça) sonra çağırın ve `heartbeat_timeout`'u, iki kalp atışı arasındaki en uzun normal sürenin birkaç katı seçin.

## 23.5 Dil modellerini activity içinde çağırmak

Bütün bu kavramlar bir dil modeli çağrısında bir araya gelir. Model çağrıları kitaptaki en tipik activity örneğidir: ağ üzerinden yapılır, birkaç saniye ile birkaç dakika arasında sürer, her seferinde farklı sonuç verir, hız sınırlarına ve aşırı yük hatalarına takılabilir, ücretlidir. Hiçbiri workflow kodunda yapılamaz; hepsi activity'de yapılmalıdır:

**Dosya:** `kod/bolum23/llm_activity.py`

```python
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    import anthropic
    from langchain_anthropic import ChatAnthropic

KALICI_HATA_KODLARI = {400, 401, 403, 404, 413, 422}   # isteği düzeltmeden tekrar denemek boşuna


@dataclass
class OzetIstegi:
    metin: str
    max_tokens: int = 16000


@activity.defn
async def ozetle(istek: OzetIstegi) -> str:
    print(f"  ozetle: '{istek.metin[:25]}...' ({activity.info().attempt}. deneme)")
    # Yeniden denemeyi Temporal yapacak; kütüphanenin kendi yeniden denemesini kapatıyoruz
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=istek.max_tokens, max_retries=0)
    try:
        yanit = await model.ainvoke(f"Bu metni tek cümleyle özetle:\n{istek.metin}")
    except anthropic.APIStatusError as hata:
        if hata.status_code in KALICI_HATA_KODLARI:
            raise ApplicationError(f"LLM isteği geçersiz ({hata.status_code})",
                                   type="LLMIstekHatasi", non_retryable=True) from hata
        raise                       # 429 (hız sınırı), 500, 529 (aşırı yük): Temporal yeniden denesin
    return yanit.text.strip()


LLM_YENIDEN_DENEME = RetryPolicy(
    initial_interval=timedelta(seconds=2),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(minutes=1),
    maximum_attempts=5,
)


@workflow.defn
class OzetAkisi:
    @workflow.run
    async def run(self, metinler: list[str]) -> list[str]:
        ozetler = await asyncio.gather(*[
            workflow.execute_activity(ozetle, OzetIstegi(m), start_to_close_timeout=timedelta(minutes=2),
                                      retry_policy=LLM_YENIDEN_DENEME)
            for m in metinler
        ])
        # Bilerek bozuk bir istek: max_tokens modelin sınırının çok üstünde
        try:
            await workflow.execute_activity(ozetle, OzetIstegi("Bozuk istek denemesi", max_tokens=10**9),
                                            start_to_close_timeout=timedelta(minutes=2),
                                            retry_policy=LLM_YENIDEN_DENEME)
        except ActivityError as hata:
            workflow.logger.warning("Bozuk istek: %s", hata.cause)
            ozetler.append(f"(bozuk istek tek denemede bırakıldı: {hata.cause})")
        return list(ozetler)


METINLER = [
    "Temporal, uzun süren iş akışlarını çöküşlere karşı dayanıklı hâle getiren açık kaynaklı bir platformdur. "
    "İş akışının her adımı olay geçmişine kaydedilir.",
    "LangGraph, dil modeli uygulamalarını durum makinesi olarak modellemeye yarayan bir kütüphanedir. "
    "Düğümler ve kenarlarla ajanların davranışı tanımlanır.",
    "Eşgüdümlü işlemler, birden fazla kez yapıldıklarında da tek bir kez yapılmış gibi sonuç verir. "
    "Ödeme sistemlerinde bu özellik hayati önemdedir.",
]


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="ozet-kuyrugu", workflows=[OzetAkisi], activities=[ozetle]):
        sonuc = await client.execute_workflow(OzetAkisi.run, METINLER, id="ozetler", task_queue="ozet-kuyrugu")
        print()
        for ozet in sonuc:
            print(f"- {ozet}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
  ozetle: 'Temporal, uzun süren iş a...' (1. deneme)
  ozetle: 'LangGraph, dil modeli uyg...' (1. deneme)
  ozetle: 'Eşgüdümlü işlemler, birde...' (1. deneme)
  ozetle: 'Bozuk istek denemesi...' (1. deneme)

- Temporal, uzun süren iş akışlarını çöküşlere dayanıklı hâle getiren ve her adımı olay geçmişine kaydeden açık kaynaklı bir platformdur.
- LangGraph, ajanların davranışını düğümler ve kenarlarla durum makinesi olarak modellemeyi sağlayan bir kütüphanedir.
- Eşgüdümlü işlemlerin tekrar edilse bile tek sefer yapılmış gibi sonuç vermesi, ödeme sistemleri için hayati bir öneme sahiptir.
- (bozuk istek tek denemede bırakıldı: LLMIstekHatasi: LLM isteği geçersiz (400))
```

Bu kodda üç bilinçli karar var:

1. **Yeniden denemeyi tek bir katmana bırakmak.** `ChatAnthropic` (ve altındaki `anthropic` kütüphanesi) hatalı istekleri varsayılan olarak kendisi de birkaç kez yeniden dener. Temporal da yeniden denerse, iki katman çarpışır: Kütüphane 3 kez, Temporal 5 kez denerse tek bir hata 15 isteğe dönüşebilir ve bu denemelerin hiçbiri Temporal'ın geçmişinde görünmez. `max_retries=0` ile kütüphanenin yeniden denemesini kapatıp işi tamamen Temporal'a bıraktık; böylece her deneme web arayüzünde görünür ve politikası tek bir yerden yönetilir.
2. **Hataları sınıflandırmak.** API'nin döndürdüğü HTTP durum kodlarına göre karar verdik. 400 (geçersiz istek), 401 (kimlik doğrulama), 403 (yetki), 404 (bulunamadı), 413 (istek çok büyük) ve 422 gibi kodlar, isteği düzeltmeden tekrar göndermenin bir şey değiştirmeyeceği anlamına gelir; bunları `non_retryable=True` ile kalıcı ilan ettik. 429 (hız sınırı), 500 (sunucu hatası) ve 529 (aşırı yük) ise geçicidir; onları Temporal'ın geri çekilmeli yeniden denemesine bıraktık. Bozuk istek örneğinde (`max_tokens` sınırın çok üstünde) activity tek denemede bırakıldı.
3. **Paralel çağrılar.** Üç metin `asyncio.gather` ile aynı anda özetlendi. Her biri ayrı bir activity olduğu için her birinin kendi yeniden deneme hakkı var: Biri hız sınırına takılırsa yalnızca o yeniden denenir, diğerlerinin sonuçları korunur.

> **İpucu:** `start_to_close_timeout`'u model çağrısının olası en uzun süresine göre seçin. Uzun cevaplar üreten ya da derinlemesine düşünen modeller dakikalar sürebilir. Akış (streaming) kullanan uzun model çağrılarında, gelen her parça grubundan sonra kalp atışı göndermek, takılan bir bağlantının çabucak fark edilmesini sağlar.

Model çağrısının sonucu olay geçmişine kaydedildiği için, bir çöküşten sonra aynı özet için bir daha para ödemezsiniz: Workflow yeniden oynatılırken kayıtlı cevap kullanılır. 27. bölümde LangGraph düğümlerini activity olarak çalıştırdığımızda bu özelliğin değeri çok daha belirgin olacak.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Hatalı bir activity saatlerdir yeniden deneniyor | Varsayılan politika sınırsız deniyor; hata aslında kalıcı | Kalıcı hatalar için `ApplicationError(non_retryable=True)` ya da `non_retryable_error_types`; gerekirse `maximum_attempts` |
| Tek bir hata, API'ye onlarca isteğe dönüşüyor | Hem istemci kütüphanesi hem Temporal yeniden deniyor | Kütüphanenin yeniden denemesini kapatın (`max_retries=0`) |
| Ölen bir worker'daki uzun iş çok geç fark ediliyor | Yalnızca uzun bir `start_to_close_timeout` var | Kalp atışı gönderin ve `heartbeat_timeout` belirtin |
| Yeniden denenen uzun activity işi baştan yapıyor | İlerleme kalp atışlarıyla bildirilmiyor | `activity.heartbeat(ilerleme)` ve `activity.info().heartbeat_details` |
| Workflow içinde `except ConnectionError` hatayı yakalamıyor | Activity hataları workflow'a `ActivityError` olarak gelir | `except ActivityError as e:` ve `e.cause` |
| Workflow içinden fırlatılan `ValueError` workflow'u bitirmiyor, askıda bırakıyor | Yalnızca `ApplicationError` workflow'u başarısız kılar | Workflow'u bitirmek istiyorsanız `ApplicationError` fırlatın |
| Activity iptal edildiği hâlde çalışmaya devam ediyor | Kalp atışı göndermediği için iptal haberini alamıyor | Uzun activity'lerde düzenli kalp atışı gönderin |

## Özet

- Activity'ler varsayılan olarak üstel geri çekilmeyle, sınırsız yeniden denenir. `RetryPolicy` ile ilk bekleme, çarpan, üst sınır, deneme sayısı ve yeniden denenmeyecek hata türleri ayarlanır.
- Geçici hatalar yeniden denenmeli, kalıcı hatalar denenmemelidir. Kalıcı hatalar `ApplicationError(..., non_retryable=True)` ile ya da `non_retryable_error_types` ile bildirilir.
- Activity hataları workflow'a `ActivityError` olarak gelir; asıl hata `cause`'tadır. Workflow hatayı ele alıp başarıyla bitebilir ya da `ApplicationError` fırlatarak bilerek başarısız olabilir; başlatıcı bunu `WorkflowFailureError` olarak alır.
- `start_to_close_timeout` tek denemeyi, `schedule_to_close_timeout` bütün denemeleri, `heartbeat_timeout` kalp atışları arasındaki süreyi sınırlar.
- Uzun activity'ler kalp atışı göndermelidir: Ölü worker'lar hızla fark edilir, ilerleme bilgisi sayesinde yeniden deneme kaldığı yerden başlar ve iptal haberleri activity'ye ulaşır.
- Dil modeli çağrıları activity'de yapılır; kütüphanenin yeniden denemesi kapatılır, HTTP durum kodlarına göre geçici ve kalıcı hatalar ayrılır, zaman aşımları cömert seçilir.

## Alıştırmalar

1. **Toplam süre sınırı.** `yeniden_deneme.py`'deki activity'yi hiç başarılı olmayacak şekilde değiştirin ve `maximum_attempts` yerine `schedule_to_close_timeout=timedelta(seconds=10)` kullanın. Kaç deneme yapıldığını ve workflow'a gelen hatanın `cause`'unun türünü yazdırın.
2. **Hata türüyle kalıcılık.** `hata_turleri.py`'de activity'yi değiştirmeden, yalnızca workflow'daki yeniden deneme politikasına `non_retryable_error_types=["ConnectionError"]` ekleyin. 4543-9999 kartı için kaç deneme yapıldığını gözlemleyin.
3. **İndirme simülasyonu.** 20 parçadan oluşan bir dosyayı "indiren" (her parça 0.2 saniye) ve her parçadan sonra kalp atışı gönderen bir activity yazın. Activity'nin ilk iki denemesi rastgele değil, belirli parçalarda (ör. 7. ve 15.) çöksün. Üçüncü denemede indirme tamamlansın ve her parçanın toplamda tam olarak bir kez "indirildiğini" bir sayaçla doğrulayın.
4. **Hız sınırını taklit etmek.** Bir dil modeli activity'sini, ilk iki denemede `anthropic.RateLimitError` benzeri bir durumu taklit eden (ör. durum kodu 429 olan kendi istisna sınıfınızı fırlatan) bir sahte activity ile değiştirin. Sınıflandırma kodunuzun 429'u geçici sayıp yeniden denettiğini, 401'i ise kalıcı sayıp hemen bıraktığını iki ayrı workflow çalıştırmasıyla gösterin.

Çözümler: `kod/cozumler/bolum23.py`
