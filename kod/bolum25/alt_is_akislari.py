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
# kontrol: temporal
