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
# kontrol: temporal
