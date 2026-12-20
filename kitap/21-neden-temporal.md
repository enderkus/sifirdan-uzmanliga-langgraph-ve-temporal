# Bölüm 21: Dayanıklı Yürütme: Neden Temporal?

Kitabın İkinci Kısmı'nda ajanlar kurduk, onlara hafıza verdik, insan onayıyla durdurup sürdürdük. LangGraph'ın checkpointer'ı her adımdan sonra durumu kaydettiği için, bir hata olduğunda grafı kaldığı yerden devam ettirebildik (16. bölüm). Peki bu, gerçek dünyada yeterli mi?

Şöyle bir senaryo düşünün: Bir araştırma ajanı, bir müşterinin isteğiyle 200 kaynağı tarayıp rapor hazırlıyor. İş iki saat sürüyor. Bir saat elli dakika sonra sunucuya yeni bir sürüm yükleniyor ve süreç yeniden başlıyor. Ya da ödeme servisi bir dakikalığına cevap vermiyor. Ya da ajanın, bir yöneticinin onayını üç gün beklemesi gerekiyor. Kim, hangi makinede, neyi, ne zaman sürdürecek? Çöken bir süreci kim fark edip yeniden başlatacak? Yarıda kalan bir ödeme tekrar mı yapılacak?

Kitabın Üçüncü Kısmı bu sorulara cevap veren bir sistemi, **Temporal**'ı anlatıyor. Bu bölümde şunları öğreneceksiniz:

- Uzun süren, çok adımlı işlerde neden sıradan kodun yetmediği
- **Dayanıklı yürütme** (durable execution) kavramı
- Temporal'ın parçaları: sunucu, worker, workflow, activity, görev kuyruğu
- Temporal'ın bir çöküşten nasıl "kaldığı yerden" devam ettiği: olay geçmişi ve yeniden oynatma
- Temporal ile LangGraph'ın birbirini nasıl tamamladığı
- Temporal'ı kurup ilk workflow'u çalıştırmak

## 21.1 Sorun: Yarıda kalan işler

Basit bir e-ticaret siparişiyle başlayalım: Karttan para çek, stoktan ürün ayır, kargoya ver. Üç adım, üç fonksiyon çağrısı. Peki program ikinci ile üçüncü adım arasında çökerse?

**Dosya:** `kod/bolum21/siparis_duz.py`

```python
import json
from pathlib import Path

HESAP_DOKUMU = Path("hesap_dokumu.json")       # bankanın kayıtlarını taklit ediyor


def karttan_cek(siparis_no: str, tutar: float) -> None:
    kayitlar = json.loads(HESAP_DOKUMU.read_text()) if HESAP_DOKUMU.exists() else []
    kayitlar.append({"siparis": siparis_no, "tutar": tutar})
    HESAP_DOKUMU.write_text(json.dumps(kayitlar))
    print(f"  karttan {tutar} TL çekildi")


def stok_ayir(siparis_no: str) -> None:
    print("  stok ayrıldı")


def kargoya_ver(siparis_no: str, sunucu_coksun: bool) -> None:
    if sunucu_coksun:
        raise SystemExit("  !!! sunucu çöktü (elektrik kesildi, bellek doldu, yeni sürüm yüklendi...)")
    print("  kargoya verildi")


def siparisi_isle(siparis_no: str, sunucu_coksun: bool = False) -> None:
    karttan_cek(siparis_no, 750.0)
    stok_ayir(siparis_no)
    kargoya_ver(siparis_no, sunucu_coksun)
    print("  sipariş tamamlandı")


HESAP_DOKUMU.unlink(missing_ok=True)
print("1. deneme:")
try:
    siparisi_isle("S-1001", sunucu_coksun=True)
except SystemExit as e:
    print(e)

print("2. deneme (program yeniden başlatıldı, sipariş baştan işleniyor):")
siparisi_isle("S-1001")

print(f"\nHesap dökümü: {json.loads(HESAP_DOKUMU.read_text())}")
HESAP_DOKUMU.unlink()
```

*Çıktı:*

