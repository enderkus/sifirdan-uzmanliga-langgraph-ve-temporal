# Bölüm 29: Üretime Giden Yol

Bitirme projesi kendi bilgisayarınızda çalışıyor: Geliştirme sunucusu bir terminalde, worker diğerinde, veriler sahte, anahtarlar ortam değişkeninde. Gerçek müşterilere hizmet veren bir sistemde ise sunucular çöker, ağ kopar, sırlar sızar, faturalar büyür ve kod her hafta değişir. Bu son bölüm, bir LangGraph + Temporal uygulamasını üretime taşırken vermeniz gereken kararları ve kullanabileceğiniz araçları anlatıyor.

Bu bölümde şunları göreceksiniz:

- Temporal'ı kendiniz mi barındıracaksınız, bulut hizmetini mi kullanacaksınız?
- Bağlantı ayarlarını ve sırları koddan ayırmak
- Olay geçmişindeki kişisel verileri şifrelemek
- Worker'ları ölçeklemek, düzgün kapatmak ve sürümlemek
- Metrikler ve izleme
- Dil modeli tarafında güvenilirlik ve maliyet
- Temporal kullanmayan LangGraph uygulamaları için kalıcı hafıza
- Son bir kontrol listesi

Bu bölümdeki her konu kendi başına bir kitabı dolduracak genişlikte. Amacım her birini derinlemesine anlatmak değil; neyi, neden düşünmeniz gerektiğini göstermek ve doğru başlangıç noktasını vermek.

## 29.1 Temporal sunucusu: Bulut mu, kendi sunucunuz mu?

21\. bölümden beri kullandığımız `temporal server start-dev`, geliştirme için yapılmış tek süreçli bir sunucu. Üretimde iki seçeneğiniz var:

**Temporal Cloud.** Temporal'ı geliştiren şirketin işlettiği hizmet. Sunucuyu, veritabanını, yedeklemeyi ve ölçeklemeyi onlar yönetir; siz yalnızca worker'larınızı çalıştırırsınız. Workflow kodunuz değişmez; yalnızca bağlantı adresi, **ad alanı** (namespace) ve kimlik bilgisi değişir. Ad alanı, aynı Temporal kümesindeki birbirinden yalıtılmış bölümlerdir. Workflow kimlikleri, saklama süresi ve erişim yetkileri ad alanı başınadır. Genellikle her ortam için (geliştirme, test, üretim) ayrı bir ad alanı kullanılır.

**Kendi sunucunuz** (self-hosted). Temporal sunucusu açık kaynaklıdır. Kendi altyapınızda çalıştırmak için bir veritabanı (PostgreSQL, MySQL ya da Cassandra), sunucu bileşenleri ve tercihen gelişmiş arama için bir görünürlük deposu gerekir. Temporal, Docker Compose ve Kubernetes (Helm) için örnek kurulum yapılandırmaları yayımlar; üretim için bunları kendi ihtiyaçlarınıza göre uyarlamanız gerekir. Karşılığında sunucunun güncellenmesi, yedeklenmesi, izlenmesi ve ölçeklenmesi sizin sorumluluğunuzdadır.

Hangisini seçeceğiniz ekibinizin altyapı deneyimine, verilerinizin nerede durması gerektiğine ve bütçenize bağlıdır. Küçük bir ekip için bulut hizmeti genellikle daha ucuza gelir, çünkü bir veritabanı kümesini gece yarısı ayağa kaldırmanın da bir maliyeti vardır. Hangisini seçerseniz seçin, uygulama kodunuz aynı kalır.

## 29.2 Ayarlar koddan ayrılmalı

Kitap boyunca `Client.connect("localhost:7233")` yazdık. Üretimde adres, ad alanı ve kimlik bilgisi ortama göre değişir ve **asla** koda yazılmaz. Temporal'ın Python kütüphanesi bunun için standart bir yol sunuyor:

**Dosya:** `kod/bolum29/baglanti.py`

```python
"""Bağlantı ayarlarını koddan değil, ortamdan almak."""
import asyncio

from temporalio.client import Client
from temporalio.envconfig import ClientConfig


async def client_olustur(**ek_ayarlar) -> Client:
    ayarlar = ClientConfig.load_client_connect_config()         # TEMPORAL_ADDRESS, TEMPORAL_NAMESPACE, ...
    ayarlar.setdefault("target_host", "localhost:7233")
    return await Client.connect(**ayarlar, **ek_ayarlar)


async def main():
    for ortam in ({}, {"TEMPORAL_NAMESPACE": "uretim", "TEMPORAL_API_KEY": "gizli-anahtar"}):
        ayarlar = ClientConfig.load_client_connect_config(override_env_vars=ortam)
        gosterim = {anahtar: ("***" if anahtar == "api_key" else deger) for anahtar, deger in ayarlar.items()}
        print(f"Ortam değişkenleri {sorted(ortam) or 'yok'} -> {gosterim}")
    client = await client_olustur()
    print(f"\nBağlanıldı: ad alanı = {client.namespace}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Ortam değişkenleri yok -> {}
Ortam değişkenleri ['TEMPORAL_API_KEY', 'TEMPORAL_NAMESPACE'] -> {'namespace': 'uretim', 'api_key': '***', 'tls': True}

Bağlanıldı: ad alanı = default
```

`ClientConfig.load_client_connect_config()`, bağlantı ayarlarını `TEMPORAL_ADDRESS`, `TEMPORAL_NAMESPACE`, `TEMPORAL_API_KEY` gibi ortam değişkenlerinden ve isteğe bağlı bir TOML yapılandırma dosyasından okur. Çıktıda görüldüğü gibi bir API anahtarı verildiğinde şifreli bağlantıyı (TLS) da kendiliğinden açar. Örnekte `override_env_vars` ile iki farklı ortamı taklit ettik; gerçek kullanımda parametresiz çağırırsınız ve sürecin ortam değişkenleri okunur. Bir ayar verilmemişse varsayılan olarak yerel sunucuya bağlanacak şekilde `target_host` ekledik.

