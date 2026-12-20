import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

ILK_DENEMEDE_COKECEK_BELGE = 6


@activity.defn
async def belgeleri_isle(belge_sayisi: int) -> str:
    info = activity.info()
    # Önceki denemenin son kalp atışında bildirdiği ilerleme (yoksa baştan başla)
    baslangic = info.heartbeat_details[0] + 1 if info.heartbeat_details else 1
    print(f"  {info.attempt}. deneme: {baslangic}. belgeden başlıyor")
    for belge in range(baslangic, belge_sayisi + 1):
        await asyncio.sleep(0.3)                                     # bir belgeyi işlemek
        if info.attempt == 1 and belge == ILK_DENEMEDE_COKECEK_BELGE:
            raise RuntimeError(f"{belge}. belgede bellek doldu")      # beklenmedik bir çöküş
        activity.heartbeat(belge)                                    # "yaşıyorum, şu belgeyi bitirdim"
    return f"{belge_sayisi} belge işlendi"


@activity.defn
async def takilan_islem() -> str:
    print("  takilan_islem başladı ve hiç kalp atışı göndermeden takıldı")
    await asyncio.sleep(3600)
    return "asla buraya gelmeyecek"


@workflow.defn
class BelgeAkisi:
    @workflow.run
    async def run(self, belge_sayisi: int) -> str:
        sonuc = await workflow.execute_activity(
            belgeleri_isle, belge_sayisi,
            start_to_close_timeout=timedelta(minutes=10),    # bütün belgeler için cömert bir süre
            heartbeat_timeout=timedelta(seconds=2),          # ama 2 sn kalp atışı gelmezse sorun var
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1)),
        )
        try:
            await workflow.execute_activity(
                takilan_islem,
                start_to_close_timeout=timedelta(minutes=10),
                heartbeat_timeout=timedelta(seconds=2),
                retry_policy=RetryPolicy(maximum_attempts=1),
            )
        except Exception as hata:
            sonuc += f" | takılan işlem: {type(hata.__cause__).__name__} ({hata.__cause__})"
        return sonuc


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="belge-kuyrugu", workflows=[BelgeAkisi],
                      activities=[belgeleri_isle, takilan_islem]):
        print(await client.execute_workflow(BelgeAkisi.run, 10, id="belgeler", task_queue="belge-kuyrugu"))


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
