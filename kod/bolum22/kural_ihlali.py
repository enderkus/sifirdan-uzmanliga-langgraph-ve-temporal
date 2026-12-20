import asyncio
import random
from datetime import datetime

from temporalio import workflow
from temporalio.client import Client
from temporalio.worker import Worker


@workflow.defn
class KuralDisiAkis:
    @workflow.run
    async def run(self) -> str:
        indirim = random.choice([5, 10, 15])                 # YANLIŞ: her yeniden oynatmada farklı
        return f"{datetime.now():%H:%M} itibarıyla indirim %{indirim}"   # YANLIŞ: saat de öyle


@workflow.defn
class KuralaUygunAkis:
    @workflow.run
    async def run(self) -> str:
        indirim = workflow.random().choice([5, 10, 15])       # Temporal'ın belirlenimci rastgelesi
        saat = workflow.now()                                 # olay geçmişine kaydedilen zaman
        return f"Kurala uygun akış: {saat:%Y} kampanyasında indirim %{indirim}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="kural-kuyrugu", workflows=[KuralDisiAkis, KuralaUygunAkis]):
        print(await client.execute_workflow(KuralaUygunAkis.run, id="kurala-uygun", task_queue="kural-kuyrugu"))

        tutamac = await client.start_workflow(KuralDisiAkis.run, id="kural-disi", task_queue="kural-kuyrugu")
        try:
            await asyncio.wait_for(tutamac.result(), timeout=5)
        except TimeoutError:
            print(f"\n5 saniye geçti; workflow'un durumu: {(await tutamac.describe()).status.name}")
            async for olay in tutamac.fetch_history_events():
                if olay.HasField("workflow_task_failed_event_attributes"):
                    mesaj = olay.workflow_task_failed_event_attributes.failure.message
                    print(f"Olay geçmişindeki hata:\n  {mesaj.split('. ')[0]}.")
                    break
            await tutamac.terminate("örnek bitti")
            print("Workflow elle sonlandırıldı.")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
