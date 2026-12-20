# Bölüm 25 — Alıştırma çözümleri
import asyncio
from dataclasses import dataclass, field
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client, WorkflowFailureError
from temporalio.common import RetryPolicy, WorkflowIDConflictPolicy
from temporalio.exceptions import ActivityError, ApplicationError, ChildWorkflowError
from temporalio.worker import Worker

KUYRUK = "bolum25-cozum"
S = {"start_to_close_timeout": timedelta(seconds=10), "retry_policy": RetryPolicy(maximum_attempts=2)}
YENIDEN = {"id_conflict_policy": WorkflowIDConflictPolicy.TERMINATE_EXISTING}    # tekrar çalıştırılabilsin


# --- Alıştırma 1: Alt workflow ile hata yalıtımı ---
@activity.defn
async def satis_getir(magaza: str) -> float:
    if magaza == "Mersin":
        raise ApplicationError("Mersin kasası çevrim dışı", non_retryable=True)
    return 1000.0


@workflow.defn
class BolgeRaporu:
    @workflow.run
    async def run(self, magazalar: list[str]) -> float:
        return sum(await asyncio.gather(*[workflow.execute_activity(satis_getir, m, **S) for m in magazalar]))


@workflow.defn
class GenelRapor:
    @workflow.run
    async def run(self, bolgeler: dict[str, list[str]]) -> list[str]:
        kimlik = workflow.info().workflow_id
        sonuclar = await asyncio.gather(*[
            workflow.execute_child_workflow(BolgeRaporu.run, m, id=f"{kimlik}-{ad}") for ad, m in bolgeler.items()
        ], return_exceptions=True)
        rapor = []
        for ad, sonuc in zip(bolgeler, sonuclar):
            if isinstance(sonuc, ChildWorkflowError):
                rapor.append(f"{ad}: veri alınamadı")
            else:
                rapor.append(f"{ad}: {sonuc:.0f} TL")
        return rapor


# --- Alıştırma 2: İptale dayanıklı saga ---
@activity.defn
async def ayir(ne: str) -> str:
    print(f"  + {ne} ayrıldı")
    return ne


@activity.defn
async def iptal_et(ne: str) -> None:
    print(f"  - {ne} iptal edildi")


@activity.defn
async def arac_kirala() -> str:
    await asyncio.sleep(5)
    return "araç"


@workflow.defn
class Seyahat:
    @workflow.run
    async def run(self) -> str:
        telafiler: list[str] = []
        try:
            for ne in ("uçak", "otel"):
                telafiler.append(await workflow.execute_activity(ayir, ne, **S))
            await workflow.execute_activity(arac_kirala, **S)
            return "hazır"
        except (ActivityError, asyncio.CancelledError):
            for ne in reversed(telafiler):
                await workflow.execute_activity(iptal_et, ne, **S)
            raise


# --- Alıştırma 3: Özetle taşınan sohbet ---
@activity.defn
async def ozetle(onceki: str, mesajlar: list[str]) -> str:
    return (onceki + " | " if onceki else "") + "+".join(m.split()[0] for m in mesajlar)


@dataclass
class Oturum:
    tur: int = 1
    ozet: str = ""
    bekleyen: list[str] = field(default_factory=list)


@workflow.defn
class OzetliSohbet:
    def __init__(self) -> None:
        self.gelen: list[str] = []

    @workflow.signal
    def mesaj(self, metin: str) -> None:
        self.gelen.append(metin)

    @workflow.run
    async def run(self, d: Oturum) -> str:
        self.gelen = d.bekleyen + self.gelen
        await workflow.wait_condition(lambda: len(self.gelen) >= 2)
        tur_mesajlari, self.gelen = self.gelen[:2], self.gelen[2:]
        d.ozet = await workflow.execute_activity(ozetle, args=[d.ozet, tur_mesajlari], **S)
        if d.tur == 3:
            return d.ozet
        await workflow.wait_condition(workflow.all_handlers_finished)
        workflow.continue_as_new(Oturum(d.tur + 1, d.ozet, self.gelen))


