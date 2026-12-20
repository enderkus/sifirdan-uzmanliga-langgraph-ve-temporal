# Bölüm 27 — Alıştırma 4: Elle yazılmış ajana sinyalle müdahale
import asyncio
import sys
from datetime import timedelta
from pathlib import Path

from temporalio import workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy, WorkflowIDConflictPolicy
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "bolum27"))
    from langchain_core.messages import messages_from_dict

    from ajan import GUNLUK
    from elle_ajan import arac_calistir, model_cagir

KUYRUK = "bolum27-cozum4"


@workflow.defn
class DurdurulabilirAjan:
    def __init__(self) -> None:
        self.durdur_istendi = False
        self.tur = 0

    @workflow.signal
    def durdur(self) -> None:
        self.durdur_istendi = True

    @workflow.query
    def tur_sayisi(self) -> int:
        return self.tur

    @workflow.run
    async def run(self, soru: str) -> str:
        mesajlar = [{"type": "human", "data": {"content": soru, "type": "human"}}]
        while self.tur < 10:
            if self.durdur_istendi:                      # yeni model çağrısından önce kontrol
                return f"Kullanıcı tarafından durduruldu ({self.tur} tur sonra)"
            yanit = await workflow.execute_activity(
                model_cagir, mesajlar, start_to_close_timeout=timedelta(minutes=2),
                retry_policy=RetryPolicy(maximum_attempts=5))
            self.tur += 1
            mesajlar.append(yanit)
            cagrilar = messages_from_dict([yanit])[0].tool_calls
            if not cagrilar:
                return messages_from_dict([yanit])[0].text
            mesajlar.extend(await asyncio.gather(*[
                workflow.execute_activity(arac_calistir, c, start_to_close_timeout=timedelta(seconds=10))
                for c in cagrilar]))
        return "Adım sınırına ulaşıldı"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[DurdurulabilirAjan],
                      activities=[model_cagir, arac_calistir]):
        tutamac = await client.start_workflow(
            DurdurulabilirAjan.run, "Tekstil sektörünün pazar raporunu çıkar ve yorumla.", id="durdurulabilir-1",
            task_queue=KUYRUK, id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
        while await tutamac.query(DurdurulabilirAjan.tur_sayisi) < 1:   # ilk model çağrısı bitsin
            await asyncio.sleep(0.2)
        await tutamac.signal(DurdurulabilirAjan.durdur)
        print("Durdurma sinyali gönderildi.")
        print("Sonuç:", await tutamac.result())
        print("Tur sayısı:", await tutamac.query(DurdurulabilirAjan.tur_sayisi))
    print("Çalışan araçlar:", [s.split("araç: ")[1] for s in GUNLUK.read_text(encoding="utf-8").splitlines()
                               if "araç: " in s])
    GUNLUK.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm
