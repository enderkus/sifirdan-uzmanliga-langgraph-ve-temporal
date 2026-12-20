"""pytest'in her test dosyasından önce otomatik yüklediği ortak ayarlar ve fikstürler."""
import sys
from pathlib import Path

import pytest_asyncio
from temporalio.testing import WorkflowEnvironment

# Önceki bölümlerde yazdığımız workflow'ları test edeceğiz
KOD = Path(__file__).parent.parent
for bolum in ("bolum22", "bolum23", "bolum24", "bolum25"):
    sys.path.insert(0, str(KOD / bolum))


@pytest_asyncio.fixture
async def ortam():
    """Her test için zamanı atlayabilen, geçici bir Temporal test sunucusu."""
    async with await WorkflowEnvironment.start_time_skipping() as env:
        yield env
# kontrol: atla
