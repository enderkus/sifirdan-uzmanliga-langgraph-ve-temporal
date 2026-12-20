"""Deney: Worker'ı işin ortasında öldürüp yerine yenisini başlatıyoruz."""
import asyncio
import os
import signal
import subprocess
import sys
from pathlib import Path

from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis

KLASOR = Path(__file__).parent


def worker_baslat(ad: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "calisan.py"], cwd=KLASOR,
        env={**os.environ, "CALISAN_ADI": ad}, stdout=subprocess.DEVNULL,
    )


async def gunlukte_bekle(metin: str) -> None:
    while not (OLAY_GUNLUGU.exists() and metin in OLAY_GUNLUGU.read_text(encoding="utf-8")):
        await asyncio.sleep(0.1)


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")

    worker_a = worker_baslat("worker-A")
    tutamac = await client.start_workflow(
        SiparisAkisi.run, Siparis("S-2002", "Can Demir", 1200.0, ["kulaklık"]),
        id="siparis-S-2002", task_queue=GOREV_KUYRUGU,
        id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,   # deney tekrarlanabilsin diye
    )
    print("Workflow başlatıldı.")

    await gunlukte_bekle("kargo kaydı başladı")
    worker_a.send_signal(signal.SIGKILL)          # kill -9: hiçbir temizlik yapmadan, anında
    worker_a.wait()
    print("worker-A kargo adımının ortasında öldürüldü.")

    durum = (await tutamac.describe()).status
    print(f"Workflow'un durumu: {durum.name}")

    await asyncio.sleep(2)
    print("worker-B başlatılıyor...")
    worker_b = worker_baslat("worker-B")
    try:
        sonuc = await tutamac.result()
        print(f"Sonuç: {sonuc}")
    finally:
        worker_b.send_signal(signal.SIGINT)
        worker_b.wait()

    print(f"\nOlay günlüğü:\n{OLAY_GUNLUGU.read_text(encoding='utf-8')}")
    OLAY_GUNLUGU.unlink()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
