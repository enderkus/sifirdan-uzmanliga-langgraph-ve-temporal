import dataclasses

import pytest
from temporalio.testing import ActivityEnvironment

from kalp_atisi import belgeleri_isle          # 23. bölümdeki kalp atışlı activity


@pytest.mark.asyncio
async def test_ilk_deneme_altinci_belgede_coker():
    ortam = ActivityEnvironment()
    kalp_atislari = []
    ortam.on_heartbeat = lambda *ayrintilar: kalp_atislari.append(ayrintilar[0])

    with pytest.raises(RuntimeError, match="6. belgede"):
        await ortam.run(belgeleri_isle, 10)
    assert kalp_atislari == [1, 2, 3, 4, 5]


@pytest.mark.asyncio
async def test_ikinci_deneme_kaldigi_yerden_devam_eder():
    ortam = ActivityEnvironment()
    # İkinci denemeyi ve önceki denemenin son kalp atışını taklit ediyoruz
    ortam.info = dataclasses.replace(ortam.info, attempt=2, heartbeat_details=[5])
    kalp_atislari = []
    ortam.on_heartbeat = lambda *ayrintilar: kalp_atislari.append(ayrintilar[0])

    sonuc = await ortam.run(belgeleri_isle, 10)

    assert sonuc == "10 belge işlendi"
    assert kalp_atislari == [6, 7, 8, 9, 10]
# kontrol: pytest