Aynı ilke bütün sırlar için geçerli: Claude API anahtarı, veritabanı parolası, şifreleme anahtarı. Bunları bir **sır yöneticisinde** (secret manager: bulut sağlayıcınızın sır hizmeti, Kubernetes sırları, HashiCorp Vault gibi) saklayın ve çalışma anında ortam değişkeni ya da dosya olarak worker'a verin. Kod deposuna, Docker imajına, günlüklere ya da workflow girdilerine asla sır koymayın. Workflow girdileri ve activity sonuçları olay geçmişine kaydedilir ve web arayüzünde görünür.

## 29.3 Olay geçmişindeki verileri şifrelemek

Bu son nokta önemli bir soruyu gündeme getiriyor. Bitirme projesindeki müşteri mesajları, adlar, sipariş bilgileri olay geçmişine, yani Temporal sunucusunun veritabanına düz metin olarak yazılıyor. Sunucuyu bir bulut hizmeti işletiyorsa ya da veritabanına başka ekipler erişebiliyorsa bu kabul edilemez olabilir.

Temporal'ın çözümü bir **veri kodeği** (payload codec). Kodek, istemci ile worker'ın içinde çalışır. Her veri parçası sunucuya gitmeden önce şifrelenir ve sunucudan geldikten sonra çözülür. Sunucu yalnızca şifreli baytları görür; anahtar hiçbir zaman sunucuya gitmez:

**Dosya:** `kod/bolum29/sifreleme.py`

```python
"""Olay geçmişindeki verileri şifrelemek: PayloadCodec."""
import asyncio
import base64
import dataclasses
import os
from datetime import timedelta
from typing import Sequence

from temporalio import activity, workflow
from temporalio.api.common.v1 import Payload
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.converter import DataConverter, PayloadCodec
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class SifrelemeKodegi(PayloadCodec):
    """Her veriyi (payload) sunucuya gitmeden önce AES-GCM ile şifreler, dönüşte çözer."""

    def __init__(self, anahtar: bytes, anahtar_kimligi: str) -> None:
        self.sifreleyici = AESGCM(anahtar)
        self.anahtar_kimligi = anahtar_kimligi

    async def encode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            nonce = os.urandom(12)                           # her şifrelemede yeni, rastgele
            sifreli = self.sifreleyici.encrypt(nonce, veri.SerializeToString(), None)
            sonuc.append(Payload(metadata={"encoding": b"binary/encrypted",
                                           "anahtar-kimligi": self.anahtar_kimligi.encode()},
                                 data=nonce + sifreli))
        return sonuc

    async def decode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            if veri.metadata.get("encoding") != b"binary/encrypted":
                sonuc.append(veri)                           # şifresiz eski veriler olduğu gibi
                continue
            if veri.metadata["anahtar-kimligi"].decode() != self.anahtar_kimligi:
                raise ValueError("Bilinmeyen şifreleme anahtarı")
            acik = self.sifreleyici.decrypt(veri.data[:12], veri.data[12:], None)
            sonuc.append(Payload.FromString(acik))
        return sonuc


@activity.defn
async def talebi_kaydet(mesaj: str) -> str:
    return f"Kaydedildi: {mesaj}"


@workflow.defn
class GizliTalep:
    @workflow.run
    async def run(self, mesaj: str) -> str:
        return await workflow.execute_activity(talebi_kaydet, mesaj, start_to_close_timeout=timedelta(seconds=10))


async def main():
    # Anahtar ortamdan gelir; burada gösterim için sabit bir yedek kullanıyoruz.
    anahtar = base64.b64decode(os.environ.get("SIFRELEME_ANAHTARI", base64.b64encode(b"0" * 32)))
    kodek = SifrelemeKodegi(anahtar, anahtar_kimligi="anahtar-2026-12")
    donusturucu = dataclasses.replace(DataConverter.default, payload_codec=kodek)

    client = await Client.connect("localhost:7233", data_converter=donusturucu)
    async with Worker(client, task_queue="sifreli", workflows=[GizliTalep], activities=[talebi_kaydet]):
        sonuc = await client.execute_workflow(
            GizliTalep.run, "Ayşe Kara, TC 12345678901, kartımın son dört hanesi 4242", id="gizli-1",
            task_queue="sifreli", id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
    print(f"Anahtarı bilen istemcinin gördüğü sonuç:\n  {sonuc}")

    duz_client = await Client.connect("localhost:7233")           # kodeği olmayan bir istemci
    async for olay in duz_client.get_workflow_handle("gizli-1").fetch_history_events():
        if olay.HasField("workflow_execution_started_event_attributes"):
            veri = olay.workflow_execution_started_event_attributes.input.payloads[0]
            print("\nSunucudaki olay geçmişinde workflow girdisi:")
            print(f"  encoding = {veri.metadata['encoding'].decode()}")
            print(f"  ilk 24 bayt = {veri.data[:24].hex()}")
            print(f"  içinde 'Ayşe' geçiyor mu? {'Ayşe'.encode() in veri.data}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
Anahtarı bilen istemcinin gördüğü sonuç:
  Kaydedildi: Ayşe Kara, TC 12345678901, kartımın son dört hanesi 4242

Sunucudaki olay geçmişinde workflow girdisi:
  encoding = binary/encrypted
  ilk 24 bayt = 73d44afc4d171ba63e23e9bd8b5ed4aeac5c025105e3358d
  içinde 'Ayşe' geçiyor mu? False
```

- `PayloadCodec`'ten türeyen sınıf iki metot yazıyor: `encode` şifreler, `decode` çözer. Şifreleme için `cryptography` paketinin **AES-GCM** algoritmasını kullandık. AES-GCM yaygın, hızlı ve verinin değiştirilip değiştirilmediğini de denetleyen bir şifreleme yöntemi. Her şifrelemede yeni, rastgele bir **nonce** (bir kez kullanılan sayı) üretiyoruz ve şifreli verinin başına ekliyoruz. Aynı anahtarla aynı nonce'u iki kez kullanmak AES-GCM'in güvenliğini bozar.
- `anahtar-kimligi` üst verisi, verinin hangi anahtarla şifrelendiğini kaydediyor. Anahtarlar zamanla değiştirilmelidir (**anahtar döndürme**, key rotation). Değiştirildiğinde eski geçmişlerin hâlâ çözülebilmesi için hangi anahtarın kullanıldığını bilmek gerekir (Alıştırma 1).
- Kodek, `DataConverter`'ın bir parçası. `dataclasses.replace` ile varsayılan dönüştürücünün kodekli bir kopyasını oluşturup istemciye verdik. Worker aynı istemciyi kullandığı için o da şifreliyor ve çözüyor.
- Workflow dosyası `cryptography`'yi içe aktarmayı `imports_passed_through()` içinde yapıyor. İlk denememde bunu unuttum ve worker `Failed validating workflow GizliTalep` hatasıyla başlamadı: 22. bölümdeki kum havuzu kuralının bir örneği daha.
- Kodeği olmayan ikinci istemci, sunucudaki olay geçmişini okuduğunda yalnızca anlamsız baytlar gördü. Müşterinin adı sunucunun hiçbir yerinde geçmiyor.

