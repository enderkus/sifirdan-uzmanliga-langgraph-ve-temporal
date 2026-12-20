import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


@activity.defn
async def hatirlatma_gonder(mesaj: str) -> None:
    print(f"  [bildirim] {mesaj}")


@workflow.defn
class DenemeSuresi:
    """Ücretsiz deneme süresi boyunca kullanıcıya hatırlatmalar gönderir."""

    @workflow.run
    async def run(self, kullanici: str, gun_uzunlugu_sn: float) -> str:
        gun = timedelta(seconds=gun_uzunlugu_sn)        # gerçekte timedelta(days=1)
        for kalan_gun in (3, 2, 1):
            await workflow.execute_activity(
                hatirlatma_gonder, f"{kullanici}, deneme sürenizin bitmesine {kalan_gun} gün kaldı",
                start_to_close_timeout=timedelta(seconds=10),
            )
            await asyncio.sleep(gun.total_seconds())    # dayanıklı zamanlayıcı
        return f"{kullanici} için deneme süresi bitti"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="deneme-kuyrugu", workflows=[DenemeSuresi],
                      activities=[hatirlatma_gonder]):
        tutamac = await client.start_workflow(DenemeSuresi.run, args=["Zeynep", 1.0],
                                              id="deneme-zeynep", task_queue="deneme-kuyrugu")
        print(await tutamac.result())
        zamanlayicilar = [o for o in [olay async for olay in tutamac.fetch_history_events()]
                          if o.WhichOneof("attributes").startswith("timer")]
        print(f"Olay geçmişindeki zamanlayıcı olayları: {len(zamanlayicilar)} "
              f"({', '.join(sorted({o.WhichOneof('attributes').removesuffix('_event_attributes') for o in zamanlayicilar}))})")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
