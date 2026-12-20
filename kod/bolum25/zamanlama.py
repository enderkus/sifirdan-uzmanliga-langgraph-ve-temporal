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
# kontrol: temporal
