"""Worker: görev kuyruğunu dinler, workflow ve activity kodunu çalıştırır."""
import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from aktiviteler import kargoya_ver, karttan_cek, stok_ayir
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU


async def main():
    client = await Client.connect("localhost:7233")
    worker = Worker(
        client,
        task_queue=GOREV_KUYRUGU,
        workflows=[SiparisAkisi],
        activities=[karttan_cek, stok_ayir, kargoya_ver],
    )
    print("Worker çalışıyor. Durdurmak için Ctrl+C.")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: atla
