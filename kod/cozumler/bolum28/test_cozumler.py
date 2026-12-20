# Bölüm 28 — Alıştırma çözümlerinin testleri
import pytest
from temporalio.langgraph import LangGraphPlugin
from temporalio.worker import Worker

import veri
from cozumler import HatirlatmaliIadeAkisi, politika_karari_vip, yanit_sorunlari, yetkiliye_hatirlat
from graf import graf_olustur
from paylasilan import IadeTalebi

BUGUN = "2026-12-20"
SIPARIS = {"musteri": "Ali", "urun": "Telefon", "tutar": 4000.0, "teslim_tarihi": "2026-12-18"}


# --- Alıştırma 1 ---
@pytest.mark.parametrize("vip, tutar, beklenen", [
    (False, 4000.0, "insan_onayi"),
    (True, 4000.0, "onay"),
    (True, 5000.0, "onay"),
    (True, 5000.5, "insan_onayi"),
    (True, 500.0, "onay"),
])
def test_vip_politikasi(vip, tutar, beklenen):
    karar, _ = politika_karari_vip("iade", {**SIPARIS, "tutar": tutar}, "Ali", BUGUN, vip=vip)
    assert karar == beklenen


def test_vip_olmak_iade_suresini_uzatmaz():
    karar, _ = politika_karari_vip("iade", {**SIPARIS, "teslim_tarihi": "2026-11-01"}, "Ali", BUGUN, vip=True)
    assert karar == "ret"


# --- Alıştırma 2 ---
async def sahte_anla(state):
    return {"kategori": "iade", "siparis_no": "S-1002", "ozet": "test"}


async def sahte_yaz(state):
    return {"musteri_yaniti": state["karar"]}


def worker(ortam) -> Worker:
    eklenti = LangGraphPlugin(graphs={"iade": graf_olustur(talebi_anla=sahte_anla, yanit_yaz=sahte_yaz)})
    return Worker(ortam.client, task_queue="t", workflows=[HatirlatmaliIadeAkisi],
                  activities=[yetkiliye_hatirlat], plugins=[eklenti])


@pytest.mark.asyncio
async def test_karar_gelmezse_once_hatirlatma_sonra_yonlendirme(ortam):
    async with worker(ortam):
        sonuc = await ortam.client.execute_workflow(
            HatirlatmaliIadeAkisi.run, IadeTalebi("Burak Şen", "..."), id="h1", task_queue="t")
    kutu = veri.GIDEN_KUTUSU.read_text(encoding="utf-8")
    assert sonuc.karar == "yonlendir"
    assert kutu.index("Kime: Yetkili") < kutu.index("Kime: Burak Şen")      # önce hatırlatma


@pytest.mark.asyncio
async def test_hatirlatmadan_sonra_gelen_onay_kabul_edilir(ortam):
    async with worker(ortam):
        tutamac = await ortam.client.start_workflow(
            HatirlatmaliIadeAkisi.run, IadeTalebi("Burak Şen", "..."), id="h2", task_queue="t")
        while not (veri.GIDEN_KUTUSU.exists() and "Yetkili" in veri.GIDEN_KUTUSU.read_text(encoding="utf-8")):
            await ortam.sleep(3600)                                  # saat saat ilerle
        await tutamac.execute_update(HatirlatmaliIadeAkisi.karar_ver, "evet")
        sonuc = await tutamac.result()
    assert (sonuc.karar, sonuc.iade_no) == ("onay", "IADE-0001")


# --- Alıştırma 3 ---
IYI = "Sayın Cem Ak,\n\nİade talebiniz onaylanmıştır.\n\nMüşteri Hizmetleri"


@pytest.mark.parametrize("yanit, beklenen_sorun", [
    (IYI, None),
    ("Merhaba Cem Bey,\n\nİade talebiniz onaylanmıştır.\n\nMüşteri Hizmetleri", "hitap eksik"),
    ("Sayın Cem Ak, iade talebiniz onaylanmıştır.", "imza eksik"),
    ("Sayın Cem Ak, iade süreciRegarding your request, we will proceed. Müşteri Hizmetleri", "İngilizce kelimeler"),
    ("Sayın Cem Ak, iade süreciBaşladı. Müşteri Hizmetleri", "bozuk kelime birleşimi"),
])
def test_yanit_denetcisi(yanit, beklenen_sorun):
    sorunlar = yanit_sorunlari(yanit, "Cem Ak")
    if beklenen_sorun is None:
        assert sorunlar == []
    else:
        assert any(s.startswith(beklenen_sorun) for s in sorunlar), sorunlar
# kontrol: pytest
