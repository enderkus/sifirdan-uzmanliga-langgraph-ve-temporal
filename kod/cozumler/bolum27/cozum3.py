# Bölüm 27 — Alıştırma 3: Çalışma bağlamı
import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.langgraph import LangGraphPlugin, graph
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_core.messages import HumanMessage

    from graflar import Musteri, baglamli_graf      # graflar, 27. bölümün klasörünü yola ekliyor
    from ajan import GUNLUK

KUYRUK = "bolum27-cozum3"


@workflow.defn
class KisiselDanisman:
    @workflow.run
    async def run(self, ad: str, soru: str) -> str:
        ajan = graph("kisisel").compile()
        sonuc = await ajan.ainvoke({"messages": [HumanMessage(content=soru, id=str(workflow.uuid4()))]},
                                   context=Musteri(ad))
        return sonuc["messages"][-1].text


async def main():
    client = await Client.connect("localhost:7233")
    eklenti = LangGraphPlugin(graphs={"kisisel": baglamli_graf},
                              default_activity_options={"start_to_close_timeout": timedelta(minutes=1)})
    async with Worker(client, task_queue=KUYRUK, workflows=[KisiselDanisman], plugins=[eklenti]):
        cevap = await client.execute_workflow(
            KisiselDanisman.run, args=["Deniz", "2500 dolar kaç TL eder?"], id="kisisel-1", task_queue=KUYRUK,
            id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
    print(cevap)
    print("\nCevapta müşterinin adı geçiyor mu?", "Deniz" in cevap)
    GUNLUK.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
