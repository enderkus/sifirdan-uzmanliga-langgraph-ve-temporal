# Bölüm 27: LangGraph ve Temporal Birlikte

Kitabın İkinci Kısmı'nda ajanların **ne düşüneceğini ve ne yapacağını** LangGraph ile tarif etmeyi öğrendik. Üçüncü Kısım'da Temporal ile bir işin, ne olursa olsun **sonuna kadar götürülmesini** sağladık. Bu bölümde ikisini birleştiriyoruz: LangGraph ile kurulmuş bir ajanın her adımını Temporal'ın dayanıklılığıyla çalıştıracağız.

Şunları öğreneceksiniz:

- Bir ajanı Temporal üzerinde çalıştırmanın üç yolu ve aralarındaki farklar
- Ajan döngüsünü doğrudan bir Temporal workflow'u olarak yazmak
- Resmî **`temporalio-langgraph`** eklentisiyle bir LangGraph grafını, düğümlerini activity olarak çalıştırarak Temporal'a taşımak
- Bir ajan çalışırken worker çöktüğünde neyin korunduğu, neyin yeniden yapıldığı
- LangGraph'ın `interrupt`'ını Temporal'ın sinyalleri ve zamanlayıcılarıyla birleştirmek

## 27.1 Neden birlikte?

16\. bölümde LangGraph'ın checkpointer'ı sayesinde bir grafın, hata verdikten sonra `invoke(None, yapilandirma)` ile kaldığı yerden sürdürülebildiğini görmüştük. Bu güçlü bir özellik, ama üç eksiği var:

1. **Birinin fark etmesi gerekir.** Süreç çöktüğünde grafı kim, ne zaman sürdürecek? Bunun için yine 21. bölümdeki "süpürge" programlarına ihtiyaç duyarsınız.
2. **Yarıda kalan adım kaybolur.** Checkpointer bir düğüm **bittikten sonra** kayıt alır. Bir dakikadır cevap üreten bir model çağrısının ortasında süreç çökerse o çağrı baştan yapılır; ama en azından bitmiş adımlar tekrarlanmaz. Yeniden deneme, zaman aşımı ve geri çekilme ayarları ise düğüm düzeyinde sınırlıdır.
3. **Uzun beklemeler ve zamanlar.** "Onay 24 saat içinde gelmezse reddet" gibi kuralları LangGraph'ın dışında kurmanız gerekir.

Temporal bu üç eksiği de kapatır. Buna karşılık Temporal, bir ajanın mantığını (durum, mesajlar, araçlar, koşullu kenarlar, alt graflar) tarif etmek için LangGraph kadar zengin bir dil sunmaz. İkisini birleştirmek, her birini en iyi olduğu işte kullanmak demektir.

## 27.2 Üç yol

Bir ajanı Temporal üzerinde çalıştırmanın üç yolu vardır:

1. **Bütün grafı tek bir activity'de çalıştırmak.** En basit yol: Bir activity `graf.ainvoke(...)` çağırır. Temporal yeniden denemeleri, zaman aşımlarını ve görünürlüğü sağlar. Ama çok kaba bir dayanıklılıktır: Ajanın onuncu adımında bir hata olursa activity yeniden denenir ve ajan **baştan** başlar; o ana kadarki bütün model çağrıları yeniden yapılır ve ödenir. Ajan içinde uzun beklemeler de yapılamaz, çünkü activity'ler kısa ömürlü olmalıdır. Kısa, birkaç saniyelik ajanlar için kabul edilebilir.
2. **Ajan döngüsünü elle bir workflow olarak yazmak.** Workflow döngüyü yönetir; her model çağrısı ve her araç çağrısı ayrı bir activity'dir. En ince dayanıklılık budur ve Temporal'ın bütün özellikleri doğrudan kullanılabilir. Ama LangGraph'ın graf yapısından vazgeçersiniz; ajanı Temporal'ın diliyle yeniden yazarsınız.
3. **Resmî eklentiyle LangGraph grafını Temporal'da çalıştırmak.** Grafınızı olduğu gibi kullanırsınız; eklenti her düğümü (sizin seçiminize göre) bir activity olarak ya da doğrudan workflow kodunda çalıştırır. LangGraph'ın ifade gücüyle Temporal'ın dayanıklılığını birleştirir. Bu bölümün ağırlık merkezi bu yol.

Önce ikinci yola kısaca bakalım; çünkü eklentinin perde arkasında yaptığı işi anlamanıza yardımcı olacak.

## 27.3 Elle yazılmış dayanıklı bir ajan

15\. bölümde bir ajan döngüsünü elle yazmıştık: Modeli çağır, araç istiyorsa araçları çalıştır, sonuçları modele geri ver, model son cevabı verene kadar tekrarla. Aynı döngüyü bir Temporal workflow'u olarak yazalım. Araçları, birazdan eklentiyle de kullanacağımız `ajan.py` dosyasından alıyoruz (dosyanın tamamını 27.4'te göreceğiz):

**Dosya:** `kod/bolum27/elle_ajan.py`

```python
"""LangGraph eklentisi olmadan: ajan döngüsünü doğrudan bir Temporal workflow'u olarak yazmak."""
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import ToolMessage, messages_from_dict, messages_to_dict

    from ajan import ARACLAR, GUNLUK

ARAC_SOZLUGU = {arac.name: arac for arac in ARACLAR}


@activity.defn
async def model_cagir(mesajlar: list[dict]) -> dict:
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0).bind_tools(ARACLAR)
    yanit = await model.ainvoke(messages_from_dict(mesajlar))
    return messages_to_dict([yanit])[0]            # mesajlar sözlük olarak taşınıyor


@activity.defn
async def arac_calistir(cagri: dict) -> dict:
    sonuc = await ARAC_SOZLUGU[cagri["name"]].ainvoke(cagri["args"])
    return messages_to_dict([ToolMessage(content=str(sonuc), tool_call_id=cagri["id"])])[0]


@workflow.defn
class ElleAjan:
    @workflow.run
    async def run(self, soru: str) -> str:
        mesajlar = [{"type": "human", "data": {"content": soru, "type": "human"}}]
        for adim in range(1, 11):                                  # en fazla 10 tur
            yanit = await workflow.execute_activity(
                model_cagir, mesajlar, start_to_close_timeout=timedelta(minutes=2),
                retry_policy=RetryPolicy(maximum_attempts=5))
            mesajlar.append(yanit)
            son_mesaj = messages_from_dict([yanit])[0]                # sözlükten yeniden AIMessage
            cagrilar = son_mesaj.tool_calls
            if not cagrilar:
                return son_mesaj.text
            workflow.logger.info("Tur %d: %d araç çağrısı", adim, len(cagrilar))
            # Her araç çağrısı AYRI bir activity: biri başarısız olursa yalnızca o yeniden denenir
            sonuclar = await asyncio.gather(*[
                workflow.execute_activity(arac_calistir, c, start_to_close_timeout=timedelta(seconds=10))
                for c in cagrilar
            ])
            mesajlar.extend(sonuclar)
        return "Adım sınırına ulaşıldı"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="elle-ajan", workflows=[ElleAjan], activities=[model_cagir, arac_calistir]):
        cevap = await client.execute_workflow(ElleAjan.run, "1000 avro ve 1000 sterlin toplam kaç TL eder?",
                                              id="elle-ajan-1", task_queue="elle-ajan")
        print(cevap)
        gecmis = client.get_workflow_handle("elle-ajan-1")
        activityler = [o.activity_task_scheduled_event_attributes.activity_type.name
                       async for o in gecmis.fetch_history_events()
                       if o.HasField("activity_task_scheduled_event_attributes")]
        print(f"\nÇalışan activity'ler: {activityler}")
    GUNLUK.unlink(missing_ok=True)                 # araçların yazdığı günlüğü temizle


if __name__ == "__main__":
    asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Güncel döviz kurlarına göre hesaplama şu şekildedir:

*   **1000 Avro:** 1000 x 46,00 TL = **46.000 TL**
*   **1000 Sterlin:** 1000 x 53,00 TL = **53.000 TL**

Bu iki tutarın toplamı **99.000 TL**'dir.

Çalışan activity'ler: ['model_cagir', 'arac_calistir', 'arac_calistir', 'model_cagir']
```

- **Döngü workflow'da, işler activity'lerde.** `model_cagir` ve `arac_calistir` dış dünyayla konuşan, başarısız olabilen işlerdir; activity olmaları gerekir. Döngünün kendisi, yani "araç istedi mi, ne kadar tur döndük" kararları belirlenimcidir; workflow'da durur. Olay geçmişindeki activity listesi ajanın tam olarak ne yaptığını gösteriyor: model, iki araç (paralel), tekrar model.
- **Mesajlar sözlük olarak taşınıyor.** Temporal'ın varsayılan veri dönüştürücüsü (22. bölüm) LangChain mesajlarını JSON'a çevirebiliyor, ama bir uyarı basıyor ve öbür tarafta mesajın sınıfı kayboluyor: Parametrenin türü belirtilmemişse düz sözlükler, `list[BaseMessage]` diye belirtilmişse sınıfı ve araç çağrıları silinmiş `BaseMessage` nesneleri geliyor. Bunu denediğimde iki durumla da karşılaştım. `messages_to_dict` ve `messages_from_dict` fonksiyonları, mesajın türünü (`human`, `ai`, `tool`) de saklayarak mesajları JSON'a uygun sözlüklere ve geri çevirir. Workflow içinde `messages_from_dict` kullanmak sorun değil: Saf bir dönüşümdür, belirlenimcidir.
- **Her araç çağrısı ayrı bir activity.** Model aynı turda iki araç isterse ikisi paralel çalışır ve her birinin kendi yeniden deneme hakkı olur. Birazdan bu ayrıntının neden önemli olduğunu göreceğiz.
- **Bir adım sınırı.** 14. bölümdeki `recursion_limit`'in karşılığı: Model sonsuza kadar araç istemeye devam ederse döngü on turda durur.

