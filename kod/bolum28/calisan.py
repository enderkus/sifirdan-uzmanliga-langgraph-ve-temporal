import asyncio

from temporalio.client import Client
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Worker

from graf import graf_olustur
from is_akisi import IadeAkisi
from paylasilan import KUYRUK


async def main():
    client = await Client.connect("localhost:7233")
    eklenti = LangGraphPlugin(graphs={"iade": graf_olustur()})
    worker = Worker(client, task_queue=KUYRUK, workflows=[IadeAkisi], plugins=[eklenti])
    print("İade worker'ı çalışıyor.")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: atla; llm