Bir bedeli var: Web arayüzü de artık verileri okuyamaz. Bunun için Temporal'ın web arayüzü, kendi kurduğunuz küçük bir **kodek sunucusuna** (codec server) bağlanabilir. Arayüz, şifreli veriyi tarayıcıdan sizin sunucunuza gönderir, sunucunuz yetki denetimi yapıp çözer. Böylece yalnızca yetkili kişiler verileri açık hâlde görebilir.

Şifrelemenin yanında, ad alanının **saklama süresini** (retention period) de bilinçli seçin. Tamamlanmış workflow'ların geçmişleri bu sürenin sonunda silinir. Kişisel verileri gereğinden uzun saklamamak hem güvenlik hem de mevzuat (Türkiye'de KVKK, Avrupa'da GDPR) açısından önemlidir.

## 29.4 Worker'lar: Ölçekleme, kapatma, sürümleme

**Ölçekleme.** Worker'lar durumsuzdur: Bütün durum Temporal sunucusundadır. Bu yüzden daha fazla iş için yapmanız gereken tek şey, aynı görev kuyruğunu dinleyen daha fazla worker başlatmaktır. 22. bölümdeki çökme deneyinde, bir worker ölünce işin aynı kuyruğu dinleyen diğer worker'a kendiliğinden geçtiğini görmüştük; aynı mekanizma, işleri birden fazla worker arasında paylaştırır. Tek bir worker'ın aynı anda kaç iş alacağını `Worker(..., max_concurrent_activities=..., max_concurrent_workflow_tasks=...)` ile sınırlayabilirsiniz. Dil modeli çağıran activity'lerde bu sınır önemlidir: Model sağlayıcınızın hız sınırını aşmamanın en basit yolu, aynı anda yapılacak çağrı sayısını sınırlamaktır. Farklı kaynak ihtiyaçları olan işleri (örneğin yavaş model çağrıları ile hızlı veritabanı işlemleri) farklı görev kuyruklarına ve ayrı worker gruplarına ayırmak da yaygın bir desendir.

**Düzgün kapatma.** Yeni bir sürüm dağıtılırken worker'lar yeniden başlatılır. `Worker(..., graceful_shutdown_timeout=timedelta(seconds=30))`, worker'a kapanış sinyali geldiğinde yeni iş almayı bırakıp elindeki activity'leri bitirmesi için süre tanır. Bu süreyi, activity'lerinizin tipik süresine göre seçin. Süre yetmezse bile bir şey kaybolmaz: Yarıda kalan activity, zaman aşımı dolunca başka bir worker'da yeniden denenir (22. bölüm). Ama düzgün kapatma gereksiz tekrarları ve beklemeleri azaltır.

**Sürümleme.** 25. bölümde, çalışan workflow'ları bozmadan kodu değiştirmenin iki yolunu gördük: `workflow.patched` ile yamalar ve worker sürümleme (`WorkerDeploymentConfig`). Bitirme projesi gibi saatlerce, günlerce süren workflow'larınız varsa bu konu teorik değildir. Bugün dağıttığınız sürüm, geçen hafta başlamış ve hâlâ onay bekleyen talepleri de işleyecektir. İki kural:

1. Workflow kodundaki (graf yapısı dâhil) her değişiklik, açık workflow'larla uyumluluk açısından gözden geçirilmeli. LangGraph eklentisiyle grafa düğüm eklemek, kaldırmak ya da kenarları değiştirmek de workflow kodunu değiştirmek demektir.
2. Üretimden alınmış olay geçmişleriyle **yeniden oynatma testleri** (26. bölüm) sürekli entegrasyonda her değişiklikte çalışmalı.

## 29.5 Gözlem: Metrikler ve izleme

Üretimdeki bir sistemin sağlığını, sorun çıkmadan önce görmek istersiniz. Temporal worker'ları, çalışmalarıyla ilgili metrikleri (tamamlanan workflow sayısı, başarısız activity sayısı, gecikmeler) **Prometheus** biçiminde yayımlayabilir. Prometheus, metrikleri belirli aralıklarla toplayıp saklayan ve alarm kuralları tanımlamayı sağlayan yaygın bir açık kaynak izleme sistemidir:

**Dosya:** `kod/bolum29/metrikler.py`

