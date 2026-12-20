"""LangGraph'ın interrupt'ı ile Temporal'ın sinyal ve zamanlayıcılarını birleştiren workflow."""
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.langgraph import LangGraphPlugin, graph
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    from transfer_grafi import transfer_grafi

KUYRUK = "transfer-kuyrugu"


@dataclass
class TransferTalebi:
    metin: str
    onay_suresi_sn: float = 24 * 3600


@workflow.defn
class OnayliTransfer:
    def __init__(self) -> None:
        self.soru: str | None = None
        self.cevap: str | None = None

    @workflow.query
    def bekleyen_soru(self) -> str | None:
        return self.soru

    @workflow.signal
    def cevap_ver(self, cevap: str) -> None:
        self.cevap = cevap

    @workflow.run
    async def run(self, talep: TransferTalebi) -> str:
        ajan = graph("transfer").compile(checkpointer=InMemorySaver())
        yapilandirma = {"configurable": {"thread_id": workflow.info().workflow_id}}

        sonuc = await ajan.ainvoke({"talep": talep.metin}, yapilandirma)
        while "__interrupt__" in sonuc:                            # graf bir insan cevabı bekliyor
            self.soru, self.cevap = sonuc["__interrupt__"][0].value, None
            try:
                await workflow.wait_condition(lambda: self.cevap is not None,
                                              timeout=timedelta(seconds=talep.onay_suresi_sn))
            except asyncio.TimeoutError:
                self.cevap = "zaman aşımı"                          # süre dolarsa güvenli varsayılan
            self.soru = None
            sonuc = await ajan.ainvoke(Command(resume=self.cevap), yapilandirma)
        return sonuc["sonuc"]


async def soruyu_bekle(tutamac) -> str:
    while (soru := await tutamac.query(OnayliTransfer.bekleyen_soru)) is None:
        await asyncio.sleep(0.3)
    return soru


async def main():
    client = await Client.connect("localhost:7233")
    eklenti = LangGraphPlugin(graphs={"transfer": transfer_grafi})
    async with Worker(client, task_queue=KUYRUK, workflows=[OnayliTransfer], plugins=[eklenti]):
        for kimlik, metin, cevap, sure in [
            ("transfer-1", "Annem Fatma Yılmaz'a 2500 lira gönder lütfen", "evet", 24 * 3600),
            ("transfer-2", "Mehmet Kaya'ya 40 bin TL yolla", None, 3),       # kimse cevap vermiyor
        ]:
            tutamac = await client.start_workflow(
                OnayliTransfer.run, TransferTalebi(metin, sure), id=kimlik, task_queue=KUYRUK,
                id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
            print(f"{kimlik} soruyor: {await soruyu_bekle(tutamac)}")
            if cevap:
                await tutamac.signal(OnayliTransfer.cevap_ver, cevap)
                print(f"  kullanıcı: {cevap}")
            print(f"  sonuç: {await tutamac.result()}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