Bu yaklaşım tamamen geçerlidir ve Temporal topluluğunda yaygın olarak kullanılır. Ama ajan büyüdükçe (birden fazla uzman, alt graflar, durum alanları, reducer'lar, `Send` ile paralellik) LangGraph'ın sunduğu yapıları Temporal'ın içinde yeniden icat etmeye başlarsınız. Eklenti tam bu noktada devreye girer.

## 27.4 Resmî eklenti: `temporalio-langgraph`

Temporal'ın LangGraph eklentisi ayrı bir paket olarak kurulur:

```
$ uv add temporalio-langgraph
```

Eklentiyle çalışan bir proje dört dosyadan oluşuyor. 22. bölümdeki düzene çok benzediğini göreceksiniz.

### Grafın tanımı

**Dosya:** `kod/bolum27/ajan.py`

```python
"""LangGraph ajanının tanımı: araçlar, model ve graf. Temporal'dan habersiz, sıradan LangGraph kodu."""
import os
import time
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from temporalio.common import RetryPolicy

GUNLUK = Path("ajan_gunlugu.log")       # hangi işin hangi worker'da yapıldığını kaydediyoruz


def gunluge_yaz(mesaj: str) -> None:
    with GUNLUK.open("a", encoding="utf-8") as dosya:
        dosya.write(f"[{os.environ.get('CALISAN_ADI', 'worker')}] {mesaj}\n")


@tool
def doviz_kuru(para_birimi: str) -> float:
    """Bir para biriminin (USD, EUR, GBP) Türk lirası karşılığını döndürür."""
    gunluge_yaz(f"araç: doviz_kuru({para_birimi})")
    return {"USD": 40.0, "EUR": 46.0, "GBP": 53.0}[para_birimi.upper()]


@tool
def pazar_raporu(sektor: str) -> str:
    """Bir sektör için ayrıntılı pazar raporu hazırlar. Yavaştır."""
    gunluge_yaz(f"araç: pazar_raporu({sektor}) başladı")
    time.sleep(3)                                     # uzun süren bir analiz
    gunluge_yaz(f"araç: pazar_raporu({sektor}) bitti")
    return f"{sektor} sektörü bu yıl %12 büyüdü; ithalat payı %35."


ARACLAR = [doviz_kuru, pazar_raporu]
model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0).bind_tools(ARACLAR)
arac_dugumu = ToolNode(ARACLAR)


async def model_cagir(state: MessagesState) -> dict:
    gunluge_yaz(f"model çağrısı ({len(state['messages'])} mesajla)")
    return {"messages": [await model.ainvoke(state["messages"])]}


async def araclari_calistir(state: MessagesState) -> dict:
    sonuc = await arac_dugumu.ainvoke(state)
    for mesaj in sonuc["messages"]:
        mesaj.id = mesaj.id or str(uuid4())           # yeniden oynatmada değişmeyen kimlikler
    return sonuc


kurucu = StateGraph(MessagesState)
kurucu.add_node("model", model_cagir, metadata={
    "execute_in": "activity",
    "start_to_close_timeout": timedelta(minutes=2),
    "retry_policy": RetryPolicy(initial_interval=timedelta(seconds=2), maximum_attempts=5),
})
kurucu.add_node("araclar", araclari_calistir, metadata={
    "execute_in": "activity",
    "start_to_close_timeout": timedelta(seconds=10),
})
kurucu.add_edge(START, "model")
kurucu.add_conditional_edges("model", tools_condition, {"tools": "araclar", "__end__": "__end__"})
kurucu.add_edge("araclar", "model")
ajan_grafi = kurucu                                   # derlemeyi workflow yapacak
```

Bu dosya neredeyse tamamen sıradan bir LangGraph kodu: 15. bölümdeki araç kullanan ajanın aynısı. Temporal'a özgü tek şey, her düğümün `metadata` parametresi:

- **`"execute_in"`**: Düğümün nerede çalışacağı. `"activity"` derseniz düğüm bir Temporal activity'si olarak çalışır: yeniden denenir, zaman aşımına uğrayabilir, sonucu olay geçmişine kaydedilir. `"workflow"` derseniz düğüm doğrudan workflow kodunda çalışır; o zaman 22. bölümdeki belirlenimcilik kuralları geçerlidir. Model ve araç çağrıları her zaman activity olmalıdır. Bu etiket her düğüm için zorunludur; unutursanız eklenti oluşturulurken `ValueError: Node danisman.model is missing required 'execute_in' in metadata` gibi bir hata alırsınız.
- **Activity seçenekleri**: `start_to_close_timeout`, `retry_policy`, `heartbeat_timeout` gibi, 23. bölümde öğrendiğiniz her seçenek düğümün `metadata`'sına yazılabilir. Model düğümüne cömert bir süre ve geri çekilmeli yeniden deneme verdik; `ChatAnthropic`'in kendi yeniden denemesini de 23. bölümdeki nedenle kapattık (`max_retries=0`).

Dikkat edilecek birkaç nokta daha:

- **Koşullu kenarlar workflow'da çalışır.** `tools_condition` gibi yönlendirme fonksiyonları her zaman workflow kodunda çalışır; bu yüzden belirlenimci olmalıdırlar. Yalnızca durumu okuyan fonksiyonlar (14. bölümdeki gibi) bu koşulu zaten sağlar.
- **Araç düğümünü sarmak.** Hazır `ToolNode`'u, `async def` bir activity düğümünün içinden `ainvoke` ile çağırdık. Eklentinin belgeleri bunu önerir: `ToolNode` doğrudan activity düğümü yapılırsa asenkron araçları çalıştıramaz.
- **Mesaj kimlikleri.** Workflow'a giren ya da bir düğümden kimliksiz dönen mesajlar workflow içinde rastgele bir kimlik alır ve bu kimlik yeniden oynatmada değişir. `ToolNode`'un döndürdüğü araç mesajlarının kimliği yoktur; bu yüzden activity'nin içinde onlara kimlik verdik. Activity'nin sonucu olay geçmişine kaydedildiği için bu rastgele kimlikler yeniden oynatmada değişmez.
- **Derlemeyi workflow yapar.** Dosya grafı derlemeden, `StateGraph` kurucusu olarak dışarı veriyor. Düğüm fonksiyonları da bu modülde, yani içe aktarılabilir bir modülde tanımlı: Eklenti, doğrudan çalıştırılan dosyada (`__main__`) tanımlanmış düğüm fonksiyonlarını kabul etmez.

### Workflow

**Dosya:** `kod/bolum27/ajan_is_akisi.py`

```python
"""Temporal workflow'u: kayıtlı LangGraph grafını dayanıklı biçimde çalıştırır."""
from temporalio import workflow
from temporalio.langgraph import graph

with workflow.unsafe.imports_passed_through():
    from langchain_core.messages import HumanMessage

SISTEM = "Sen bir dış ticaret danışmanısın. Gerektiğinde araçları kullan, kısa ve net yanıt ver."


@workflow.defn
class DanismanAkisi:
    @workflow.run
    async def run(self, soru: str) -> list[str]:
        ajan = graph("danisman").compile()
        sonuc = await ajan.ainvoke({"messages": [
            ("system", SISTEM),
            HumanMessage(content=soru, id=str(workflow.uuid4())),    # belirlenimci mesaj kimliği
        ]})
        return [f"{m.type}: {m.text or 'araç isteği ' + str([c['name'] for c in m.tool_calls])}"
                for m in sonuc["messages"][1:]]
```

Workflow, kayıtlı grafı **adıyla** alıyor: `graph("danisman")`. Grafı derleyip `ainvoke` ile çalıştırıyor. Hepsi bu. Workflow dosyası `ajan.py`'yi hiç içe aktarmıyor; böylece `langchain_anthropic` gibi sağlayıcı paketleri kum havuzuna hiç girmiyor. Eklentinin belgeleri de bunu öneriyor: Modelleri, düğümleri ve grafı workflow'dan ayrı bir modülde tanımlayın; workflow modülü o modülü içe aktarmak zorundaysa içe aktarmayı `workflow.unsafe.imports_passed_through()` bloğuna alın. Aksi hâlde worker `Failed validating workflow` hatasıyla başlamaz.

Kullanıcının mesajına `workflow.uuid4()` ile belirlenimci bir kimlik verdiğimize dikkat edin; yukarıda anlattığımız mesaj kimliği kuralının workflow tarafı.

> **Checkpointer?** Bu workflow'da grafı checkpointer olmadan derledik. Dayanıklılığı artık Temporal'ın olay geçmişi sağlıyor; PostgreSQL ya da SQLite gibi kalıcı checkpointer'lara gerek yok. `interrupt` gibi checkpointer gerektiren özellikler için (27.6) yalnızca `InMemorySaver` kullanılır ve eklenti onun içeriğini yeniden oynatmada olay geçmişinden yeniden kurar.

### Worker ve başlatıcı

**Dosya:** `kod/bolum27/calisan.py`

```python
import asyncio
from datetime import timedelta

from temporalio.client import Client
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Worker

from ajan import ajan_grafi
from ajan_is_akisi import DanismanAkisi

KUYRUK = "danisman-kuyrugu"


def worker_olustur(client: Client) -> Worker:
    eklenti = LangGraphPlugin(
        graphs={"danisman": ajan_grafi},
        default_activity_options={"start_to_close_timeout": timedelta(minutes=1)},
    )
    return Worker(client, task_queue=KUYRUK, workflows=[DanismanAkisi], plugins=[eklenti])


async def main():
    client = await Client.connect("localhost:7233")
    print("Worker çalışıyor.")
    await worker_olustur(client).run()


if __name__ == "__main__":
    asyncio.run(main())
```

Worker'a, workflow'ların kullanacağı bütün grafları içeren **tek bir** `LangGraphPlugin` veriyoruz. Grafların adları (`"danisman"`) workflow'daki `graph(...)` çağrılarıyla eşleşir. `default_activity_options`, `metadata`'sında süre belirtilmemiş activity düğümleri için varsayılan seçeneklerdir. Eklenti, her activity düğümü için `<graf>.<düğüm>` adında (burada `danisman.model` ve `danisman.araclar`) bir activity kaydeder; bunları worker'ın `activities` listesine sizin eklemeniz gerekmez.

**Dosya:** `kod/bolum27/baslat.py`

```python
import asyncio

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from ajan import GUNLUK
from ajan_is_akisi import DanismanAkisi
from calisan import KUYRUK

SORU = "Elektronik sektörünün pazar durumu nedir? Ayrıca 2500 dolar kaç TL eder?"


async def main():
    GUNLUK.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    mesajlar = await client.execute_workflow(
        DanismanAkisi.run, SORU, id="danisman-1", task_queue=KUYRUK,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
    )
    for mesaj in mesajlar:
        print(mesaj)
    print(f"\nGünlük:\n{GUNLUK.read_text(encoding='utf-8')}")
    GUNLUK.unlink()


if __name__ == "__main__":
    asyncio.run(main())
```

Worker'ı bir terminalde, başlatıcıyı diğerinde çalıştırdığınızda:

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
human: Elektronik sektörünün pazar durumu nedir? Ayrıca 2500 dolar kaç TL eder?
ai: araç isteği ['pazar_raporu', 'doviz_kuru']
tool: Elektronik sektörü bu yıl %12 büyüdü; ithalat payı %35.
tool: 40.0
ai: **Elektronik Sektörü Pazar Durumu:**
- Sektör bu yıl **%12 büyüme** gösterdi.
- İthalat payı **%35** seviyesinde.

**Döviz Kuru:**
- **2.500 USD = 100.000 TL** (1 USD = 40 TL)

Günlük:
[worker] model çağrısı (2 mesajla)
[worker] araç: pazar_raporu(Elektronik) başladı
[worker] araç: doviz_kuru(USD)
[worker] araç: pazar_raporu(Elektronik) bitti
[worker] model çağrısı (5 mesajla)
```

Ajan iki aracı aynı turda istedi, araçlar çalıştı ve model son cevabı verdi. Günlükte görüldüğü gibi iki model çağrısı yapıldı. Web arayüzünde `danisman-1` workflow'unu açarsanız, her düğümün bir activity olarak (`danisman.model`, `danisman.araclar`, `danisman.model`) olay geçmişinde yer aldığını, girdilerini ve çıktılarını görebilirsiniz. Bir ajanın her adımının bu şekilde kalıcı ve incelenebilir olması, üretimde hata ayıklarken paha biçilmezdir.

## 27.5 Çökme deneyi: Ajan versiyonu

22\. bölümdeki deneyi şimdi ajanla tekrarlayalım. Ajan yavaş `pazar_raporu` aracını çalıştırırken worker'ı öldüreceğiz:

**Dosya:** `kod/bolum27/cokme_deneyi.py`

```python
"""Deney: Ajan yavaş bir aracı çalıştırırken worker'ı öldürüyoruz."""
import asyncio
import os
import signal
import subprocess
import sys

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from ajan import GUNLUK
from ajan_is_akisi import DanismanAkisi
from baslat import SORU
from calisan import KUYRUK


def worker_baslat(ad: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "calisan.py"], env={**os.environ, "CALISAN_ADI": ad},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    GUNLUK.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    worker_a = worker_baslat("worker-A")
    tutamac = await client.start_workflow(
        DanismanAkisi.run, SORU, id="danisman-cokme", task_queue=KUYRUK,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
    )
    while not (GUNLUK.exists() and ") başladı" in GUNLUK.read_text(encoding="utf-8")):
        await asyncio.sleep(0.1)
    worker_a.send_signal(signal.SIGKILL)
    worker_a.wait()
    print("worker-A, pazar raporu hazırlanırken öldürüldü.")

    worker_b = worker_baslat("worker-B")
    try:
        mesajlar = await tutamac.result()
    finally:
        worker_b.send_signal(signal.SIGINT)
        worker_b.wait()
    print(f"Ajanın son cevabı {len(mesajlar[-1])} karakter.\n\nGünlük:\n{GUNLUK.read_text(encoding='utf-8')}")
    GUNLUK.unlink()


if __name__ == "__main__":
    asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
worker-A, pazar raporu hazırlanırken öldürüldü.
Ajanın son cevabı 550 karakter.

Günlük:
[worker-A] model çağrısı (2 mesajla)
[worker-A] araç: pazar_raporu(elektronik) başladı
[worker-A] araç: doviz_kuru(USD)
[worker-B] araç: pazar_raporu(elektronik) başladı
[worker-B] araç: doviz_kuru(USD)
[worker-B] araç: pazar_raporu(elektronik) bitti
[worker-B] model çağrısı (5 mesajla)
```

Günlüğü dikkatle okuyalım:

- **İlk model çağrısı tekrarlanmadı.** worker-A'da yapılan model çağrısının sonucu (hangi araçların isteneceği) olay geçmişindeydi. worker-B workflow'u yeniden oynatırken bu sonucu geçmişten okudu. Gerçek bir uygulamada bu, belki on binlerce tokenlık bir isteğin **yeniden ödenmemesi** demektir. Uzun süren bir araştırma ajanında, onlarca model çağrısından sonra yaşanan bir çökmede tasarruf çok daha büyüktür.
- **Araç düğümü baştan çalıştı.** `araclar` düğümü tek bir activity'dir; içinde iki araç çalışıyordu. worker-A öldüğünde activity tamamlanmamıştı. `start_to_close_timeout` (10 saniye) dolunca Temporal activity'yi worker-B'de yeniden denedi ve iki araç **birlikte** yeniden çalıştı. `doviz_kuru` worker-A'da başarıyla bitmiş olmasına rağmen ikinci kez çağrıldı.

İkinci gözlem, eklentiyle çalışırken akılda tutulması gereken bir tasarım kuralını ortaya koyuyor: **Dayanıklılığın birimi düğümdür.** Bir düğümün içinde yapılan her şey, düğüm yarıda kalırsa yeniden yapılır. 22. bölümde activity'ler için söylediğimiz "en az bir kez" kuralı, burada her düğüm için geçerlidir. Bunun üç sonucu var:

1. **Araçlar eşgüdümlü olmalı.** Kur sorgulamak gibi yalnızca okuyan araçlarda tekrar zararsızdır. Para gönderen, e-posta atan ya da kayıt oluşturan araçlarda 22. bölümdeki eşgüdüm anahtarı tekniğini kullanın.
2. **Pahalı ya da yan etkili işleri ayrı düğümlere koyun.** Bir düğümde hem uzun bir model çağrısı hem de yan etkili bir işlem varsa, ikisini iki düğüme bölmek, birinin başarısızlığının diğerini tekrarlatmasını önler.
3. **Gerekirse aracı başına bir activity.** 27.3'teki elle yazılmış ajanda her araç ayrı bir activity'ydi; birinin yeniden denenmesi diğerini etkilemiyordu. Eklentiyle aynı inceliği, 19. bölümdeki `Send` ile her araç çağrısını ayrı bir düğüm çalıştırmasına göndererek elde edebilirsiniz.

## 27.6 İnsan onayı: `interrupt` ile sinyaller buluşuyor

17\. bölümde `interrupt` ile insan onayı bekleyen ajanlar kurduk; 24. bölümde Temporal'da sinyaller, sorgular ve zaman sınırlı beklemelerle bir onay akışı yazdık. Şimdi ikisini birleştiriyoruz: Ajanın içindeki onay adımı LangGraph'ın `interrupt`'ını kullanıyor; workflow ise bu kesintiyi bir sinyalle cevaplıyor ve 24 saatlik bir süre sınırı uyguluyor.

Önce graf: Serbest metin bir transfer talebinden alıcıyı ve tutarı çıkaran, onay isteyen ve onaya göre transferi yapan ya da reddeden bir akış:

**Dosya:** `kod/bolum27/transfer_grafi.py`

```python
"""İnsan onaylı para transferi ajanı (LangGraph). Onay adımı interrupt kullanıyor."""
from datetime import timedelta
from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field


class Durum(TypedDict, total=False):
    talep: str
    alici: str
    tutar: float
    karar: str
    sonuc: str


class TransferBilgisi(BaseModel):
    alici: str = Field(description="Paranın gönderileceği kişinin adı")
    tutar: float = Field(description="TL cinsinden tutar")


async def talebi_coz(state: Durum) -> Durum:                     # activity: LLM çağrısı
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0)
    bilgi = await model.with_structured_output(TransferBilgisi, method="json_schema").ainvoke(state["talep"])
    return {"alici": bilgi.alici, "tutar": bilgi.tutar}