```python
"""Worker metriklerini Prometheus biçiminde yayımlamak."""
import asyncio
import urllib.request
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.runtime import PrometheusConfig, Runtime, TelemetryConfig
from temporalio.worker import Worker

METRIK_ADRESI = "127.0.0.1:9464"


@activity.defn
async def islem(sira: int) -> int:
    if sira == 3 and activity.info().attempt == 1:
        raise RuntimeError("geçici hata")                   # bir activity'yi bir kez başarısız kıl
    return sira * 2


@workflow.defn
class OrnekIs:
    @workflow.run
    async def run(self, sira: int) -> int:
        return await workflow.execute_activity(islem, sira, start_to_close_timeout=timedelta(seconds=5))


async def main():
    runtime = Runtime(telemetry=TelemetryConfig(metrics=PrometheusConfig(bind_address=METRIK_ADRESI)))
    client = await Client.connect("localhost:7233", runtime=runtime)
    async with Worker(client, task_queue="metrik", workflows=[OrnekIs], activities=[islem]):
        for sira in range(1, 6):
            await client.execute_workflow(OrnekIs.run, sira, id=f"metrik-{sira}", task_queue="metrik",
                                          id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
        metinler = urllib.request.urlopen(f"http://{METRIK_ADRESI}/metrics").read().decode()

    aranan = ("temporal_workflow_completed", "temporal_activity_execution_failed",
              "temporal_activity_execution_latency_count", "temporal_workflow_endtoend_latency_count")
    for satir in metinler.splitlines():
        if satir.startswith(aranan):
            ad, deger = satir.rsplit(" ", 1)
            print(f"{ad.split('{')[0]:45} {deger}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Çıktı:*

```text
temporal_activity_execution_failed            1
temporal_activity_execution_latency_count     6
temporal_workflow_completed                   5
temporal_workflow_endtoend_latency_count      5
```

- `Runtime`, Temporal kütüphanesinin çekirdek bileşenlerini yapılandırır. `PrometheusConfig(bind_address=...)`, metriklerin yayımlanacağı adresi belirtir. Bu `Runtime` ile bağlanan istemci ve worker'lar metriklerini oraya yazar.
- Beş workflow çalıştırdık; üçüncüsünün activity'si ilk denemede bilerek başarısız oldu. Metrikler tam olarak bunu söylüyor: 5 tamamlanan workflow, 6 activity denemesi, 1 başarısız deneme.
- Gerçek bir sistemde bu adresi Prometheus'a tanıtır, Grafana gibi bir araçla panolar kurar ve "son 10 dakikada başarısız activity oranı %5'i aştı" gibi alarmlar tanımlarsınız. Temporal sunucusu da kendi metriklerini yayımlar; Temporal Cloud kullanıyorsanız sunucu tarafı metrikleri hizmetin kendisinden alırsınız.

Metriklerin yanında iki gözlem aracı daha var:

- **Dağıtık izleme** (distributed tracing). Bir talebin istemciden workflow'a, oradan activity'lere ve model çağrılarına uzanan yolculuğunu tek bir zaman çizelgesinde gösterir. Temporal için `temporalio.contrib.opentelemetry` modülü, OpenTelemetry standardıyla izleme verisi üreten hazır bir araya girici (interceptor) sunar.
- **LLM izleme.** Model çağrılarının istemlerini, cevaplarını, token kullanımını ve sürelerini kaydetmek için 20.9'da Langfuse'u kurduk. LangSmith gibi barındırılan hizmetler de aynı işi görür; onları kullanacaksanız müşteri verilerinin bir üçüncü tarafa gideceğini hesaba katın.

### Temporal workflow'larını Langfuse'ta izlemek

Langfuse'u Temporal'la birlikte kullanırken bir sorunla karşılaşırsınız: Bir workflow'un model çağrıları farklı activity'lerde, farklı denemelerde, hatta farklı worker'larda yapılır. Her `CallbackHandler` kendi izini açarsa, tek bir müşteri talebi Langfuse'ta birbirinden habersiz izlere dağılır. Çözüm, iz kimliğini workflow'dan türetmektir:

**Dosya:** `kod/bolum29/langfuse_temporal.py`

```python
"""Bir workflow çalıştırmasının bütün model çağrılarını, yeniden denemeler dahil, tek bir Langfuse izinde toplamak."""
import asyncio
import time
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy, WorkflowIDConflictPolicy
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_anthropic import ChatAnthropic
    from langfuse import Langfuse, get_client, propagate_attributes
    from langfuse.langchain import CallbackHandler
    from langfuse.span_filter import is_langfuse_span


def iz_kimligi(workflow_id: str, run_id: str) -> str:
    """Aynı workflow çalıştırması için her yerde aynı Langfuse iz kimliğini üretir."""
    return Langfuse.create_trace_id(seed=f"{workflow_id}/{run_id}")


@activity.defn
async def yanit_yaz(mesaj: str) -> str:
    bilgi = activity.info()
    langfuse = get_client()
    with (
        propagate_attributes(trace_name=bilgi.workflow_type, session_id=bilgi.workflow_id),
        langfuse.start_as_current_observation(
            trace_context={"trace_id": iz_kimligi(bilgi.workflow_id, bilgi.workflow_run_id)},
            name=f"yanit_yaz (deneme {bilgi.attempt})",
            input=mesaj,
        ) as kayit,
    ):
        model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0)
        yanit = await model.ainvoke(
            f"Müşteriye kısa ve nazik bir yanıt yaz:\n{mesaj}", {"callbacks": [CallbackHandler()]}
        )
        if bilgi.attempt == 1:
            raise RuntimeError("yanıt veritabanına yazılamadı")    # deneme amaçlı: ilk deneme başarısız
        kayit.update(output=yanit.text)
    return yanit.text


@workflow.defn
class DestekAkisi:
    @workflow.run
    async def run(self, mesaj: str) -> str:
        return await workflow.execute_activity(
            yanit_yaz, mesaj, start_to_close_timeout=timedelta(minutes=2),
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1)),
        )


async def main():
    langfuse = Langfuse(should_export_span=is_langfuse_span)     # activity'ler get_client() ile bunu alır
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="langfuse", workflows=[DestekAkisi], activities=[yanit_yaz]):
        tutamac = await client.start_workflow(
            DestekAkisi.run, "Siparişim üç gündür kargoya verilmedi.", id="destek-1001",
            task_queue="langfuse", id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
        )
        await tutamac.result()
    langfuse.flush()

    # Workflow kimliğini bilen herkes, Langfuse'taki izi bulabilir
    iz = iz_kimligi(tutamac.id, tutamac.result_run_id)
    print("Langfuse izi:", langfuse.get_trace_url(trace_id=iz))

    for _ in range(60):                      # kayıtların işlenmesini bekle (20.9)
        gozlemler = langfuse.api.observations.get_many(trace_id=iz, fields="core,basic,usage").data
        if len(gozlemler) == 4:
            break
        time.sleep(1)
    for g in sorted(gozlemler, key=lambda g: g.start_time):
        if g.type == "GENERATION":
            print(f"    model çağrısı: {g.usage_details['total']} token")
        else:
            print(f"{g.name}: {g.level}" + (f" ({g.status_message})" if g.status_message else ""))


if __name__ == "__main__":
    asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Langfuse izi: http://localhost:3000/project/kitap-projesi/traces/75676ee7be5df51ff5d4d14017828c54