```text
1. deneme:
  karttan 750.0 TL çekildi
  stok ayrıldı
  !!! sunucu çöktü (elektrik kesildi, bellek doldu, yeni sürüm yüklendi...)
2. deneme (program yeniden başlatıldı, sipariş baştan işleniyor):
  karttan 750.0 TL çekildi
  stok ayrıldı
  kargoya verildi
  sipariş tamamlandı

Hesap dökümü: [{'siparis': 'S-1001', 'tutar': 750.0}, {'siparis': 'S-1001', 'tutar': 750.0}]
```

Program yeniden başlatıldığında neyin yapıldığını hatırlamıyor; siparişi baştan işliyor ve müşterinin kartından iki kez para çekiyor. "Çökme" burada `SystemExit` ile taklit edildi, ama gerçek hayatta bunun onlarca sebebi vardır: elektrik kesintisi, belleğin dolması, sunucuya yeni sürüm yüklenmesi, bir bulut makinesinin kapatılması, ağın kopması...

Bunu düzeltmeye çalışalım. Ne gerekir?

1. **Her adımdan sonra ilerlemeyi kalıcı olarak kaydetmek**: Bir veritabanına "S-1001: ödeme alındı, stok ayrıldı" yazmak ve yeniden başlarken buna bakmak.
2. **Yeniden denemek**: Kargo servisi bir anlığına cevap vermediyse birkaç saniye sonra tekrar denemek; ama sonsuza kadar değil, ve her seferinde biraz daha uzun bekleyerek.
3. **Zaman aşımları**: Kargo servisi hiç cevap vermezse ne kadar bekleneceğini belirlemek.
4. **Çöken süreçleri fark etmek**: Yarıda kalmış siparişleri bulup birinin onları sürdürmesini sağlamak. Bunun için genellikle düzenli çalışan bir "süpürge" programı yazılır.
5. **Zamanlayıcılar**: "Ödeme 30 dakika içinde onaylanmazsa siparişi iptal et" ya da "üç gün sonra müşteriye hatırlatma gönder" gibi kurallar. Program üç gün boyunca açık kalamayacağına göre, bu bekleme de veritabanında tutulmalı.
6. **Görünürlük**: "Şu anda hangi siparişler hangi adımda bekliyor?" sorusuna cevap verebilmek.
7. **Ölçeklenme**: Binlerce sipariş, birden fazla sunucu. Aynı siparişi iki sunucunun aynı anda işlemediğinden emin olmak.

Bu listenin her maddesi ayrı bir proje. Üstelik bu altyapı kodu, asıl işi anlatan üç satırlık kodu kat kat aşar ve onu okunmaz hâle getirir. Çoğu ekip bunu her proje için yeniden, her seferinde biraz farklı hatalarla yazar.

## 21.2 Dayanıklı yürütme

**Dayanıklı yürütme** (durable execution), bu sorunlara tek bir cevap veren bir yaklaşımdır: Kodunuzu, sanki **hiç çökmeyen bir bilgisayarda** çalışıyormuş gibi yazarsınız. Programın çalıştığı makine kapansa bile, iş başka bir makinede tam kaldığı yerden devam eder. Değişkenlerin değerleri, döngünün kaçıncı turunda olduğunuz, hangi adımların tamamlandığı, hiçbiri kaybolmaz. Kodunuzda `await asyncio.sleep(3 * 24 * 3600)` yazıp üç gün bekleyebilirsiniz; bu sürede sunucuyu kapatıp açsanız bile bekleme doğru zamanda biter.

**Temporal**, dayanıklı yürütme sağlayan, açık kaynaklı bir platformdur. Uber'in iş akışı motoru Cadence'ı geliştiren mühendisler tarafından ortaya çıkarıldı ve bugün ödeme sistemlerinden yapay zekâ ajanlarına kadar pek çok kritik sistemde kullanılıyor. Kendi sunucunuzda çalıştırabilir ya da yönetilen hizmeti (Temporal Cloud) kullanabilirsiniz. Python, Go, Java, TypeScript, .NET ve başka diller için kütüphaneleri vardır; bu kitapta Python kütüphanesini kullanacağız.

## 21.3 Temporal'ın parçaları

Temporal ile çalışırken karşılaşacağınız kavramlar şunlar:

