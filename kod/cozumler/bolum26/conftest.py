import sys
from pathlib import Path

import pytest_asyncio
from temporalio.testing import WorkflowEnvironment

KOD = Path(__file__).parent.parent.parent
for bolum in ("bolum24", "bolum25"):
    sys.path.insert(0, str(KOD / bolum))


@pytest_asyncio.fixture
async def ortam():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        yield env
# kontrol: atla
