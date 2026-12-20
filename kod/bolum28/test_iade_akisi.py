"""Workflow testleri: sahte dil modeli düğümleri, zaman atlama ve yeniden oynatma."""
import asyncio
import time
from datetime import timedelta

import pytest
from temporalio.client import WorkflowUpdateFailedError
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Replayer, Worker

import veri
from graf import graf_olustur
from is_akisi import IadeAkisi
from paylasilan import IadeTalebi


def sahte_anlayici(kategori: str, siparis_no: str | None):
    async def talebi_anla(state):
        return {"kategori": kategori, "siparis_no": siparis_no, "ozet": "test talebi"}
    return talebi_anla


async def sahte_yanit_yaz(state):
    return {"musteri_yaniti": f"[{state['karar']}] {state['karar_nedeni']}"}


def eklenti(kategori: str = "iade", siparis_no: str | None = None) -> LangGraphPlugin:
    graf = graf_olustur(talebi_anla=sahte_anlayici(kategori, siparis_no), yanit_yaz=sahte_yanit_yaz)
    return LangGraphPlugin(graphs={"iade": graf})


def worker(ortam, **secenekler) -> Worker:
    return Worker(ortam.client, task_queue="t", workflows=[IadeAkisi], plugins=[eklenti(**secenekler)])


async def onay_bekleyene_kadar(tutamac):
    while (await tutamac.query(IadeAkisi.durum)).asama != "onay_bekliyor":
        await asyncio.sleep(0.1)


@pytest.mark.asyncio
async def test_kucuk_tutar_otomatik_onaylanir(ortam):
    async with worker(ortam, siparis_no="S-1001"):
        sonuc = await ortam.client.execute_workflow(
            IadeAkisi.run, IadeTalebi("Ayşe Kara", "..."), id="t1", task_queue="t")
    assert (sonuc.karar, sonuc.iade_no) == ("onay", "IADE-0001")
    assert "Kime: Ayşe Kara" in veri.GIDEN_KUTUSU.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_buyuk_tutar_yetkili_onayi_bekler(ortam):
    async with worker(ortam, siparis_no="S-1002"):
        tutamac = await ortam.client.start_workflow(
            IadeAkisi.run, IadeTalebi("Burak Şen", "..."), id="t2", task_queue="t")
        await onay_bekleyene_kadar(tutamac)
        assert not veri.IADE_DOSYASI.exists()                        # onay gelmeden para iadesi yok
        with pytest.raises(WorkflowUpdateFailedError):
            await tutamac.execute_update(IadeAkisi.karar_ver, "belki")
        await tutamac.execute_update(IadeAkisi.karar_ver, "Evet ")
        sonuc = await tutamac.result()
    assert (sonuc.karar, sonuc.iade_no) == ("onay", "IADE-0001")


@pytest.mark.asyncio
async def test_yetkili_karar_vermezse_48_saat_sonra_yonlendirilir(ortam):
    async with worker(ortam, siparis_no="S-1002"):
        bas = time.perf_counter()
        tutamac = await ortam.client.start_workflow(
            IadeAkisi.run, IadeTalebi("Burak Şen", "..."), id="t3", task_queue="t")
        await onay_bekleyene_kadar(tutamac)
        await ortam.sleep(timedelta(hours=47))
        assert (await tutamac.query(IadeAkisi.durum)).asama == "onay_bekliyor"    # 47. saatte hâlâ bekliyor
        sonuc = await tutamac.result()
    assert sonuc.karar == "yonlendir" and sonuc.iade_no is None
    assert time.perf_counter() - bas < 10


@pytest.mark.asyncio
async def test_baskasinin_siparisi_reddedilir(ortam):
    async with worker(ortam, siparis_no="S-1002"):
        sonuc = await ortam.client.execute_workflow(
            IadeAkisi.run, IadeTalebi("Ece Yıldız", "..."), id="t4", task_queue="t")
    assert sonuc.karar == "ret" and not veri.IADE_DOSYASI.exists()


@pytest.mark.asyncio
async def test_model_kacirirsa_siparis_no_mesajdan_bulunur(ortam):
    async with worker(ortam, siparis_no=None):
        sonuc = await ortam.client.execute_workflow(
            IadeAkisi.run, IadeTalebi("Ayşe Kara", "Kulaklığı (s-1001) iade etmek istiyorum"), id="t5",
            task_queue="t")
    assert sonuc.iade_no == "IADE-0001"


@pytest.mark.asyncio
async def test_gecmis_yeni_kodla_yeniden_oynatilabilir(ortam):
    async with worker(ortam, siparis_no="S-1002"):
        tutamac = await ortam.client.start_workflow(
            IadeAkisi.run, IadeTalebi("Burak Şen", "..."), id="t6", task_queue="t")
        await onay_bekleyene_kadar(tutamac)
        await tutamac.execute_update(IadeAkisi.karar_ver, "hayır")
        assert (await tutamac.result()).karar == "ret"
        gecmis = await tutamac.fetch_history()
    replayer = Replayer(workflows=[IadeAkisi], plugins=[eklenti(siparis_no="S-1002")])
    await replayer.replay_workflow(gecmis)                          # çelişki varsa NondeterminismError
# kontrol: pytest