- **Workflow** (iş akışı): İşin adımlarını ve sırasını tarif eden kod. "Önce ödemeyi al, sonra stoku ayır, sonra kargoya ver; ödeme başarısız olursa siparişi iptal et." Workflow kodu, dayanıklı yürütmenin uygulandığı koddur: Çöküşlerden etkilenmez, günlerce, hatta aylarca sürebilir. Bir workflow'un her bir çalıştırmasına **workflow çalıştırması** (workflow execution) denir ve her birinin benzersiz bir **workflow kimliği** (workflow ID) vardır.
- **Activity** (aktivite): Dış dünyayla ilgili, başarısız olabilecek tek bir iş. Bir API'yi çağırmak, veritabanına yazmak, e-posta göndermek, **bir dil modeline istek atmak**. Activity'ler başarısız olduğunda Temporal onları sizin belirlediğiniz kurallara göre otomatik olarak yeniden dener.
- **Temporal Service** (Temporal sunucusu): Bütün workflow çalıştırmalarının kaydını tutan, kimin ne yapacağını koordine eden merkezi sistem. Sizin kodunuzu **çalıştırmaz**; yalnızca neyin yapılması gerektiğini bilir ve kaydeder.
- **Worker** (işçi): Sizin workflow ve activity kodunuzu çalıştıran süreç. Sunucuya bağlanır, "yapılacak bir iş var mı?" diye sorar, varsa işi yapar ve sonucu sunucuya bildirir. Aynı anda birden fazla worker çalıştırabilirsiniz; bunlar farklı makinelerde olabilir. Bir worker çökerse iş, bir başkası tarafından devralınır.
- **Task Queue** (görev kuyruğu): Sunucu ile worker'lar arasındaki buluşma noktası. Bir workflow başlatırken hangi kuyruğa gideceğini söylersiniz; o kuyruğu dinleyen worker'lar işi alır.
- **Client** (istemci): Workflow başlatan, durumunu soran ya da ona mesaj gönderen program. Bir web sunucusu, bir komut satırı aracı ya da bir test olabilir.

