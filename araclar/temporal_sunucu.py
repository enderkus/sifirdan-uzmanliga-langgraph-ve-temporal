"""Temporal CLI kurulu değilse, testler için localhost:7233'te geliştirme sunucusu açar.

temporalio paketi, gerekirse Temporal CLI'yı kendisi indirip çalıştırır.
Ctrl+C (ya da SIGTERM) gelene kadar açık kalır.
"""

import asyncio
import signal

from temporalio.testing import WorkflowEnvironment


async def main() -> None:
    ortam = await WorkflowEnvironment.start_local(port=7233, ui=True, ui_port=8233)
    print("Temporal geliştirme sunucusu hazır: localhost:7233 (arayüz: http://localhost:8233)")
    dur = asyncio.Event()
    dongu = asyncio.get_running_loop()
    for s in (signal.SIGINT, signal.SIGTERM):
        dongu.add_signal_handler(s, dur.set)
    await dur.wait()
    await ortam.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
