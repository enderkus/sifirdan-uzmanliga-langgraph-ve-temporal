import asyncio
from dataclasses import dataclass, field

from temporalio import workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "oturum-kuyrugu"
TUR_BASINA_MESAJ = 3          # gerçekte binlerce; örnek kısa olsun diye 3


@dataclass
class OturumDurumu:
    kullanici: str
    toplam_mesaj: int = 0
    ozet: str = ""            # önceki turlardan taşınan özet bilgi
    tur: int = 1
    bekleyen: list[str] = field(default_factory=list)


@workflow.defn
class SohbetOturumu:
    def __init__(self) -> None:
        self.gelen: list[str] = []
        self.kapat = False

    @workflow.signal
    def mesaj(self, metin: str) -> None:
        self.gelen.append(metin)

    @workflow.signal
    def bitir(self) -> None:
        self.kapat = True

    @workflow.run
    async def run(self, durum: OturumDurumu) -> str:
        self.gelen = durum.bekleyen + self.gelen              # önceki turdan devreden mesajlar
        islenen = 0
        while True:
            await workflow.wait_condition(lambda: bool(self.gelen) or self.kapat)
            while self.gelen and islenen < TUR_BASINA_MESAJ:
                metin = self.gelen.pop(0)
                durum.toplam_mesaj += 1
                durum.ozet = metin                            # gerçekte: bir LLM activity'siyle özetleme
                islenen += 1
            if self.kapat and not self.gelen:
                return f"{durum.kullanici}: {durum.toplam_mesaj} mesaj, {durum.tur} tur. Son konu: {durum.ozet}"
            if islenen >= TUR_BASINA_MESAJ:
                await workflow.wait_condition(workflow.all_handlers_finished)
                workflow.logger.info("Tur %d bitti, yeni turla devam ediliyor", durum.tur)
                durum.tur += 1
                durum.bekleyen = self.gelen                   # işlenmemiş mesajları yeni tura taşı
                workflow.continue_as_new(durum)               # geçmişi sıfırla, aynı kimlikle devam et


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[SohbetOturumu]):
        tutamac = await client.start_workflow(SohbetOturumu.run, OturumDurumu("Derya"),
                                              id="oturum-derya", task_queue=KUYRUK)
        for i in range(1, 8):
            await client.get_workflow_handle("oturum-derya").signal(SohbetOturumu.mesaj, f"{i}. mesaj")
            await asyncio.sleep(0.2)
        await client.get_workflow_handle("oturum-derya").signal(SohbetOturumu.bitir)
        print(await tutamac.result())            # tutamaç, zincirdeki son çalıştırmanın sonucunu bekler

        await asyncio.sleep(1)                   # görünürlük (listeleme) kayıtları biraz gecikebilir
        calistirmalar = [w async for w in client.list_workflows('WorkflowId = "oturum-derya"')]
        print(f"'oturum-derya' kimliğiyle {len(calistirmalar)} çalıştırma: "
              f"{sorted(w.status.name for w in calistirmalar)}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
