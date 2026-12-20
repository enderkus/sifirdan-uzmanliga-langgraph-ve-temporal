# Bölüm 27 — Alıştırma 1: Araç başına bir düğüm ve çökme deneyi
import asyncio
import os
import signal
import subprocess
import sys
from datetime import timedelta

from temporalio import workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.langgraph import LangGraphPlugin, graph
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_core.messages import HumanMessage

    from graflar import arac_basina_grafi
    from ajan import GUNLUK

KUYRUK = "bolum27-cozum1"
SORU = "Elektronik sektörünün pazar durumu nedir? Ayrıca 2500 dolar kaç TL eder?"


@workflow.defn
class AracBasinaAkis:
    @workflow.run
    async def run(self, soru: str) -> str:
        ajan = graph("arac_basina").compile()
        sonuc = await ajan.ainvoke({"messages": [HumanMessage(content=soru, id=str(workflow.uuid4()))]})
        return sonuc["messages"][-1].text


async def worker_calistir():
    client = await Client.connect("localhost:7233")
    eklenti = LangGraphPlugin(graphs={"arac_basina": arac_basina_grafi},
                              default_activity_options={"start_to_close_timeout": timedelta(minutes=1)})
    await Worker(client, task_queue=KUYRUK, workflows=[AracBasinaAkis], plugins=[eklenti]).run()


def worker_baslat(ad: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, __file__, "worker"], env={**os.environ, "CALISAN_ADI": ad},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    GUNLUK.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    worker_a = worker_baslat("worker-A")
    tutamac = await client.start_workflow(AracBasinaAkis.run, SORU, id="arac-basina-cokme", task_queue=KUYRUK,
                                          id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
    while not (GUNLUK.exists() and ") başladı" in GUNLUK.read_text(encoding="utf-8")):
        await asyncio.sleep(0.1)
    await asyncio.sleep(1)                     # hızlı aracın sonucu sunucuya ulaşsın
    worker_a.send_signal(signal.SIGKILL)
    worker_a.wait()
    print("worker-A, pazar raporu hazırlanırken öldürüldü.")
    worker_b = worker_baslat("worker-B")
    try:
        cevap = await tutamac.result()
    finally:
        worker_b.send_signal(signal.SIGINT)
        worker_b.wait()
    gunluk = GUNLUK.read_text(encoding="utf-8")
    GUNLUK.unlink()
    print(f"Cevap {len(cevap)} karakter.\n\nGünlük:\n{gunluk}")
    print("doviz_kuru kaç kez çalıştı:", gunluk.count("doviz_kuru"))


if __name__ == "__main__":
    asyncio.run(worker_calistir() if sys.argv[1:] == ["worker"] else main())
# kontrol: temporal; llm