Bunları bir restoran mutfağına benzetebilirsiniz. Garson (client) siparişi alır ve sipariş fişini mutfaktaki askıya (görev kuyruğu) asar. Şefin defteri (Temporal sunucusu) hangi masanın hangi yemeğinin hangi aşamada olduğunu kaydeder. Aşçılar (worker'lar) askıdan fiş alıp yemekleri hazırlar. Bir aşçı vardiyanın ortasında eve gitmek zorunda kalırsa, defter sayesinde başka bir aşçı yemeğe kaldığı yerden devam eder; zaten pişmiş olan sosu yeniden yapmaz.

```
   Client                  Temporal sunucusu                  Worker(lar)
 (başlatıcı)          (olay geçmişi, görev kuyrukları)    (sizin kodunuz)
      |                            |                              |
      |-- "SiparisAkisi'nı -------->|                              |
      |    başlat"                 |<------ "iş var mı?" ----------|
      |                            |------- workflow görevi ------>|
      |                            |<------ "karttan_cek'i --------|
      |                            |         çalıştır"             |
      |                            |------- activity görevi ------>|
      |                            |<------ sonuç: ODEME-1001 -----|
      |                            |        ...                    |
      |<-- sonuç ------------------|                              |
```

## 21.4 Temporal nasıl hatırlar? Olay geçmişi ve yeniden oynatma

Temporal'ın bir çöküşten sonra "kaldığı yerden" nasıl devam ettiğini anlamak, onu doğru kullanmanın anahtarıdır.

Bir workflow çalışırken, sunucu olan biten her şeyi sırayla bir **olay geçmişine** (event history) kaydeder: "workflow başladı", "karttan_cek activity'si planlandı", "karttan_cek tamamlandı, sonucu ODEME-1001", "stok_ayir planlandı"... Geçmiş yalnızca eklenerek büyür; bir kez yazılan olay değişmez.

Bir worker çöktüğünde ve iş başka bir worker'a geçtiğinde, yeni worker workflow kodunu **baştan çalıştırır**. Ama bu sefer, kod bir activity çağırmak istediğinde Temporal geçmişe bakar: "Bu activity zaten tamamlanmış, sonucu da şu." Activity yeniden çalıştırılmaz; kayıtlı sonucu döndürülür. Kod, geçmişte kaydedilmiş son noktaya böylece birkaç milisaniyede ulaşır ve oradan itibaren gerçekten çalışmaya devam eder. Bu işleme **yeniden oynatma** (replay) denir.

Satranç notasyonu iyi bir benzetmedir. Bir maçın hamleleri "1. e4 e5 2. Af3 Ac6..." diye kaydedilmişse, tahtayı devirseniz bile hamleleri sırayla yeniden oynayarak taşları tam olarak aynı konuma getirebilirsiniz. Sonra maça kaldığı yerden devam edersiniz.

19\. bölümdeki Functional API'yi hatırlıyorsanız bu fikir size tanıdık gelecek: "Kodu baştan çalıştır, ama tamamlanmış adımların sonuçlarını kayıttan oku." Temporal bu fikri sistemin temeline koyar ve çok daha ileri götürür: zamanlayıcılar, dış mesajlar, alt iş akışları, hepsi olay geçmişinin bir parçasıdır.

### Bunun bir bedeli var: Belirlenimcilik

Yeniden oynatmanın çalışması için workflow kodunun, aynı geçmişle her çalıştırıldığında **aynı kararları vermesi** gerekir. Satranç benzetmesine dönersek: Hamleleri yeniden oynarken biri "bu sefer 2. hamlede atı değil fili oynayalım" derse, kayıt artık tahtadaki durumla uyuşmaz.

Bu yüzden workflow kodu **belirlenimci** (deterministic) olmalıdır. Pratikte bu şu anlama gelir: Workflow kodunun içinde sonucu her çalıştırmada değişebilecek şeyler yapılmaz. Şu anki saati okumak, rastgele sayı üretmek, bir dosya okumak, internete bağlanmak, bir dil modeli çağırmak... Bunların hepsi ya activity'lerin içinde yapılır ya da Temporal'ın sunduğu belirlenimci karşılıkları kullanılır (`workflow.now()`, `workflow.random()` gibi). Bunu 10. bölümde asenkron programlamayı anlatırken kısaca anmıştık; 22. bölümde ayrıntılarıyla ve örnekleriyle göreceksiniz.

Kural basit bir iş bölümüne dönüşür:

| Workflow | Activity |
|---|---|
| Karar verir ve koordine eder | İşi yapar |
| Belirlenimci olmalı | İstediğini yapabilir (ağ, dosya, saat, LLM) |
| Çöküşlerden etkilenmez; yeniden oynatılır | Başarısız olabilir; yeniden denenir |
| Günler, aylar sürebilir | Genellikle saniyeler, dakikalar sürer |

## 21.5 Temporal ve LangGraph

İki aracın neden birlikte anlatıldığını merak ediyor olabilirsiniz. İkisi de "çok adımlı işleri" yönetir, ama farklı sorunları çözerler:

| | LangGraph | Temporal |
|---|---|---|
| Asıl amacı | Ajan mantığını kurmak: durum, mesajlar, araçlar, dallanma | Herhangi bir kodu çöküşlere karşı dayanıklı çalıştırmak |
| İlerlemeyi saklama | Checkpointer ile her adımdan sonra durum kaydedilir | Olay geçmişi ve yeniden oynatma |
| Yarıda kalan işi sürdürmek | Birinin `invoke(None, cfg)` çağırması gerekir | Otomatik; başka bir worker devralır |
| Yeniden deneme, zaman aşımı | Düğüm düzeyinde, temel düzeyde | Her activity için ayrıntılı politikalar |
| Uzun beklemeler | `interrupt` ile durur, dışarıdan sürdürülür | Dayanıklı zamanlayıcılar ve mesajlar |
| Dağıtık çalışma | Tek süreç içinde | Birden fazla makinede çalışan worker'lar |
| Görünürlük | LangSmith, Langfuse gibi izleme araçları | Web arayüzü, her çalıştırmanın tam geçmişi |

Kısacası LangGraph, ajanınızın **ne düşüneceğini ve ne yapacağını** tarif etmek için mükemmel bir araçtır; Temporal ise bu tarifin, ne olursa olsun **sonuna kadar uygulanmasını** garanti eder. Kitabın Dördüncü Kısmı'nda ikisini birleştireceğiz: LangGraph ile kurulmuş bir ajanın her düğümünü Temporal'ın dayanıklılığıyla çalıştıracağız. Ama önce Temporal'ı kendi başına öğrenmemiz gerekiyor.

> **Her proje Temporal gerektirmez.** Birkaç saniyede biten, kullanıcıyla anlık sohbet eden bir ajan için LangGraph'ın checkpointer'ı genellikle yeterlidir. Temporal'ın değeri, işler uzadıkça, dış servisler çoğaldıkça, yan etkiler (para çekmek, e-posta göndermek) önem kazandıkça ve bir şeyin yarıda kalmasının bedeli arttıkça ortaya çıkar.

## 21.6 Kurulum

Temporal ile geliştirme yapmak için iki şeye ihtiyacınız var: bilgisayarınızda çalışan bir Temporal sunucusu ve Python kütüphanesi.

**1. Temporal komut satırı aracı (CLI).** Geliştirme sunucusu, Temporal'ın komut satırı aracının içinde gelir:

- **macOS**: `brew install temporal`
- **Linux**: `https://temporal.download/cli/archive/latest?platform=linux&arch=amd64` adresinden arşivi indirin (ARM işlemcili makinelerde sondaki `amd64` yerine `arm64`), açın ve içindeki `temporal` dosyasını PATH'inizdeki bir klasöre taşıyın, örneğin `sudo mv temporal /usr/local/bin`.
- **Windows**: Aynı adresten `platform=windows` ile Windows arşivini indirin, açın ve `temporal.exe`'nin bulunduğu klasörü PATH'e ekleyin.

Kurulumu `temporal --version` ile doğrulayabilirsiniz.

**2. Geliştirme sunucusu.** Yeni bir terminal açıp şu komutu çalıştırın ve bu terminali açık bırakın:

```
$ temporal server start-dev
```

Bu komut, bilgisayarınızda tek parça hâlinde bir Temporal sunucusu başlatır. Sunucu `localhost:7233` adresinde programlarınızın bağlanmasını bekler; **web arayüzü** ise tarayıcınızda `http://localhost:8233` adresindedir. Geliştirme sunucusu varsayılan olarak verileri bellekte tutar; kapattığınızda bütün workflow kayıtları silinir. Kayıtların kalmasını istiyorsanız `--db-filename temporal.db` parametresiyle bir dosya belirtebilirsiniz.

**3. Python kütüphanesi.** Projenizin klasöründe:

```
$ uv add temporalio
```

## 21.7 İlk workflow

Kurulumu denemek için her şeyi tek bir dosyada toplayan küçük bir program yazalım. (22. bölümde gerçek bir projenin nasıl düzenlendiğini göreceğiz.)

**Dosya:** `kod/bolum21/merhaba_temporal.py`

```python
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


# --- Activity: dış dünyayla ilgili, başarısız olabilecek iş ---
@activity.defn
async def selam_hazirla(ad: str) -> str:
    return f"Merhaba, {ad}! Temporal'a hoş geldiniz."


# --- Workflow: işin adımlarını ve sırasını tarif eden kod ---
@workflow.defn
class SelamAkisi:
    @workflow.run
    async def run(self, ad: str) -> str:
        return await workflow.execute_activity(
            selam_hazirla, ad, start_to_close_timeout=timedelta(seconds=10)
        )


async def main():
    client = await Client.connect("localhost:7233")          # Temporal sunucusuna bağlan

    # Worker: workflow ve activity kodunu çalıştıran süreç
    async with Worker(client, task_queue="selam-kuyrugu", workflows=[SelamAkisi], activities=[selam_hazirla]):
        sonuc = await client.execute_workflow(
            SelamAkisi.run, "Ayşe", id="selam-ayse", task_queue="selam-kuyrugu"
        )
        print(f"Sonuç: {sonuc}\n")

        print("Temporal'ın bu çalıştırma için tuttuğu olay geçmişi:")
        tutamac = client.get_workflow_handle("selam-ayse")
        async for olay in tutamac.fetch_history_events():
            tur = olay.WhichOneof("attributes").removesuffix("_event_attributes")
            print(f"  {olay.event_id:>2}. {tur}")


if __name__ == "__main__":
    asyncio.run(main())
```

Sunucu çalışırken bu dosyayı çalıştırın:

*Çıktı:*

```text
Sonuç: Merhaba, Ayşe! Temporal'a hoş geldiniz.

Temporal'ın bu çalıştırma için tuttuğu olay geçmişi:
   1. workflow_execution_started
   2. workflow_task_scheduled
   3. workflow_task_started
   4. workflow_task_completed
   5. activity_task_scheduled
   6. activity_task_started
   7. activity_task_completed
   8. workflow_task_scheduled
   9. workflow_task_started
  10. workflow_task_completed
  11. workflow_execution_completed
```

Kodda üç parça var:

- **`@activity.defn`** ile işaretlenen `selam_hazirla`, bir activity. Burada yalnızca bir metin oluşturuyor; gerçek bir uygulamada bir API çağırabilir ya da bir dil modeline istek atabilirdi.
- **`@workflow.defn`** ile işaretlenen `SelamAkisi` sınıfı, bir workflow. Workflow'lar sınıf olarak yazılır; çalıştırıldıklarında **`@workflow.run`** ile işaretlenen asenkron metot çağrılır. Bu metot activity'yi `workflow.execute_activity` ile çalıştırıyor. Activity fonksiyonunu doğrudan `selam_hazirla(ad)` diye **çağırmadığımıza** dikkat edin: Temporal'dan çalıştırmasını istiyoruz. Temporal bu isteği olay geçmişine kaydeder, bir worker'a iletir ve sonucunu bize döndürür. `start_to_close_timeout`, activity'nin en fazla ne kadar sürebileceğini belirtir; Temporal her activity için bir zaman aşımı ister.
- **`main`** fonksiyonu önce sunucuya bağlanıyor (`Client.connect`), sonra bir worker başlatıyor ve son olarak bir client olarak workflow'u çalıştırıyor. `async with Worker(...)` bloğu, worker'ı blok boyunca arka planda çalıştırır (9. bölümdeki bağlam yöneticileri). `execute_workflow`'a workflow'un `run` metodunu, argümanını, bir workflow kimliğini ve görev kuyruğunun adını veriyoruz; workflow bitene kadar bekleyip sonucunu döndürüyor.

Çıktının ikinci kısmı, Temporal'ın bu küçük çalıştırma için tuttuğu olay geçmişi: Workflow başladı; worker bir **workflow görevi** (workflow task) aldı ve workflow kodunu ilk `await`'e kadar çalıştırdı; kod bir activity istedi (`activity_task_scheduled`); activity bir worker'da başladı ve tamamlandı (sonucu da bu olayın içinde saklanıyor); worker yeni bir workflow görevi aldı ve kodu, activity sonucunu alarak sonuna kadar çalıştırdı; workflow tamamlandı.

Aynı geçmişi web arayüzünde de görebilirsiniz: `http://localhost:8233` adresini açın; `selam-ayse` kimlikli workflow'u listede bulun ve tıklayın. Girdiyi, sonucu ve her olayı ayrıntılarıyla göreceksiniz. Temporal ile çalışırken bu arayüz en yakın yardımcınız olacak.

> **`if __name__ == "__main__":` burada zorunlu.** Temporal, workflow kodunu güvenli bir ortamda çalıştırmak için workflow'un tanımlandığı dosyayı ayrı bir **kum havuzunda** (sandbox) yeniden içe aktarır. Dosyanın en altında korumasız bir `asyncio.run(main())` olsaydı, içe aktarma sırasında o da çalışır ve worker `RuntimeError: Failed validating workflow SelamAkisi` hatasıyla başlamazdı. Kum havuzunu 22. bölümde ayrıntılı ele alacağız.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `RuntimeError: Failed client connect: Server connection error: ... Connection refused` | Temporal sunucusu çalışmıyor ya da adres yanlış | Ayrı bir terminalde `temporal server start-dev` |
| `RuntimeError: Failed validating workflow ...` | Workflow dosyasında korumasız üst düzey kod (ör. `asyncio.run(main())`) var | Çalıştırma kodunu `if __name__ == "__main__":` altına alın |
| `execute_workflow` sonsuza kadar bekliyor | O görev kuyruğunu dinleyen bir worker yok ya da kuyruk adı yazımı farklı | Worker'ı başlatın; client ve worker'daki `task_queue` adlarını karşılaştırın |
| Worker çıktısında `ValueError: Activity must have start_to_close_timeout or schedule_to_close_timeout`; workflow bitmiyor | Activity için zaman aşımı belirtilmemiş | `execute_activity`'ye `start_to_close_timeout=timedelta(...)` verin |
| Web arayüzünde eski workflow'lar yok | Geliştirme sunucusu kapatılıp açıldı; veriler bellekteydi | Gerekirse `--db-filename` ile kalıcı dosya kullanın |

## Özet

- Uzun süren, çok adımlı işlerde sıradan kod çöküşlere karşı savunmasızdır: Yarıda kalan işler ya kaybolur ya da baştan yapılıp yan etkileri tekrarlar. Bunu elle çözmek; kalıcı kayıt, yeniden deneme, zaman aşımı, zamanlayıcı ve görünürlük altyapısı gerektirir.
- **Dayanıklı yürütme**, kodu hiç çökmeyen bir bilgisayarda çalışıyormuş gibi yazmayı sağlar. **Temporal** bunu sunan açık kaynaklı bir platformdur.
- **Workflow** işi tarif eder ve belirlenimci olmalıdır; **activity** dış dünyayla ilgili, başarısız olabilecek işi yapar ve otomatik olarak yeniden denenir. **Temporal sunucusu** kaydı tutar ve koordine eder; **worker** kodunuzu çalıştırır; **görev kuyruğu** ikisini buluşturur; **client** workflow başlatır.
- Temporal her çalıştırmanın **olay geçmişini** tutar. Bir worker çökerse başka bir worker workflow kodunu **yeniden oynatır**: Tamamlanmış activity'lerin sonuçları geçmişten okunur, iş kaldığı yerden devam eder. Bu yüzden workflow kodu belirlenimci olmalıdır.
- LangGraph ajanın mantığını, Temporal o mantığın dayanıklı biçimde uygulanmasını sağlar; Dördüncü Kısım'da ikisini birleştireceğiz.
- Geliştirme için `temporal server start-dev` (sunucu `localhost:7233`, arayüz `http://localhost:8233`) ve `uv add temporalio` yeterlidir.

## Alıştırmalar

1. **Web arayüzünü keşfetmek.** `merhaba_temporal.py`'yi farklı isimlerle (ve farklı workflow kimlikleriyle) üç kez çalıştırın. Web arayüzünde workflow listesini, her çalıştırmanın girdisini ve sonucunu inceleyin. `activity_task_completed` olayına tıklayıp activity'nin sonucunun nerede saklandığını bulun.
2. **Worker olmadan.** `merhaba_temporal.py`'yi, worker'ı başlatmadan yalnızca workflow'u başlatacak şekilde değiştirin (`execute_workflow` yerine `start_workflow` kullanın, sonucu beklemeyin). Web arayüzünde workflow'un hangi durumda kaldığını ve olay geçmişinin nerede durduğunu gözlemleyin. Sonra worker'lı sürümü aynı görev kuyruğuyla çalıştırıp bekleyen workflow'un tamamlandığını görün. (İpucu: Worker'lı sürümde aynı workflow kimliğiyle yeni bir workflow başlatmak yerine `client.get_workflow_handle("kimlik").result()` ile bekleyebilirsiniz.)
3. **İki activity.** `SelamAkisi`'na ikinci bir activity ekleyin: `buyuk_harfe_cevir(metin)`. Workflow önce selamı hazırlasın, sonra büyük harfe çevirsin. Olay geçmişinde kaç olay oluştuğunu sayın ve neden o kadar olduğunu açıklayın.
4. **Düşünme sorusu.** Aşağıdakilerden hangileri workflow kodunda, hangileri activity'de yapılmalı? Gerekçesiyle yazın: (a) bir dil modelinden özet istemek, (b) "toplam tutar 1000 TL'den fazlaysa onay iste" kararı, (c) bir dosyaya rapor yazmak, (d) üç activity'nin sonuçlarını bir listede birleştirmek, (e) bugünün tarihini rapor başlığına yazmak.

Çözümler: `kod/cozumler/bolum21.py`