def onay_iste(state: Durum) -> Durum:                              # workflow'da: insan onayı
    karar = interrupt(f"{state['alici']} adlı kişiye {state['tutar']:.0f} TL gönderilsin mi? (evet/hayır)")
    return {"karar": karar}


def yonlendir(state: Durum) -> Literal["transfer_yap", "reddet"]:
    return "transfer_yap" if state["karar"].strip().lower() == "evet" else "reddet"


async def transfer_yap(state: Durum) -> Durum:                     # activity: bankaya istek
    return {"sonuc": f"{state['tutar']:.0f} TL {state['alici']} hesabına gönderildi"}


def reddet(state: Durum) -> Durum:
    return {"sonuc": f"Transfer yapılmadı (karar: {state['karar']})"}


AKTIVITE = {"execute_in": "activity", "start_to_close_timeout": timedelta(minutes=1)}
kurucu = StateGraph(Durum)
kurucu.add_node("talebi_coz", talebi_coz, metadata=AKTIVITE)
kurucu.add_node("onay_iste", onay_iste, metadata={"execute_in": "workflow"})
kurucu.add_node("transfer_yap", transfer_yap, metadata=AKTIVITE)
kurucu.add_node("reddet", reddet, metadata={"execute_in": "workflow"})
kurucu.add_edge(START, "talebi_coz")
kurucu.add_edge("talebi_coz", "onay_iste")
kurucu.add_conditional_edges("onay_iste", yonlendir)
kurucu.add_edge("transfer_yap", END)
kurucu.add_edge("reddet", END)
transfer_grafi = kurucu
```

`onay_iste` ve `reddet` düğümleri `execute_in: "workflow"` ile işaretlendi: Dış dünyaya dokunmuyorlar, yalnızca durumu okuyup yazıyorlar. Model çağrısı yapan `talebi_coz` ve bankaya istek gönderen `transfer_yap` ise activity.

Sonra workflow ve onu çalıştıran program:

**Dosya:** `kod/bolum27/onayli_transfer.py`

```python
"""LangGraph'ın interrupt'ı ile Temporal'ın sinyal ve zamanlayıcılarını birleştiren workflow."""
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.langgraph import LangGraphPlugin, graph
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    from transfer_grafi import transfer_grafi

