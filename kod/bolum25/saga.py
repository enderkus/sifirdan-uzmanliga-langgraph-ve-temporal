import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

KUYRUK = "seyahat-kuyrugu"


@dataclass
class Seyahat:
    yolcu: str
    sehir: str
    arac_istiyor: bool


# --- Rezervasyon activity'leri ve telafi edici karşılıkları ---
@activity.defn
async def ucak_ayir(s: Seyahat) -> str:
    print(f"  + uçak ayrıldı ({s.sehir})")
    return "UCAK-77"


@activity.defn
async def ucak_iptal(kod: str) -> None:
    print(f"  - uçak iptal edildi ({kod})")


@activity.defn
async def otel_ayir(s: Seyahat) -> str:
    print(f"  + otel ayrıldı ({s.sehir})")
    return "OTEL-12"


@activity.defn
async def otel_iptal(kod: str) -> None:
    print(f"  - otel iptal edildi ({kod})")


@activity.defn
async def arac_kirala(s: Seyahat) -> str:
    raise ApplicationError(f"{s.sehir} için uygun araç yok", non_retryable=True)


@workflow.defn
class SeyahatPlani:
    @workflow.run
    async def run(self, s: Seyahat) -> str:
        secenekler = {"start_to_close_timeout": timedelta(seconds=10),
                      "retry_policy": RetryPolicy(maximum_attempts=3)}
        telafiler = []              # yapılan her işin geri alınma adımı, yapılış sırasıyla
        try:
            ucak = await workflow.execute_activity(ucak_ayir, s, **secenekler)
            telafiler.append((ucak_iptal, ucak))
            otel = await workflow.execute_activity(otel_ayir, s, **secenekler)
            telafiler.append((otel_iptal, otel))
            if s.arac_istiyor:
                await workflow.execute_activity(arac_kirala, s, **secenekler)
            return f"{s.yolcu} için seyahat hazır"
        except ActivityError as hata:
            workflow.logger.warning("Seyahat planı başarısız, telafi ediliyor: %s", hata.cause)
            for telafi, kod in reversed(telafiler):     # ters sırayla geri al
                await workflow.execute_activity(telafi, kod, **secenekler)
            return f"{s.yolcu} için seyahat iptal edildi: {hata.cause}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[SeyahatPlani],
                      activities=[ucak_ayir, ucak_iptal, otel_ayir, otel_iptal, arac_kirala]):
        for s in (Seyahat("Aylin", "Van", arac_istiyor=False), Seyahat("Kerem", "Kars", arac_istiyor=True)):
            print(f"{s.yolcu}:")
            print(f"  => {await client.execute_workflow(SeyahatPlani.run, s, id=f'seyahat-{s.yolcu}', task_queue=KUYRUK)}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
