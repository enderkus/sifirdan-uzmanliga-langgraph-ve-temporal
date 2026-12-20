import asyncio
from datetime import timedelta

from temporalio.client import Client
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Worker

from ajan import ajan_grafi
from ajan_is_akisi import DanismanAkisi

KUYRUK = "danisman-kuyrugu"


def worker_olustur(client: Client) -> Worker:
    eklenti = LangGraphPlugin(
        graphs={"danisman": ajan_grafi},
        default_activity_options={"start_to_close_timeout": timedelta(minutes=1)},
    )
    return Worker(client, task_queue=KUYRUK, workflows=[DanismanAkisi], plugins=[eklenti])


async def main():
    client = await Client.connect("localhost:7233")
    print("Worker çalışıyor.")
    await worker_olustur(client).run()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: atla; llm
