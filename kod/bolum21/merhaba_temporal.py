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
# kontrol: temporal
