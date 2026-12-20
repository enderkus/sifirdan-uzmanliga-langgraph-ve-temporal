import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


@activity.defn
def pdf_olustur(rapor_adi: str) -> str:          # async değil: sıradan, engelleyici bir fonksiyon
    time.sleep(1)                                # engelleyici bir kütüphane çağrısı gibi
    return f"{rapor_adi}.pdf hazır"


@workflow.defn
class RaporAkisi:
    @workflow.run
    async def run(self, raporlar: list[str]) -> list[str]:
        # Üç activity'yi aynı anda başlatıp hepsinin bitmesini bekliyoruz (10. bölümdeki gather)
        gorevler = [
            workflow.execute_activity(pdf_olustur, ad, start_to_close_timeout=timedelta(seconds=10))
            for ad in raporlar
        ]
        return list(await asyncio.gather(*gorevler))


async def main():
    client = await Client.connect("localhost:7233")
    with ThreadPoolExecutor(max_workers=10) as havuz:
        async with Worker(
            client, task_queue="rapor-kuyrugu", workflows=[RaporAkisi], activities=[pdf_olustur],
            activity_executor=havuz,             # senkron activity'ler bu iş parçacığı havuzunda çalışır
        ):
            bas = time.perf_counter()
            sonuc = await client.execute_workflow(
                RaporAkisi.run, ["ocak", "subat", "mart"], id="rapor-ilk-ceyrek", task_queue="rapor-kuyrugu"
            )
            print(f"{sonuc} ({time.perf_counter() - bas:.0f} sn)")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
