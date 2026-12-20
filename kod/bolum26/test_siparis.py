import pytest
from temporalio import activity
from temporalio.client import WorkflowFailureError
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

from is_akislari import SiparisAkisi           # 22. bölümdeki sipariş workflow'u
from paylasilan import Siparis, SiparisSonucu

SIPARIS = Siparis("T-1", "Test Müşterisi", 100.0, ["kalem"])
CAGRILAR: list[str] = []


# Gerçek activity'lerin yerine geçen sahteler: aynı adlarla kaydediliyorlar
@activity.defn(name="karttan_cek")
async def sahte_karttan_cek(siparis: Siparis) -> str:
    CAGRILAR.append("karttan_cek")
    return "SAHTE-ODEME"


@activity.defn(name="stok_ayir")
async def sahte_stok_ayir(siparis: Siparis) -> None:
    CAGRILAR.append("stok_ayir")


@activity.defn(name="kargoya_ver")
async def sahte_kargoya_ver(siparis: Siparis) -> str:
    CAGRILAR.append("kargoya_ver")
    return "SAHTE-KARGO"


@activity.defn(name="kargoya_ver")
async def bozuk_kargoya_ver(siparis: Siparis) -> str:
    raise ApplicationError("kargo şirketi bu adrese teslimat yapmıyor", non_retryable=True)


@pytest.mark.asyncio
async def test_siparis_adimlari_sirayla_calisir(ortam):
    CAGRILAR.clear()
    async with Worker(ortam.client, task_queue="test", workflows=[SiparisAkisi],
                      activities=[sahte_karttan_cek, sahte_stok_ayir, sahte_kargoya_ver]):
        sonuc = await ortam.client.execute_workflow(SiparisAkisi.run, SIPARIS, id="test-siparis", task_queue="test")

    assert sonuc == SiparisSonucu("T-1", "SAHTE-ODEME", "SAHTE-KARGO")
    assert CAGRILAR == ["karttan_cek", "stok_ayir", "kargoya_ver"]


@pytest.mark.asyncio
async def test_kargo_hatasi_workflowu_basarisiz_kilar(ortam):
    async with Worker(ortam.client, task_queue="test", workflows=[SiparisAkisi],
                      activities=[sahte_karttan_cek, sahte_stok_ayir, bozuk_kargoya_ver]):
        with pytest.raises(WorkflowFailureError) as hata:
            await ortam.client.execute_workflow(SiparisAkisi.run, SIPARIS, id="test-siparis-2", task_queue="test")

    assert isinstance(hata.value.cause, ActivityError)
    assert "teslimat yapmıyor" in str(hata.value.cause.cause)
# kontrol: pytest