KUYRUK = "transfer-kuyrugu"


@dataclass
class TransferTalebi:
    metin: str
    onay_suresi_sn: float = 24 * 3600


@workflow.defn
class OnayliTransfer:
    def __init__(self) -> None:
        self.soru: str | None = None
        self.cevap: str | None = None

    @workflow.query
    def bekleyen_soru(self) -> str | None:
        return self.soru

    @workflow.signal
    def cevap_ver(self, cevap: str) -> None:
        self.cevap = cevap

    @workflow.run
    async def run(self, talep: TransferTalebi) -> str:
        ajan = graph("transfer").compile(checkpointer=InMemorySaver())
        yapilandirma = {"configurable": {"thread_id": workflow.info().workflow_id}}

        sonuc = await ajan.ainvoke({"talep": talep.metin}, yapilandirma)
        while "__interrupt__" in sonuc:                            # graf bir insan cevabı bekliyor
            self.soru, self.cevap = sonuc["__interrupt__"][0].value, None
            try:
                await workflow.wait_condition(lambda: self.cevap is not None,
                                              timeout=timedelta(seconds=talep.onay_suresi_sn))
            except asyncio.TimeoutError:
                self.cevap = "zaman aşımı"                          # süre dolarsa güvenli varsayılan
            self.soru = None
            sonuc = await ajan.ainvoke(Command(resume=self.cevap), yapilandirma)
        return sonuc["sonuc"]