yanit_yaz (deneme 1): ERROR (RuntimeError: yanıt veritabanına yazılamadı)
    model çağrısı: 93 token
yanit_yaz (deneme 2): DEFAULT
    model çağrısı: 99 token
```

- `Langfuse.create_trace_id(seed=...)`, aynı **tohum** (seed) metninden her zaman aynı iz kimliğini üretir. Tohum olarak workflow kimliğini ve çalıştırma kimliğini (run ID) kullanıyoruz. Böylece aynı workflow çalıştırmasının bütün activity'leri, hangi worker'da ve kaçıncı denemede çalışırlarsa çalışsınlar, aynı ize yazar. Aynı workflow kimliğiyle daha sonra yeniden başlatılan bir iş ise yeni bir çalıştırma kimliği alacağı için ayrı bir ize düşer.
- `start_as_current_observation`, activity'nin işini bir gözlemin içine alır. `trace_context` bu gözlemi hesapladığımız ize bağlar; içinde oluşturulan `CallbackHandler`'ın gözlemleri de kendiliğinden onun altına yerleşir. Activity bir istisna fırlattığında gözlem `ERROR` düzeyiyle ve hata mesajıyla kaydedildi. İki bağlam yöneticisini (9. bölüm) böyle, parantez içinde tek bir `with` ile yazabilirsiniz; soldaki önce açılır, bloğun sonunda ikisi de kapanır.
- `propagate_attributes`, bu bağlamda oluşturulan bütün gözlemlere iz adı ve oturum gibi özellikleri verir. 20.9'da aynı işi `metadata` anahtarlarıyla yapmıştık; o anahtarlar yalnızca LangChain çağrılarında işe yarar, `propagate_attributes` ise her kodda.
- `activity.info()` (22. bölüm), activity'nin hangi workflow için ve kaçıncı denemede çalıştığını söyler. İlk denemeyi bilerek başarısız kıldık.
- Langfuse istemcisi `main` içinde oluşturuluyor; activity'ler aynı istemciye `get_client()` ile ulaşıyor. Langfuse ve LangChain modüllerini `imports_passed_through` bloğunda içe aktarmamızın nedeni, kum havuzunun (22. bölüm) onları yeniden yüklemeye çalışmaması.
- `main`, izi aramak zorunda kalmadan bağlantısını hesaplayabiliyor: Workflow kimliğini ve çalıştırma kimliğini bilen herkes, örneğin Temporal arayüzünde bir workflow'a bakan bir mühendis, aynı fonksiyonla Langfuse'taki ize ulaşır.

Çıktı önemli bir şey daha söylüyor: **İlk denemedeki model çağrısı da ödendi.** 29.7'de göreceğimiz gibi Temporal, tamamlanmış activity'leri yeniden çalıştırmaz. Ama bu örnekte model çağrısı ile ardından gelen kaydetme işi aynı activity'deydi; activity bir bütün olarak yeniden denendiği için model de ikinci kez çağrıldı. Pahalı model çağrısını kendi activity'sine ayırırsanız, sonraki adımın hatası onu tekrarlatmaz. Langfuse'taki iz, böyle israfları görmenin en kolay yoludur.

## 29.6 Dil modeli tarafı: Güvenilirlik

Kitap boyunca model nesnelerini her örnekte yeniden oluşturduk. Üretimde, bütün ayarların bilinçli olarak verildiği tek bir fabrika fonksiyonu kullanmanızı öneririm:

**Dosya:** `kod/bolum29/uretim_modeli.py`

```python
"""Üretimde model nesnesini tek bir yerde, bilinçli ayarlarla oluşturmak."""
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage


class ModelReddetti(Exception):
    """Model isteği yanıtlamayı reddetti (stop_reason = refusal)."""


def uretim_modeli(**ek) -> ChatAnthropic:
    return ChatAnthropic(
        model="claude-opus-5-5",
        max_tokens=16000,
        timeout=120,                                       # tek bir isteğin en uzun süresi (saniye)
        max_retries=0,                                     # yeniden denemeyi Temporal yapar (23. bölüm)
        betas=["server-side-fallback-2026-07-01"],         # reddetmede sunucu tarafı yedek model (11.12)
        model_kwargs={"fallbacks": "default"},
        **ek,
    )


def yaniti_denetle(yanit: AIMessage) -> AIMessage:
    durma = yanit.response_metadata.get("stop_reason")
    if durma == "refusal":
        raise ModelReddetti("Model isteği reddetti")
    if durma == "max_tokens":
        raise ValueError("Yanıt max_tokens sınırında kesildi")
    return yanit


if __name__ == "__main__":
    yanit = yaniti_denetle(uretim_modeli().invoke("Müşteriye iade süresinin 14 gün olduğunu kibar bir cümleyle hatırlat."))
    print(yanit.text)
    print("Durma sebebi:", yanit.response_metadata["stop_reason"])
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
"Ürünlerinizi teslim aldıktan sonra 14 gün içinde iade edebilirsiniz; bu süre diliminiz bitmeden işlem yapmayı unutmayın."

Alternatifler:

- "Bilgilerinize sunarız: İade hakkınız sipariş tesliminden itibaren 14 gündür. Size de hayırlı kullanımlar dileriz."
- "14 günlük iade sürenizi hatırlatmak isteriz; bu süre zarfında herhangi bir sorunla karşılaşırsanız bize ulaşmanız yeterlidir."

