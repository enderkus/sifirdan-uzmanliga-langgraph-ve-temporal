import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client, WorkflowFailureError
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker


@dataclass
class Odeme:
    kart_no: str
    tutar: float


@activity.defn
async def odeme_al(odeme: Odeme) -> str:
    deneme = activity.info().attempt
    print(f"  odeme_al: {odeme.kart_no}, {deneme}. deneme")
    if odeme.kart_no.endswith("0000"):
        # Kalıcı hata: Kaç kez denersek deneyelim sonuç değişmez
        raise ApplicationError("Kart reddedildi: yetersiz bakiye", type="KartReddedildi", non_retryable=True)
    if odeme.kart_no.endswith("9999"):
        raise ConnectionError("banka servisi yanıt vermiyor")     # geçici hata, ama hiç düzelmiyor
    return f"ONAY-{odeme.kart_no[-4:]}"


@workflow.defn
class OdemeAkisi:
    @workflow.run
    async def run(self, odeme: Odeme) -> str:
        try:
            return await workflow.execute_activity(
                odeme_al, odeme,
                start_to_close_timeout=timedelta(seconds=5),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )
        except ActivityError as hata:
            neden = hata.cause                              # activity'nin içinde ne olduğu
            tur = neden.type if isinstance(neden, ApplicationError) else type(neden).__name__
            workflow.logger.warning("Ödeme alınamadı: %s", neden)
            if tur == "KartReddedildi":
                return "Sipariş iptal edildi: kart reddedildi"
            # Beklenmeyen bir durum: workflow'u başarısız olarak bitir
            raise ApplicationError(f"Ödeme alınamadı ({tur}): {neden}", non_retryable=True) from hata


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="odeme-kuyrugu", workflows=[OdemeAkisi], activities=[odeme_al]):
        for kart in ("4543-1111", "4543-0000", "4543-9999"):
            print(f"Kart {kart}:")
            try:
                sonuc = await client.execute_workflow(
                    OdemeAkisi.run, Odeme(kart, 300.0), id=f"odeme-{kart}", task_queue="odeme-kuyrugu"
                )
                print(f"  sonuç: {sonuc}")
            except WorkflowFailureError as hata:
                print(f"  WORKFLOW BAŞARISIZ: {hata.cause}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
