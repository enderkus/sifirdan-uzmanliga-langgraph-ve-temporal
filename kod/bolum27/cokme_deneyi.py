"""Deney: Ajan yavaş bir aracı çalıştırırken worker'ı öldürüyoruz."""
import asyncio
import os
import signal
import subprocess
import sys

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from ajan import GUNLUK
from ajan_is_akisi import DanismanAkisi
from baslat import SORU
from calisan import KUYRUK


def worker_baslat(ad: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "calisan.py"], env={**os.environ, "CALISAN_ADI": ad},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    GUNLUK.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    worker_a = worker_baslat("worker-A")
    tutamac = await client.start_workflow(
        DanismanAkisi.run, SORU, id="danisman-cokme", task_queue=KUYRUK,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
    )
    while not (GUNLUK.exists() and ") başladı" in GUNLUK.read_text(encoding="utf-8")):
        await asyncio.sleep(0.1)
    worker_a.send_signal(signal.SIGKILL)
    worker_a.wait()
    print("worker-A, pazar raporu hazırlanırken öldürüldü.")

    worker_b = worker_baslat("worker-B")
    try:
        mesajlar = await tutamac.result()
    finally:
        worker_b.send_signal(signal.SIGINT)
        worker_b.wait()
    print(f"Ajanın son cevabı {len(mesajlar[-1])} karakter.\n\nGünlük:\n{GUNLUK.read_text(encoding='utf-8')}")
    GUNLUK.unlink()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