Hangisini kullanmak isterseniz, tonu (resmî / samimi / kısa) belirtebilirsiniz.
Durma sebebi: end_turn
```

- **`timeout`**: Tek bir isteğin en fazla ne kadar sürebileceği. Activity'nin `start_to_close_timeout`'undan kısa olmalı ki takılan bir istek, activity'nin tamamını zaman aşımına sokmadan sonlansın.
- **`max_retries=0`**: 23. bölümde anlattığımız gibi, yeniden denemeleri tek bir katmanda, Temporal'da yapıyoruz.
- **Yedek model**: 11.12'de tanıttığımız sunucu tarafı yedek model özelliği. Model güvenlik sınıflandırıcıları yüzünden bir isteği reddederse, Claude API isteği uygun bir yedek modelle yeniden yanıtlar. Kitaptaki örneklerin çoğunda sadelik için yazmadık; gerçek kullanıcılara hizmet veren uygulamalarda açın.
- **`yaniti_denetle`**: Yanıtın neden bittiğine (`stop_reason`) bakıyor. `refusal` (reddetme) ya da `max_tokens` (yanıt sınırda kesildi) durumlarında bir istisna fırlatıyor. Bunu bir activity içinde kullanırsanız, `ModelReddetti`'yi 23. bölümdeki gibi yeniden denenmeyen hata türleri arasına ekleyebilirsiniz: Aynı istek büyük olasılıkla yine reddedilecektir.

Bunların yanında 28. bölümdeki dersleri hatırlayın: Model çıktısını doğrulanacak bir girdi olarak görün, kararları koda verin, istem enjeksiyonuna karşı modelin çıktısını güvenilir kaynaklarla karşılaştırın, modelin kullanabileceği araçları en az yetkiyle sınırlayın (15. bölüm).

## 29.7 Dil modeli tarafı: Maliyet

Dil modeli çağrıları, bir LangGraph + Temporal uygulamasının genellikle en büyük değişken maliyetidir. Bütçe planlamak için önce ölçmek gerekir. 20. bölümdeki token sayacını, bitirme projesinin grafına uygulayalım:

**Dosya:** `kod/bolum29/maliyet.py`

```python
"""Bitirme projesindeki bir talebin token kullanımını ölçüp maliyetini tahmin etmek."""
import asyncio
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "bolum28"))

from langchain_core.callbacks import get_usage_metadata_callback

import veri
from graf import graf_olustur

# Dolar / milyon token (girdi, çıktı). Fiyatlar değişir: güncelini sağlayıcının fiyat sayfasından alın.
FIYAT_GIRDI, FIYAT_CIKTI = 4.00, 20.00
GUNLUK_TALEP = 10_000

gecici = Path(tempfile.mkdtemp())                        # iade ve e-posta dosyaları buraya
veri.IADE_DOSYASI, veri.GIDEN_KUTUSU = gecici / "iadeler.json", gecici / "giden.txt"

graf = graf_olustur().compile()                          # aynı graf, Temporal olmadan da çalışır
with get_usage_metadata_callback() as olcum:
    sonuc = asyncio.run(graf.ainvoke({                   # düğümler async def: ainvoke gerekli
        "talep_no": "olcum-1", "musteri": "Ayşe Kara", "bugun": date.today().isoformat(),
        "musteri_mesaji": "S-1001 numaralı siparişteki kulaklığın sol tarafı çalışmıyor, iade etmek istiyorum.",
    }))

