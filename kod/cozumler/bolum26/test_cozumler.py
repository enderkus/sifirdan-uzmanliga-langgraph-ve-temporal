# Bölüm 26 — Alıştırma çözümleri
import time

import pytest
from temporalio import activity
from temporalio.client import WorkflowFailureError, WorkflowUpdateFailedError
from temporalio.exceptions import ApplicationError
from temporalio.worker import Worker

from iptal import Rezervasyon
from saga import Seyahat, SeyahatPlani
from sepet_guncelleme import AlisverisSepeti
from zamanlayici import DenemeSuresi

KAYIT: list[str] = []


# --- Alıştırma 1 ---
@activity.defn(name="hatirlatma_gonder")
async def sahte_hatirlatma(mesaj: str) -> None:
    KAYIT.append(mesaj)


@pytest.mark.asyncio
async def test_deneme_suresi_uc_hatirlatma(ortam):
    KAYIT.clear()
    async with Worker(ortam.client, task_queue="t", workflows=[DenemeSuresi], activities=[sahte_hatirlatma]):
        bas = time.perf_counter()
        sonuc = await ortam.client.execute_workflow(DenemeSuresi.run, args=["Zeynep", 86400], id="d", task_queue="t")
    assert sonuc == "Zeynep için deneme süresi bitti"
    assert [m.split()[-3] for m in KAYIT] == ["3", "2", "1"]          # "... bitmesine 3 gün kaldı"
    assert time.perf_counter() - bas < 5


# --- Alıştırma 2 ---
def sahte(ad: str, donus=None, hata: bool = False):
    @activity.defn(name=ad)
    async def _sahte(*args):
        KAYIT.append(ad)
        if hata:
            raise ApplicationError(f"{ad} başarısız", non_retryable=True)
        return donus
    return _sahte


def saga_aktiviteleri(arac_hatali: bool):
    return [sahte("ucak_ayir", "U1"), sahte("ucak_iptal"), sahte("otel_ayir", "O1"), sahte("otel_iptal"),
            sahte("arac_kirala", "A1", hata=arac_hatali)]


@pytest.mark.asyncio
async def test_aracsiz_seyahatte_telafi_yok(ortam):
    KAYIT.clear()
    async with Worker(ortam.client, task_queue="t", workflows=[SeyahatPlani], activities=saga_aktiviteleri(True)):
        await ortam.client.execute_workflow(SeyahatPlani.run, Seyahat("A", "Van", False), id="s1", task_queue="t")
    assert KAYIT == ["ucak_ayir", "otel_ayir"]


@pytest.mark.asyncio
async def test_arac_hatasinda_ters_sirali_telafi(ortam):
    KAYIT.clear()
    async with Worker(ortam.client, task_queue="t", workflows=[SeyahatPlani], activities=saga_aktiviteleri(True)):
        sonuc = await ortam.client.execute_workflow(SeyahatPlani.run, Seyahat("K", "Kars", True), id="s2",
                                                    task_queue="t")
    assert KAYIT == ["ucak_ayir", "otel_ayir", "arac_kirala", "otel_iptal", "ucak_iptal"]
    assert "iptal edildi" in sonuc


# --- Alıştırma 3 ---
@pytest.mark.asyncio
async def test_katalog_disi_urun_reddedilir(ortam):
    async with Worker(ortam.client, task_queue="t", workflows=[AlisverisSepeti]):
        sepet = await ortam.client.start_workflow(AlisverisSepeti.run, "Mert", id="sp", task_queue="t")
        await sepet.execute_update(AlisverisSepeti.urun_ekle, "kahve")
        with pytest.raises(WorkflowUpdateFailedError):
            await sepet.execute_update(AlisverisSepeti.urun_ekle, "çaydanlık")
        icerik = await sepet.query(AlisverisSepeti.icerik)
        assert icerik.urunler == ["kahve"] and icerik.toplam == 180.0
        await sepet.signal(AlisverisSepeti.ode)
        await sepet.result()


# --- Alıştırma 4 ---
@pytest.mark.asyncio
async def test_iptalde_temizlik_yapilir(ortam):
    KAYIT.clear()
    aktiviteler = [sahte("oda_ayir", "REZ-1"), sahte("ayirmayi_birak")]
    async with Worker(ortam.client, task_queue="t", workflows=[Rezervasyon], activities=aktiviteler):
        tutamac = await ortam.client.start_workflow(Rezervasyon.run, "Otel", id="r", task_queue="t")
        while "oda_ayir" not in KAYIT:                # oda ayrılana kadar bekle
            await ortam.sleep(1)
        await tutamac.cancel()
        with pytest.raises(WorkflowFailureError):
            await tutamac.result()
        assert (await tutamac.describe()).status.name == "CANCELED"
    assert KAYIT == ["oda_ayir", "ayirmayi_birak"]
# kontrol: pytest
