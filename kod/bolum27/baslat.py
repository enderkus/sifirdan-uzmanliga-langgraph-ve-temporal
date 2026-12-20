import asyncio

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from ajan import GUNLUK
from ajan_is_akisi import DanismanAkisi
from calisan import KUYRUK

SORU = "Elektronik sektörünün pazar durumu nedir? Ayrıca 2500 dolar kaç TL eder?"


async def main():
    GUNLUK.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    mesajlar = await client.execute_workflow(
        DanismanAkisi.run, SORU, id="danisman-1", task_queue=KUYRUK,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
    )
    for mesaj in mesajlar:
        print(mesaj)
    print(f"\nGünlük:\n{GUNLUK.read_text(encoding='utf-8')}")
    GUNLUK.unlink()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm; worker: calisan.py
