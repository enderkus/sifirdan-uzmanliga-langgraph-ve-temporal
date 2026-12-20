import pytest
from temporalio.client import WorkflowHistory
from temporalio.worker import Replayer, Worker
from temporalio.workflow import NondeterminismError

from surumleme import (AKTIVITELER, FaturaAkisiV1, FaturaAkisiV2,      # 25. bölümdeki fatura sürümleri
                       FaturaAkisiV2Bozuk)


async def v1_gecmisi_uret(ortam) -> WorkflowHistory:
    """Sürüm 1 ile bir fatura çalıştırıp olay geçmişini döndürür."""
    async with Worker(ortam.client, task_queue="test", workflows=[FaturaAkisiV1], activities=AKTIVITELER):
        tutamac = await ortam.client.start_workflow("FaturaAkisi", "Ayşe", id="test-fatura", task_queue="test")
        await tutamac.signal("onayla")
        await tutamac.result()
        return await tutamac.fetch_history()


@pytest.mark.asyncio
async def test_yamali_surum_eski_gecmisle_uyumlu(ortam):
    gecmis = await v1_gecmisi_uret(ortam)
    # Geçmiş JSON olarak dosyaya kaydedilip testlerde yeniden kullanılabilir
    gecmis = WorkflowHistory.from_json("test-fatura", gecmis.to_json())

    await Replayer(workflows=[FaturaAkisiV2]).replay_workflow(gecmis)      # hata yoksa uyumlu


@pytest.mark.asyncio
async def test_yamasiz_surum_eski_gecmisi_bozar(ortam):
    gecmis = await v1_gecmisi_uret(ortam)

    with pytest.raises(NondeterminismError):
        await Replayer(workflows=[FaturaAkisiV2Bozuk]).replay_workflow(gecmis)
# kontrol: pytest
