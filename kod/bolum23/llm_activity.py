import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    import anthropic
    from langchain_anthropic import ChatAnthropic

KALICI_HATA_KODLARI = {400, 401, 403, 404, 413, 422}   # isteği düzeltmeden tekrar denemek boşuna


@dataclass
class OzetIstegi:
    metin: str
    max_tokens: int = 16000


@activity.defn
async def ozetle(istek: OzetIstegi) -> str:
    print(f"  ozetle: '{istek.metin[:25]}...' ({activity.info().attempt}. deneme)")
    # Yeniden denemeyi Temporal yapacak; kütüphanenin kendi yeniden denemesini kapatıyoruz
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=istek.max_tokens, max_retries=0)
    try:
        yanit = await model.ainvoke(f"Bu metni tek cümleyle özetle:\n{istek.metin}")
    except anthropic.APIStatusError as hata:
        if hata.status_code in KALICI_HATA_KODLARI:
            raise ApplicationError(f"LLM isteği geçersiz ({hata.status_code})",
                                   type="LLMIstekHatasi", non_retryable=True) from hata
        raise                       # 429 (hız sınırı), 500, 529 (aşırı yük): Temporal yeniden denesin
    return yanit.text.strip()


LLM_YENIDEN_DENEME = RetryPolicy(
    initial_interval=timedelta(seconds=2),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(minutes=1),
    maximum_attempts=5,
)


@workflow.defn
class OzetAkisi:
    @workflow.run
    async def run(self, metinler: list[str]) -> list[str]:
        ozetler = await asyncio.gather(*[
            workflow.execute_activity(ozetle, OzetIstegi(m), start_to_close_timeout=timedelta(minutes=2),
                                      retry_policy=LLM_YENIDEN_DENEME)
            for m in metinler
        ])
        # Bilerek bozuk bir istek: max_tokens modelin sınırının çok üstünde
        try:
            await workflow.execute_activity(ozetle, OzetIstegi("Bozuk istek denemesi", max_tokens=10**9),
                                            start_to_close_timeout=timedelta(minutes=2),
                                            retry_policy=LLM_YENIDEN_DENEME)
        except ActivityError as hata:
            workflow.logger.warning("Bozuk istek: %s", hata.cause)
            ozetler.append(f"(bozuk istek tek denemede bırakıldı: {hata.cause})")
        return list(ozetler)


METINLER = [
    "Temporal, uzun süren iş akışlarını çöküşlere karşı dayanıklı hâle getiren açık kaynaklı bir platformdur. "
    "İş akışının her adımı olay geçmişine kaydedilir.",
    "LangGraph, dil modeli uygulamalarını durum makinesi olarak modellemeye yarayan bir kütüphanedir. "
    "Düğümler ve kenarlarla ajanların davranışı tanımlanır.",
    "Eşgüdümlü işlemler, birden fazla kez yapıldıklarında da tek bir kez yapılmış gibi sonuç verir. "
    "Ödeme sistemlerinde bu özellik hayati önemdedir.",
]


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue="ozet-kuyrugu", workflows=[OzetAkisi], activities=[ozetle]):
        sonuc = await client.execute_workflow(OzetAkisi.run, METINLER, id="ozetler", task_queue="ozet-kuyrugu")
        print()
        for ozet in sonuc:
            print(f"- {ozet}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
