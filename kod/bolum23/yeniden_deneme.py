import asyncio
import time
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

BASLANGIC = time.monotonic()


@activity.defn
async def hava_durumu_getir(sehir: str) -> str:
    deneme = activity.info().attempt
    print(f"  {time.monotonic() - BASLANGIC:4.1f} sn: {deneme}. deneme")
    if deneme < 4:                                     # ilk üç denemede servis cevap vermiyor
        raise ConnectionError("hava durumu servisine bağlanılamadı")
    return f"{sehir}: 18°C, parçalı bulutlu"


@workflow.defn
class HavaAkisi:
    @workflow.run
    async def run(self, sehir: str) -> str:
        return await workflow.execute_activity(
            hava_durumu_getir, sehir,
            start_to_close_timeout=timedelta(seconds=5),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=1),     # ilk yeniden denemeden önce bekleme
                backoff_coefficient=2.0,                    # her seferinde beklemeyi ikiye katla
                maximum_interval=timedelta(seconds=10),     # bekleme en fazla bu kadar olsun
                maximum_attempts=5,                         # toplam deneme sayısı (0 = sınırsız)
            ),
        )


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="hava-kuyrugu", workflows=[HavaAkisi], activities=[hava_durumu_getir]):
        sonuc = await client.execute_workflow(HavaAkisi.run, "Trabzon", id="hava-trabzon", task_queue="hava-kuyrugu")
        print(f"Sonuç: {sonuc}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
