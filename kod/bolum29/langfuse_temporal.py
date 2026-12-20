"""Bir workflow çalıştırmasının bütün model çağrılarını, yeniden denemeler dahil, tek bir Langfuse izinde toplamak."""
import asyncio
import time
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy, WorkflowIDConflictPolicy
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_anthropic import ChatAnthropic
    from langfuse import Langfuse, get_client, propagate_attributes
    from langfuse.langchain import CallbackHandler
    from langfuse.span_filter import is_langfuse_span


def iz_kimligi(workflow_id: str, run_id: str) -> str:
    """Aynı workflow çalıştırması için her yerde aynı Langfuse iz kimliğini üretir."""
    return Langfuse.create_trace_id(seed=f"{workflow_id}/{run_id}")


@activity.defn
async def yanit_yaz(mesaj: str) -> str:
    bilgi = activity.info()
    langfuse = get_client()
    with (
        propagate_attributes(trace_name=bilgi.workflow_type, session_id=bilgi.workflow_id),
        langfuse.start_as_current_observation(
            trace_context={"trace_id": iz_kimligi(bilgi.workflow_id, bilgi.workflow_run_id)},
            name=f"yanit_yaz (deneme {bilgi.attempt})",
            input=mesaj,
        ) as kayit,
    ):
        model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0)
        yanit = await model.ainvoke(
            f"Müşteriye kısa ve nazik bir yanıt yaz:\n{mesaj}", {"callbacks": [CallbackHandler()]}
        )
        if bilgi.attempt == 1:
            raise RuntimeError("yanıt veritabanına yazılamadı")    # deneme amaçlı: ilk deneme başarısız
        kayit.update(output=yanit.text)
    return yanit.text


@workflow.defn
class DestekAkisi:
    @workflow.run
    async def run(self, mesaj: str) -> str:
        return await workflow.execute_activity(
            yanit_yaz, mesaj, start_to_close_timeout=timedelta(minutes=2),
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1)),
        )


async def main():
    langfuse = Langfuse(should_export_span=is_langfuse_span)     # activity'ler get_client() ile bunu alır
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="langfuse", workflows=[DestekAkisi], activities=[yanit_yaz]):
        tutamac = await client.start_workflow(
            DestekAkisi.run, "Siparişim üç gündür kargoya verilmedi.", id="destek-1001",
            task_queue="langfuse", id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
        )
        await tutamac.result()
    langfuse.flush()

    # Workflow kimliğini bilen herkes, Langfuse'taki izi bulabilir
    iz = iz_kimligi(tutamac.id, tutamac.result_run_id)
    print("Langfuse izi:", langfuse.get_trace_url(trace_id=iz))

    for _ in range(60):                      # kayıtların işlenmesini bekle (20.9)
        gozlemler = langfuse.api.observations.get_many(trace_id=iz, fields="core,basic,usage").data
        if len(gozlemler) == 4:
            break
        time.sleep(1)
    for g in sorted(gozlemler, key=lambda g: g.start_time):
        if g.type == "GENERATION":
            print(f"    model çağrısı: {g.usage_details['total']} token")
        else:
            print(f"{g.name}: {g.level}" + (f" ({g.status_message})" if g.status_message else ""))


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm; langfuse
