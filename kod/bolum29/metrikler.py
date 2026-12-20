"""Worker metriklerini Prometheus biçiminde yayımlamak."""
import asyncio
import urllib.request
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.runtime import PrometheusConfig, Runtime, TelemetryConfig
from temporalio.worker import Worker

METRIK_ADRESI = "127.0.0.1:9464"


@activity.defn
async def islem(sira: int) -> int:
    if sira == 3 and activity.info().attempt == 1:
        raise RuntimeError("geçici hata")                   # bir activity'yi bir kez başarısız kıl
    return sira * 2


@workflow.defn
class OrnekIs:
    @workflow.run
    async def run(self, sira: int) -> int:
        return await workflow.execute_activity(islem, sira, start_to_close_timeout=timedelta(seconds=5))


async def main():
    runtime = Runtime(telemetry=TelemetryConfig(metrics=PrometheusConfig(bind_address=METRIK_ADRESI)))
    client = await Client.connect("localhost:7233", runtime=runtime)
    async with Worker(client, task_queue="metrik", workflows=[OrnekIs], activities=[islem]):
        for sira in range(1, 6):
            await client.execute_workflow(OrnekIs.run, sira, id=f"metrik-{sira}", task_queue="metrik",
                                          id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
        metinler = urllib.request.urlopen(f"http://{METRIK_ADRESI}/metrics").read().decode()

    aranan = ("temporal_workflow_completed", "temporal_activity_execution_failed",
              "temporal_activity_execution_latency_count", "temporal_workflow_endtoend_latency_count")
    for satir in metinler.splitlines():
        if satir.startswith(aranan):
            ad, deger = satir.rsplit(" ", 1)
            print(f"{ad.split('{')[0]:45} {deger}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
