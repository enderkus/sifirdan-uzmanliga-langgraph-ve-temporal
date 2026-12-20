import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "bolum28"))

import pytest
import pytest_asyncio
from temporalio.testing import WorkflowEnvironment

import veri


@pytest_asyncio.fixture
async def ortam():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        yield env


@pytest.fixture(autouse=True)
def gecici_dosyalar(tmp_path, monkeypatch):
    monkeypatch.setattr(veri, "IADE_DOSYASI", tmp_path / "iadeler.json")
    monkeypatch.setattr(veri, "GIDEN_KUTUSU", tmp_path / "giden_kutusu.txt")
# kontrol: atla
