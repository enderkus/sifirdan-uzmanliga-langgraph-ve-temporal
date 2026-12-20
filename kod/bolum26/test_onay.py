import time
from datetime import timedelta

import pytest
from temporalio.worker import Worker

from onay_akisi import Karar, Masraf, MasrafOnayi, odeme_yap     # 24. bölümdeki onay akışı


@pytest.mark.asyncio
async def test_onaylanan_masraf_odenir(ortam):
    async with Worker(ortam.client, task_queue="test", workflows=[MasrafOnayi], activities=[odeme_yap]):
        tutamac = await ortam.client.start_workflow(
            MasrafOnayi.run, Masraf("Selin", "Fuar", 4800.0), id="test-onay-1", task_queue="test")
        assert await tutamac.query(MasrafOnayi.durum) == "onay bekleniyor"

        await tutamac.signal(MasrafOnayi.karar_ver, Karar(True, "Burak"))

        assert "4800.0 TL ödendi" in await tutamac.result()
        assert await tutamac.query(MasrafOnayi.durum) == "tamamlandı"


@pytest.mark.asyncio
async def test_uc_gun_karar_gelmezse_otomatik_ret(ortam):
    async with Worker(ortam.client, task_queue="test", workflows=[MasrafOnayi], activities=[odeme_yap]):
        bas = time.perf_counter()
        sonuc = await ortam.client.execute_workflow(
            MasrafOnayi.run, Masraf("Ece", "Kitap", 350.0), id="test-onay-2", task_queue="test")
        gecen = time.perf_counter() - bas

    assert sonuc.startswith("Otomatik ret")
    assert gecen < 5                     # üç günlük bekleme birkaç saniyeden kısa sürdü


@pytest.mark.asyncio
async def test_iki_gun_sonra_gelen_karar_hala_gecerli(ortam):
    async with Worker(ortam.client, task_queue="test", workflows=[MasrafOnayi], activities=[odeme_yap]):
        tutamac = await ortam.client.start_workflow(
            MasrafOnayi.run, Masraf("Okan", "Koltuk", 9000.0), id="test-onay-3", task_queue="test")

        await ortam.sleep(timedelta(days=2))                     # test sunucusunun saatini ileri sar
        assert await tutamac.query(MasrafOnayi.durum) == "onay bekleniyor"

        await tutamac.signal(MasrafOnayi.karar_ver, Karar(False, "Burak", "bütçe yok"))
        assert await tutamac.result() == "Reddedildi (Burak): bütçe yok"
# kontrol: pytest
