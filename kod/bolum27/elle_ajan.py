"""LangGraph eklentisi olmadan: ajan döngüsünü doğrudan bir Temporal workflow'u olarak yazmak."""
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import ToolMessage, messages_from_dict, messages_to_dict

    from ajan import ARACLAR, GUNLUK

ARAC_SOZLUGU = {arac.name: arac for arac in ARACLAR}


@activity.defn
async def model_cagir(mesajlar: list[dict]) -> dict:
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0).bind_tools(ARACLAR)
    yanit = await model.ainvoke(messages_from_dict(mesajlar))
    return messages_to_dict([yanit])[0]            # mesajlar sözlük olarak taşınıyor


@activity.defn
async def arac_calistir(cagri: dict) -> dict:
    sonuc = await ARAC_SOZLUGU[cagri["name"]].ainvoke(cagri["args"])
    return messages_to_dict([ToolMessage(content=str(sonuc), tool_call_id=cagri["id"])])[0]


@workflow.defn
class ElleAjan:
    @workflow.run
    async def run(self, soru: str) -> str:
        mesajlar = [{"type": "human", "data": {"content": soru, "type": "human"}}]
        for adim in range(1, 11):                                  # en fazla 10 tur
            yanit = await workflow.execute_activity(
                model_cagir, mesajlar, start_to_close_timeout=timedelta(minutes=2),
                retry_policy=RetryPolicy(maximum_attempts=5))
            mesajlar.append(yanit)
            son_mesaj = messages_from_dict([yanit])[0]                # sözlükten yeniden AIMessage
            cagrilar = son_mesaj.tool_calls
            if not cagrilar:
                return son_mesaj.text
            workflow.logger.info("Tur %d: %d araç çağrısı", adim, len(cagrilar))
            # Her araç çağrısı AYRI bir activity: biri başarısız olursa yalnızca o yeniden denenir
            sonuclar = await asyncio.gather(*[
                workflow.execute_activity(arac_calistir, c, start_to_close_timeout=timedelta(seconds=10))
                for c in cagrilar
            ])
            mesajlar.extend(sonuclar)
        return "Adım sınırına ulaşıldı"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="elle-ajan", workflows=[ElleAjan], activities=[model_cagir, arac_calistir]):
        cevap = await client.execute_workflow(ElleAjan.run, "1000 avro ve 1000 sterlin toplam kaç TL eder?",
                                              id="elle-ajan-1", task_queue="elle-ajan")
        print(cevap)
        gecmis = client.get_workflow_handle("elle-ajan-1")
        activityler = [o.activity_task_scheduled_event_attributes.activity_type.name
                       async for o in gecmis.fetch_history_events()
                       if o.HasField("activity_task_scheduled_event_attributes")]
        print(f"\nÇalışan activity'ler: {activityler}")
    GUNLUK.unlink(missing_ok=True)                 # araçların yazdığı günlüğü temizle


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
