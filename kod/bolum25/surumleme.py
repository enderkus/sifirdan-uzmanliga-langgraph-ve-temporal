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
# kontrol: temporal
