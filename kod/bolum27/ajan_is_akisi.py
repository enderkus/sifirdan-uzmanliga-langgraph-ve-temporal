"""Temporal workflow'u: kayıtlı LangGraph grafını dayanıklı biçimde çalıştırır."""
from temporalio import workflow
from temporalio.langgraph import graph

with workflow.unsafe.imports_passed_through():
    from langchain_core.messages import HumanMessage

SISTEM = "Sen bir dış ticaret danışmanısın. Gerektiğinde araçları kullan, kısa ve net yanıt ver."


@workflow.defn
class DanismanAkisi:
    @workflow.run
    async def run(self, soru: str) -> list[str]:
        ajan = graph("danisman").compile()
        sonuc = await ajan.ainvoke({"messages": [
            ("system", SISTEM),
            HumanMessage(content=soru, id=str(workflow.uuid4())),    # belirlenimci mesaj kimliği
        ]})
        return [f"{m.type}: {m.text or 'araç isteği ' + str([c['name'] for c in m.tool_calls])}"
                for m in sonuc["messages"][1:]]
# kontrol: atla