# --- Alıştırma 4: Yamayı emekliye ayırmak ---
@activity.defn
async def vergi_no_dogrula(musteri: str) -> bool:
    return True


@activity.defn
async def fatura_gonder(musteri: str) -> str:
    return f"{musteri} faturası gönderildi"


class Onayli:
    def __init__(self) -> None:
        self.onay = False

    @workflow.signal
    def onayla(self) -> None:
        self.onay = True


@workflow.defn(name="Fatura")
class FaturaYamali(Onayli):
    @workflow.run
    async def run(self, musteri: str) -> str:
        ek = ""
        if workflow.patched("vergi-dogrulama"):
            await workflow.execute_activity(vergi_no_dogrula, musteri, **S)
            ek = " (vergi no doğrulandı)"
        await workflow.wait_condition(lambda: self.onay)
        return await workflow.execute_activity(fatura_gonder, musteri, **S) + ek


@workflow.defn(name="Fatura")
class FaturaEmekli(Onayli):
    @workflow.run
    async def run(self, musteri: str) -> str:
        workflow.deprecate_patch("vergi-dogrulama")       # artık tek dal var; işaret yazılmaya devam eder
        await workflow.execute_activity(vergi_no_dogrula, musteri, **S)
        await workflow.wait_condition(lambda: self.onay)
        return await workflow.execute_activity(fatura_gonder, musteri, **S) + " (vergi no doğrulandı)"


AKTIVITELER = [satis_getir, ayir, iptal_et, arac_kirala, ozetle, vergi_no_dogrula, fatura_gonder]
ORTAK = [GenelRapor, BolgeRaporu, Seyahat, OzetliSohbet]


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=ORTAK + [FaturaYamali], activities=AKTIVITELER):
        print("=== Alıştırma 1 ===")
        bolgeler = {"ege": ["İzmir", "Aydın"], "akdeniz": ["Antalya", "Mersin"]}
        print(await client.execute_workflow(GenelRapor.run, bolgeler, id="c25-rapor", task_queue=KUYRUK, **YENIDEN))

        print("\n=== Alıştırma 2 ===")
        t = await client.start_workflow(Seyahat.run, id="c25-seyahat", task_queue=KUYRUK, **YENIDEN)
        await asyncio.sleep(1)
        await t.cancel()
        try:
            await t.result()
        except WorkflowFailureError as hata:
            print(f"  sonuç: {type(hata.cause).__name__}")

        print("\n=== Alıştırma 3 ===")
        t = await client.start_workflow(OzetliSohbet.run, Oturum(), id="c25-sohbet", task_queue=KUYRUK, **YENIDEN)
        for m in ["Merhaba dostum", "Sipariş verdim", "Kargo gecikti", "İade istiyorum", "Kod S-12", "Teşekkürler"]:
            await client.get_workflow_handle("c25-sohbet").signal(OzetliSohbet.mesaj, m)
            await asyncio.sleep(0.2)
        print(f"  son özet: {await t.result()}")

        print("\n=== Alıştırma 4 ===")
        t = await client.start_workflow("Fatura", "Ayşe", id="c25-fatura-yamali", task_queue=KUYRUK, **YENIDEN)
        await t.signal("onayla")
        print(f"  yamalı sürümle: {await t.result()}")

    # Eski (yamasız başlamış) fatura kalmadı: deprecate_patch'li sürüme geçiyoruz
    async with Worker(client, task_queue=KUYRUK, workflows=ORTAK + [FaturaEmekli], activities=AKTIVITELER):
        t = await client.start_workflow("Fatura", "Bora", id="c25-fatura-emekli", task_queue=KUYRUK, **YENIDEN)
        await asyncio.sleep(1)
    async with Worker(client, task_queue=KUYRUK, workflows=ORTAK + [FaturaEmekli], activities=AKTIVITELER):
        await t.signal("onayla")                            # yeni worker geçmişi baştan oynatır
        print(f"  emekli yamalı sürümle (yeniden oynatılarak): {await t.result()}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