async def soruyu_bekle(tutamac) -> str:
    while (soru := await tutamac.query(OnayliTransfer.bekleyen_soru)) is None:
        await asyncio.sleep(0.3)
    return soru


async def main():
    client = await Client.connect("localhost:7233")
    eklenti = LangGraphPlugin(graphs={"transfer": transfer_grafi})
    async with Worker(client, task_queue=KUYRUK, workflows=[OnayliTransfer], plugins=[eklenti]):
        for kimlik, metin, cevap, sure in [
            ("transfer-1", "Annem Fatma Yılmaz'a 2500 lira gönder lütfen", "evet", 24 * 3600),
            ("transfer-2", "Mehmet Kaya'ya 40 bin TL yolla", None, 3),       # kimse cevap vermiyor
        ]:
            tutamac = await client.start_workflow(
                OnayliTransfer.run, TransferTalebi(metin, sure), id=kimlik, task_queue=KUYRUK,
                id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
            print(f"{kimlik} soruyor: {await soruyu_bekle(tutamac)}")
            if cevap:
                await tutamac.signal(OnayliTransfer.cevap_ver, cevap)
                print(f"  kullanıcı: {cevap}")
            print(f"  sonuç: {await tutamac.result()}")


if __name__ == "__main__":
    asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
transfer-1 soruyor: Fatma Yılmaz adlı kişiye 2500 TL gönderilsin mi? (evet/hayır)
  kullanıcı: evet
  sonuç: 2500 TL Fatma Yılmaz hesabına gönderildi
transfer-2 soruyor: Mehmet Kaya adlı kişiye 40000 TL gönderilsin mi? (evet/hayır)
  sonuç: Transfer yapılmadı (karar: zaman aşımı)
```

Workflow'un yaptığı iş 17. bölümdeki istemci kodunun dayanıklı hâli:

1. Grafı `InMemorySaver` ile derleyip çalıştırıyor. `thread_id` olarak workflow kimliğini kullanmak doğal bir seçim.
2. Sonuçta `__interrupt__` varsa, graf bir insan cevabı bekliyor demektir. Workflow kesintinin değerini (soruyu) bir özellikte saklıyor; dışarıdan `bekleyen_soru` sorgusuyla okunabiliyor. Bir web arayüzü bu sorguyla kullanıcıya onay ekranını gösterebilir.
3. `wait_condition` ile ya cevap sinyali gelene ya da süre dolana kadar bekliyor. Bu bekleme günler sürebilir; worker'lar yeniden başlasa bile workflow beklemeye devam eder (24. bölüm).
4. Cevabı `Command(resume=...)` ile grafa veriyor ve graf kaldığı yerden devam ediyor. Süre dolarsa "zaman aşımı" cevabı veriliyor ve `yonlendir` fonksiyonu bunu ret olarak yorumluyor: güvenli varsayılan.

İkinci talepte kimse cevap vermedi; üç saniyelik süre dolunca transfer yapılmadı. Gerçek uygulamada bu süre 24 saat olurdu ve 26. bölümde öğrendiğiniz zaman atlamalı testlerle saniyeler içinde test edilebilirdi.

Eklentinin belgelerinde `interrupt` için iki kural var: Bir activity düğümünde birden fazla `interrupt` çağrısı yapmayın (bir düğümde birden fazla soru sormanız gerekiyorsa o düğümü `execute_in: "workflow"` yapın ya da soruları ayrı düğümlere bölün) ve kesintileri teker teker, `Command(resume=deger)` biçiminde düz bir değerle sürdürün. Örneğimiz ikisine de uyuyor.

## 27.7 Diğer özellikler

Eklentinin, burada ayrıntılı göstermediğimiz ama bilmeniz gereken birkaç özelliği daha var:

- **Functional API.** 19. bölümdeki `@entrypoint` ve `@task` ile yazılmış iş akışları da desteklenir: `LangGraphPlugin(entrypoints={...}, tasks=[...], activity_options={...})`. Görevler modül düzeyinde tanımlanmalıdır.
- **Çalışma bağlamı.** 16. bölümdeki `Runtime[Baglam]` ile düğümlere verilen bağlam (kullanıcı kimliği gibi) activity düğümlerine de ulaşır. Bağlam sınıfı `context_schema` olarak bildirilmeli ve içe aktarılabilir bir modülde tanımlanmalıdır.
- **Continue-as-new.** Uzun ömürlü ajanlarda (25. bölüm) `temporalio.langgraph.cache()`, o ana kadar çalışmış activity düğümlerinin sonuçlarını verir; bunu `continue_as_new` ile yeni çalıştırmaya taşıyıp `graph(ad, cache=...)` ile verirseniz, aynı girdiyle tekrar çağrılan düğümler yeniden çalışmaz.
- **Hata işleyicileri.** `set_node_defaults(error_handler=...)` ile tanımlanan varsayılan hata işleyicisi, bir activity düğümü Temporal'ın bütün yeniden denemelerini tükettikten sonra çalışır.
- **Özetler.** Düğümlerin `metadata`'sına `summary` ya da `summary_fn` eklerseniz, web arayüzünde her adımın yanında okunabilir bir açıklama görünür.
- **Akış.** Düğümlerin `get_stream_writer()` ile yazdıkları bir workflow akışına yayımlanabilir; bu özellik şimdilik deneysel.

## 27.8 Hangi yol, ne zaman?

| | Tek activity'de graf | Elle workflow | Eklenti |
|---|---|---|---|
| Kurulum zahmeti | En az | Orta | Az |
| Çökmede kaybedilen iş | Bütün ajan çalıştırması | Yalnızca yarıda kalan çağrı | Yalnızca yarıda kalan düğüm |
| LangGraph özellikleri (durum, reducer, alt graf, `Send`, `interrupt`) | Var | Yok; yeniden yazılır | Var |
| Uzun beklemeler, sinyaller, zamanlayıcılar | Yok | Var | Var |
| Uygun olduğu durum | Kısa, ucuz, yan etkisiz ajanlar | Basit döngülü ajanlar; LangGraph kullanılmayan projeler | LangGraph ile yazılmış, uzun süren ya da kritik ajanlar |

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `ValueError: Node ... is missing required 'execute_in' in metadata` | Bir düğüme çalışma yeri etiketi verilmemiş | Her düğüme `metadata={"execute_in": "activity"}` ya da `"workflow"` |
| Worker başlamıyor: `Failed validating workflow`, altında `RestrictedWorkflowAccessError` | Workflow modülü sağlayıcı paketlerini (ör. `langchain_anthropic`) doğrudan içe aktarıyor | Grafı ayrı bir modülde tanımlayın; workflow'da `graph(ad)` kullanın ya da içe aktarmayı `imports_passed_through()` içine alın |
| Workflow takıldı: `Activity must have start_to_close_timeout or schedule_to_close_timeout` | Activity düğümü için süre yok | Düğümün `metadata`'sına ya da `default_activity_options`'a süre ekleyin |
| Araç düğümünde `NotImplementedError: StructuredTool does not support sync invocation` | `ToolNode` doğrudan activity düğümü yapılmış ve asenkron bir araç var | `ToolNode`'u `async def` bir düğümün içinde `ainvoke` ile çağırın |
| Yeniden oynatmadan sonra mesaj silme/değiştirme çalışmıyor | Mesajlar workflow içinde rastgele kimlik aldı | Mesajlara `workflow.uuid4()` ile (workflow'da) ya da activity içinde kimlik verin |
| Bir çökmeden sonra bir araç iki kez çalıştı | Dayanıklılığın birimi düğümdür; yarıda kalan düğüm baştan çalışır | Araçları eşgüdümlü yazın; yan etkili işleri ayrı düğümlere bölün |
| Eklenti, `__main__`'deki düğüm fonksiyonlarını reddediyor | Düğümler doğrudan çalıştırılan dosyada tanımlı | Grafı içe aktarılabilir bir modüle taşıyın |
| Elle yaklaşımda activity'ye verilen mesajlar öbür tarafta sözlük ya da sınıfsız `BaseMessage` olarak geliyor; "use pydantic_data_converter" uyarısı | Varsayılan dönüştürücü mesajın sınıfını saklamıyor | `messages_to_dict` / `messages_from_dict` |

## Özet

- LangGraph ajanın mantığını, Temporal o mantığın dayanıklı biçimde uygulanmasını sağlar. Birlikte kullanıldıklarında çöküşler fark edilir ve kendiliğinden toparlanır, bitmiş model çağrıları yeniden ödenmez, uzun beklemeler ve süre sınırları doğal biçimde yazılır.
- Üç yol vardır: bütün grafı tek bir activity'de çalıştırmak (kaba), ajan döngüsünü elle workflow olarak yazmak (ince ama LangGraph'sız) ve resmî eklentiyle grafın düğümlerini activity olarak çalıştırmak.
- Eklentide her düğüm `execute_in` ile etiketlenir; activity seçenekleri düğümün `metadata`'sına yazılır; yönlendirme fonksiyonları workflow'da çalışır ve belirlenimci olmalıdır. Graf ayrı bir modülde tanımlanır, workflow onu `graph(ad)` ile alır, worker tek bir `LangGraphPlugin` ile kurulur.
- Mesajlara belirlenimci kimlikler verin; `ToolNode`'u asenkron bir düğümün içinde çağırın; checkpointer olarak yalnızca `InMemorySaver` kullanın.
- Dayanıklılığın birimi düğümdür: Yarıda kalan düğüm baştan çalışır. Araçları eşgüdümlü yazın, yan etkili işleri ayrı düğümlere ayırın.
- `interrupt` ile durdurulan bir graf, workflow içinde bir sinyalle ve `wait_condition`'ın süre sınırıyla sürdürülebilir; bekleyen soru bir sorguyla dışarıya açılır.

## Alıştırmalar

1. **Araç başına bir düğüm.** `ajan.py`'deki grafı, model aynı turda birden fazla araç istediğinde her araç çağrısını `Send` ile ayrı bir `tek_arac` düğümüne gönderecek şekilde değiştirin (19. bölüm). Çökme deneyini yeniden çalıştırıp `doviz_kuru`'nun artık tekrar çalışmadığını gösterin. (İpucu: `tek_arac` düğümünün durumu, araç çağrısını içeren küçük bir sözlük olabilir; araç mesajları `add_messages` reducer'ıyla ana duruma eklenir.)
2. **Onay süresinin testi.** 26. bölümdeki zaman atlamalı test ortamını kullanarak `OnayliTransfer` workflow'unu 24 saatlik gerçek süresiyle test edin: (a) cevap gelmezse transferin yapılmadığını, (b) 23 saat sonra gelen "evet" cevabının kabul edildiğini doğrulayın. `talebi_coz` düğümü bir model çağırdığı için testte bir dil modeline ihtiyaç duyacaksınız; bunun yerine, aynı yapıda ama `talebi_coz`'un sabit bir sonuç döndürdüğü bir test grafı kurup eklentiye onu kaydedin.
3. **Bağlam.** `DanismanAkisi`'na müşteri adını taşıyan bir bağlam ekleyin (`@dataclass class Musteri: ad: str`, ayrı bir modülde). Model düğümü, sistem mesajına "Müşterinin adı: ..." satırını `runtime.context.ad` ile eklesin. Grafı `context_schema=Musteri` ile kurup workflow'da `ainvoke(..., context=Musteri("Deniz"))` ile çağırın ve modelin cevabında adın kullanıldığını gözlemleyin.
4. **Elle ajana sinyalle müdahale.** 27.3'teki `ElleAjan`'a bir `durdur` sinyali ekleyin: Sinyal geldiğinde ajan, o anki turu bitirdikten sonra yeni bir model çağrısı yapmadan "Kullanıcı tarafından durduruldu" diye bitsin. Ayrıca kaç tur döndüğünü gösteren bir `tur_sayisi` sorgusu ekleyin.

Çözümler: `kod/cozumler/bolum27/`