girdi = sum(k["input_tokens"] for k in olcum.usage_metadata.values())
cikti = sum(k["output_tokens"] for k in olcum.usage_metadata.values())
talep_basina = girdi / 1e6 * FIYAT_GIRDI + cikti / 1e6 * FIYAT_CIKTI
print(f"Karar: {sonuc['karar']}, iade: {sonuc['iade_no']}")
print(f"Model çağrılarında toplam: {girdi} girdi, {cikti} çıktı tokenı")
print(f"Talep başına tahmini maliyet: ${talep_basina:.4f}")
print(f"Günde {GUNLUK_TALEP:,} talep için aylık (30 gün): ${talep_basina * GUNLUK_TALEP * 30:,.0f}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Karar: onay, iade: IADE-0001
Model çağrılarında toplam: 361 girdi, 151 çıktı tokenı
Talep başına tahmini maliyet: $0.0045
Günde 10,000 talep için aylık (30 gün): $1,339
```

İlk dikkat çeken şey, bitirme projesinin grafının **Temporal olmadan** da çalışması. Eklentinin `metadata` etiketleri LangGraph için yalnızca not; graf sıradan bir LangGraph grafı olarak derlenip çalıştırılabiliyor. Bu, ölçüm ve deneme betikleri yazarken çok işe yarar. Düğümler `async def` olduğu için grafı `ainvoke` ile çalıştırdık; ilk denemede `invoke` kullanınca LangGraph `No synchronous function provided to "talebi_anla"` hatası verdi.

Ölçüm, bir talebin iki model çağrısında kaç token harcadığını gösteriyor; çarpım gerisini getiriyor. Rakamları yorumlarken üç şeye dikkat edin:

1. **Bu sayılar test için kullandığım yerel modelden geldi.** Her modelin metni tokenlara bölme biçimi (tokenizer) farklıdır; aynı metin Claude'da farklı sayıda token tutar. Kendi ölçümünüzü gerçek modelle yapın.
2. **Düşünme tokenları.** Claude Opus 5.5 gibi modeller cevap vermeden önce düşünür ve bu düşünme çıktı tokenı olarak ücretlendirilir. Yerel test modelimiz düşünmediği için ölçümde bu pay yok; gerçek maliyet bunun birkaç katı olabilir.
3. **Fiyatlar değişir.** Kodda yazdığım fiyatlar (milyon girdi tokenı için 4, milyon çıktı tokenı için 20 dolar) bu kitabın yazıldığı tarihte Claude Opus 5.5'in liste fiyatlarıdır. Güncel fiyatları sağlayıcının fiyat sayfasından alın.

Maliyeti düşürmenin başlıca yolları:

- **Gereksiz çağrılardan kaçının.** Kurallarla yapılabilecek işi modele yaptırmayın. Bitirme projesinde politika kodda olduğu için karar başına bir model çağrısından tasarruf ettik. Düzenli ifade yedeği de bir örnek.
- **Yeniden ödemeyin.** Temporal'ın en somut tasarrufu budur: Çöken bir sürecin tamamlanmış model çağrıları geçmişten okunur, yeniden yapılmaz (27. bölüm).
- **Önbellek.** Her istekte tekrarlanan uzun sistem istemleri ve belgeler için Claude API'nin **istem önbelleği** (prompt caching), tekrarlanan kısmı çok daha ucuza okur. Uzun sabit istemleriniz varsa ilk bakmanız gereken yerdir.
- **Toplu işleme.** Anında cevap gerekmeyen işler (gece raporları, toplu sınıflandırma) için Claude API'nin toplu işleme (batch) arayüzü daha düşük fiyatla çalışır.
- **Görevine uygun model.** Sınıflandırma gibi basit işler için daha küçük ve ucuz bir model (Claude Haiku ailesi gibi) yetebilir. Ama bu kararı tahminle değil, 20. bölümdeki gibi etiketli örneklerle doğruluğu ölçerek verin. Ucuz model bir işi daha sık yanlış yapıyorsa, düzeltmenin maliyeti tasarrufu geçebilir.
- **Sınırlar koyun.** `recursion_limit` (14. bölüm), adım sınırları (27. bölüm) ve günlük bütçe alarmları, kontrolden çıkan bir ajanın faturanızı şişirmesini önler.

## 29.8 Temporal kullanmayan uygulamalar için kalıcı hafıza

Uygulamanızın her parçası Temporal'a ihtiyaç duymayabilir. Örneğin bir sohbet arayüzü, LangGraph'ın checkpointer'ıyla kullanıcı oturumlarını hatırlamakla yetinebilir. 16. bölümde `SqliteSaver`'ı görmüştük. Birden fazla sunucunun aynı anda eriştiği üretim ortamlarında yaygın seçim PostgreSQL'dir:

**Dosya:** `kod/bolum29/postgres_hafiza.py`

```python
"""LangGraph'ın hafızasını PostgreSQL'de tutmak (Temporal kullanmayan uygulamalar için)."""
import operator
import os
from typing import Annotated, TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph

VERITABANI = os.environ.get("VERITABANI_URL", "postgresql://postgres:kitap@127.0.0.1:5439/langgraph")


class Durum(TypedDict):
    notlar: Annotated[list[str], operator.add]


def not_al(state: Durum) -> dict:
    return {}


kurucu = StateGraph(Durum)
kurucu.add_node("not_al", not_al)
kurucu.add_edge(START, "not_al")
kurucu.add_edge("not_al", END)

yapilandirma = {"configurable": {"thread_id": "musteri-42"}}

with PostgresSaver.from_conn_string(VERITABANI) as hafiza:
    hafiza.setup()                                   # tabloları oluşturur; tekrar çağırmak zararsız
    graf = kurucu.compile(checkpointer=hafiza)
    graf.invoke({"notlar": ["Pazartesi aradı"]}, yapilandirma)

# ... program kapandı, başka bir sunucuda yeniden açıldı ...

with PostgresSaver.from_conn_string(VERITABANI) as hafiza:
    graf = kurucu.compile(checkpointer=hafiza)
    sonuc = graf.invoke({"notlar": ["Çarşamba iade istedi"]}, yapilandirma)
    print(sonuc["notlar"])
    print("Kontrol noktası sayısı:", len(list(graf.get_state_history(yapilandirma))))
    hafiza.delete_thread("musteri-42")               # gösterimi tekrarlanabilir kılmak için temizle
```

*Çıktı:*

```text
['Pazartesi aradı', 'Çarşamba iade istedi']
Kontrol noktası sayısı: 6
```

- Paketi `uv add langgraph-checkpoint-postgres "psycopg[binary,pool]"` ile kurarsınız. `psycopg`, Python'un PostgreSQL sürücüsüdür.
- `PostgresSaver.from_conn_string(...)`, 16. bölümdeki `SqliteSaver` gibi bir bağlam yöneticisi. Bağlantı adresi bir ortam değişkeninden geliyor (29.2).
- `setup()`, checkpointer'ın ihtiyaç duyduğu tabloları oluşturur. Uygulamanın ilk kurulumunda ya da her başlangıçta çağrılabilir; tablolar zaten varsa bir şey yapmaz.
- İkinci `with` bloğu, programın kapanıp başka bir sunucuda yeniden açılmasını temsil ediyor. Graf, ilk oturumdaki notu veritabanından hatırladı.
- Asenkron uygulamalar için aynı paketteki `AsyncPostgresSaver`, çok sayıda eşzamanlı istek için de bir **bağlantı havuzu** (connection pool: hazır tutulan ve tekrar tekrar kullanılan veritabanı bağlantıları) kullanılır.

Bu örneği test ederken PostgreSQL'i bir Docker kapsayıcısında (20.9) çalıştırdım: `docker run -d --name kitap-postgres -e POSTGRES_PASSWORD=kitap -e POSTGRES_DB=langgraph -p 127.0.0.1:5439:5432 postgres:17-alpine`. Siz de aynı komutla deneyebilirsiniz.

Temporal ile çalışan graflarda ise, 27. bölümde gördüğümüz gibi, kalıcı bir checkpointer'a gerek yoktur: Dayanıklılığı olay geçmişi sağlar ve eklenti yalnızca `InMemorySaver`'ı kabul eder. Aynı uygulamada iki yaklaşımı birlikte kullanmak mümkündür: Kısa sohbetler için PostgreSQL checkpointer'lı bir graf, uzun ve kritik süreçler için Temporal workflow'ları.

## 29.9 Kontrol listesi

Üretime çıkmadan önce gözden geçirmeniz için:

| Alan | Soru |
|---|---|
| **Sunucu** | Temporal Cloud mu, kendi sunucunuz mu? Yedekleme ve güncelleme kimin işi? Her ortam için ayrı ad alanı var mı? |
| **Sırlar** | Hiçbir sır kodda, imajda, günlükte ya da workflow girdisinde değil mi? Sırlar bir sır yöneticisinden mi geliyor? |
| **Veri** | Olay geçmişindeki kişisel veriler şifreli mi? Saklama süresi bilinçli seçildi mi? Kodek sunucusuna erişim yetkili kişilerle sınırlı mı? |
| **Zaman aşımları** | Her activity'nin anlamlı bir `start_to_close_timeout`'u var mı? Uzun activity'ler kalp atışı gönderiyor mu? Model isteğinin `timeout`'u activity'ninkinden kısa mı? |
| **Yeniden denemeler** | Yeniden denemeler tek katmanda mı? Kalıcı hatalar yeniden denenmeyen olarak işaretlendi mi? |
| **Eşgüdüm** | Yan etkili her activity (ödeme, e-posta, kayıt) iki kez çalışırsa zarar vermiyor mu? |
| **Belirlenimcilik** | Workflow kodunda ve workflow'da çalışan graf düğümlerinde saat, rastgelelik, ağ ya da dosya erişimi yok mu? |
| **Sürümleme** | Açık workflow'lar varken kod değişikliği nasıl dağıtılacak? Yeniden oynatma testleri sürekli entegrasyonda mı? |
| **Ölçek** | Worker sayısı ve eşzamanlılık sınırları, model sağlayıcısının hız sınırlarıyla uyumlu mu? |
| **Gözlem** | Metrikler toplanıyor mu? Başarısızlık oranı ve gecikme için alarmlar var mı? Bir talebin yolu baştan sona izlenebiliyor mu? Model çağrıları bir izleme platformunda (ör. Langfuse) görünüyor, kişisel veriler maskeleniyor mu? |
| **Model** | Yedek model açık mı? `stop_reason` denetleniyor mu? Model çıktıları doğrulanıyor mu? Kararlar kodda mı? |
| **Maliyet** | Talep başına maliyet ölçüldü mü? Bütçe alarmı var mı? Adım ve döngü sınırları konuldu mu? |
| **Kalite** | Modelin doğruluğu etiketli örneklerle düzenli olarak ölçülüyor mu? Model ya da istem değişikliklerinden önce değerlendirme çalıştırılıyor mu? |
| **İnsan** | Hangi kararlar insana bırakıldı? İnsan karar vermezse ne olur? |

## Özet

- Temporal'ı üretimde bulut hizmeti olarak kullanabilir ya da kendi altyapınızda barındırabilirsiniz; uygulama kodu ikisinde de aynıdır. Ortamları ad alanlarıyla ayırın.
- Bağlantı ayarlarını `ClientConfig.load_client_connect_config()` ile ortam değişkenlerinden ya da yapılandırma dosyasından okuyun. Sırları bir sır yöneticisinde tutun; kodda, günlüklerde ve workflow girdilerinde asla bulundurmayın.
- Bir `PayloadCodec`, verileri sunucuya gitmeden şifreler; sunucu yalnızca şifreli bayt görür. Anahtarları kimlikleriyle saklayın ki döndürülebilsinler. Web arayüzü için bir kodek sunucusu kurun; saklama süresini bilinçli seçin.
- Worker'lar durumsuzdur; ölçeklemek için daha fazla worker başlatırsınız. Eşzamanlılık sınırları, düzgün kapatma ve sürümleme, üretimdeki worker'ların üç temel ayarıdır.
- Worker metriklerini `Runtime(telemetry=TelemetryConfig(metrics=PrometheusConfig(...)))` ile Prometheus'a açın; dağıtık izleme için OpenTelemetry, LLM çağrıları için Langfuse ya da LangSmith gibi araçlar kullanılabilir. Langfuse'ta iz kimliğini workflow ve çalıştırma kimliğinden türetirseniz, bir workflow'un bütün activity'leri ve denemeleri tek bir izde toplanır.
- Model nesnelerini bilinçli ayarlarla tek bir fabrikada oluşturun: istek zaman aşımı, kapalı istemci yeniden denemeleri, yedek model ve `stop_reason` denetimi.
- Maliyeti önce ölçün. Kuralların yettiği yerde model kullanmamak, Temporal sayesinde çöken işleri yeniden ödememek, önbellek, toplu işleme ve ölçerek seçilmiş daha küçük modeller başlıca tasarruf yollarıdır.
- Temporal kullanmayan LangGraph uygulamalarında üretim hafızası için PostgreSQL checkpointer'ı kullanılır.

## Alıştırmalar

1. **Anahtar döndürme.** Birden fazla anahtarı kimlikleriyle tanıyan bir `DonerAnahtarliKodek(anahtarlar: dict[str, bytes], guncel: str)` yazın. Yeni veriler güncel anahtarla şifrelensin; eski bir anahtarla şifrelenmiş veriler (örneğin bu bölümdeki `SifrelemeKodegi` ile şifrelenmiş olanlar) çözülebilsin; bilinmeyen bir anahtar kimliği, kimliği içeren açık bir hata versin. Kodek'in `encode`/`decode` metotlarını bir Temporal sunucusu olmadan, doğrudan test edin.
2. **Yapılandırma profilleri.** `[profile.default]` ve `[profile.uretim]` bölümleri olan bir TOML yapılandırma dosyası yazın (`address`, `namespace`, `api_key` alanlarıyla). `ClientConfig.load_client_connect_config(profile=..., config_file=...)` ile iki profili yükleyen bir test yazın. Bir ortam değişkeninin dosyadaki değeri ezdiğini ve API anahtarı verildiğinde TLS'in açıldığını doğrulayın. (Gerçek bir projede API anahtarını dosyaya değil, ortam değişkenine koyardınız; test bu yüzden ortamın dosyayı ezdiğini gösteriyor.)
3. **Yanıt denetimi testleri.** `yaniti_denetle` fonksiyonu için, `response_metadata`'sında farklı `stop_reason` değerleri olan `AIMessage` nesneleri oluşturarak `parametrize`'lı bir test yazın: `end_turn` yanıtı olduğu gibi döndürmeli, `refusal` `ModelReddetti`, `max_tokens` `ValueError` fırlatmalı.

Çözümler: `kod/cozumler/bolum29/`

## Son söz

Bu kitaba `print("Merhaba!")` ile başladınız. Şimdi bir dil modelinin metni anlayıp yazdığı, kodun karar verdiği, insanın onayladığı ve bütün bunların sunucular çökse de günler sürse de sonuna kadar götürüldüğü sistemler kurabiliyorsunuz.

Bu alan çok hızlı değişiyor. Modeller her yıl daha yetenekli, kütüphaneler her ay yeni sürümlerle geliyor. Bu kitaptaki bazı ayrıntılar siz okurken eskimiş olabilir. Ama altta yatan ilkeler kolay eskimez: Modelin çıktısını doğrulanacak bir girdi olarak görmek, kararları açıklanabilir koda vermek, her adımın iki kez çalışabileceğini varsaymak, zamanı ve rastgeleliği kontrol altında tutmak, ölçmeden karar vermemek ve her şeyi test etmek. Yeni bir araçla karşılaştığınızda bu ilkeleri sorun: Aracın kendisi değişse de sorular aynı kalır.

Kolay gelsin.
