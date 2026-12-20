import sys
from pathlib import Path

import pytest_asyncio
from temporalio.testing import WorkflowEnvironment

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "bolum27"))


@pytest_asyncio.fixture
async def ortam():
    async with await WorkflowEnvironment.start_time_skipping() as env:
        yield env
# kontrol: atla
