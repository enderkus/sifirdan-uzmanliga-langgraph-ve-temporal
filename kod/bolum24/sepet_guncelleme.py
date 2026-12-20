import asyncio
from dataclasses import dataclass, field

from temporalio import workflow
from temporalio.client import Client, WorkflowUpdateFailedError
from temporalio.exceptions import ApplicationError
from temporalio.worker import Worker

KUYRUK = "sepet-kuyrugu"
FIYATLAR = {"kahve": 180.0, "fincan": 95.0, "değirmen": 1250.0}


@dataclass
class SepetDurumu:
    urunler: list[str] = field(default_factory=list)
    toplam: float = 0.0


@workflow.defn
class AlisverisSepeti:
    def __init__(self) -> None:
        self.sepet = SepetDurumu()
        self.odendi = False

    @workflow.update
    async def urun_ekle(self, urun: str) -> float:          # iki yönlü: değiştirir ve cevap döner
        self.sepet.urunler.append(urun)
        self.sepet.toplam += FIYATLAR[urun]
        return self.sepet.toplam

    @urun_ekle.validator
    def urun_ekle_dogrula(self, urun: str) -> None:          # güncelleme kabul edilmeden önce çalışır
        if self.odendi:
            raise ApplicationError("Sepet ödendi, artık ürün eklenemez")
        if urun not in FIYATLAR:
            raise ApplicationError(f"'{urun}' katalogda yok")

    @workflow.query
    def icerik(self) -> SepetDurumu:
        return self.sepet

    @workflow.signal
    def ode(self) -> None:
        self.odendi = True

    @workflow.run
    async def run(self, musteri: str) -> str:
        await workflow.wait_condition(lambda: self.odendi)
        await workflow.wait_condition(workflow.all_handlers_finished)   # yarım kalan işleyici olmasın
        return f"{musteri}: {len(self.sepet.urunler)} ürün, {self.sepet.toplam} TL ödendi"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[AlisverisSepeti]):
        sepet = await client.start_workflow(AlisverisSepeti.run, "Mert", id="sepet-mert", task_queue=KUYRUK)

        for urun in ("kahve", "fincan", "çaydanlık", "fincan"):
            try:
                toplam = await sepet.execute_update(AlisverisSepeti.urun_ekle, urun)
                print(f"+ {urun:<10} -> toplam {toplam} TL")
            except WorkflowUpdateFailedError as hata:
                print(f"x {urun:<10} -> reddedildi: {hata.cause}")

        print(f"Sepet: {await sepet.query(AlisverisSepeti.icerik)}")
        await sepet.signal(AlisverisSepeti.ode)
        print(await sepet.result())


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
