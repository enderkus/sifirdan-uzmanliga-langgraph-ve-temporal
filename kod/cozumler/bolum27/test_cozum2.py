# Bölüm 27 — Alıştırma 2: Onay süresinin zaman atlamalı testi
import time
from datetime import timedelta

import pytest
from langgraph.graph import END, START, StateGraph
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Worker

from onayli_transfer import OnayliTransfer, TransferTalebi, soruyu_bekle
from transfer_grafi import AKTIVITE, Durum, onay_iste, reddet, transfer_yap, yonlendir

GUN = 24 * 3600


async def sahte_talebi_coz(state: Durum) -> Durum:         # model yerine sabit sonuç
    return {"alici": "Ali Demir", "tutar": 1000.0}


def sahte_graf() -> StateGraph:
    kurucu = StateGraph(Durum)
    kurucu.add_node("talebi_coz", sahte_talebi_coz, metadata=AKTIVITE)
    kurucu.add_node("onay_iste", onay_iste, metadata={"execute_in": "workflow"})
    kurucu.add_node("transfer_yap", transfer_yap, metadata=AKTIVITE)
    kurucu.add_node("reddet", reddet, metadata={"execute_in": "workflow"})
    kurucu.add_edge(START, "talebi_coz")
    kurucu.add_edge("talebi_coz", "onay_iste")
    kurucu.add_conditional_edges("onay_iste", yonlendir)
    kurucu.add_edge("transfer_yap", END)
    kurucu.add_edge("reddet", END)
    return kurucu


def worker(ortam) -> Worker:
    eklenti = LangGraphPlugin(graphs={"transfer": sahte_graf()})
    return Worker(ortam.client, task_queue="t", workflows=[OnayliTransfer], plugins=[eklenti])


@pytest.mark.asyncio
async def test_cevap_gelmezse_transfer_yapilmaz(ortam):
    async with worker(ortam):
        bas = time.perf_counter()
        sonuc = await ortam.client.execute_workflow(
            OnayliTransfer.run, TransferTalebi("Ali'ye bin lira", GUN), id="a", task_queue="t")
    assert sonuc == "Transfer yapılmadı (karar: zaman aşımı)"
    assert time.perf_counter() - bas < 10                     # 24 saatlik bekleme atlandı


@pytest.mark.asyncio
async def test_23_saat_sonra_gelen_onay_kabul_edilir(ortam):
    async with worker(ortam):
        tutamac = await ortam.client.start_workflow(
            OnayliTransfer.run, TransferTalebi("Ali'ye bin lira", GUN), id="b", task_queue="t")
        assert "Ali Demir" in await soruyu_bekle(tutamac)
        await ortam.sleep(timedelta(hours=23))
        assert await tutamac.query(OnayliTransfer.bekleyen_soru) is not None   # hâlâ bekliyor
        await tutamac.signal(OnayliTransfer.cevap_ver, "evet")
        assert await tutamac.result() == "1000 TL Ali Demir hesabına gönderildi"
# kontrol: pytest
