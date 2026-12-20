# Bölüm 24 — Alıştırma çözümleri
import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client, WorkflowUpdateFailedError
from temporalio.exceptions import ApplicationError
from temporalio.worker import Worker

KUYRUK = "bolum24-cozum"


# --- Alıştırma 1: İki aşamalı onay ---
@dataclass
class Talep:
    calisan: str
    tutar: float


@workflow.defn
class IkiAsamaliOnay:
    def __init__(self) -> None:
        self.onaylar: dict[str, bool] = {}
        self.gerekenler: list[str] = []

    @workflow.signal
    def karar(self, onaylayici: str, onay: bool) -> None:
        self.onaylar[onaylayici] = onay

    @workflow.query
    def durum(self) -> str:
        bekleyen = [k for k in self.gerekenler if k not in self.onaylar]
        return f"gelen: {sorted(self.onaylar)}, beklenen: {bekleyen}"

    @workflow.run
    async def run(self, talep: Talep) -> str:
        self.gerekenler = ["yönetici", "finans"] if talep.tutar > 10_000 else ["yönetici"]
        await workflow.wait_condition(
            lambda: all(k in self.onaylar for k in self.gerekenler) or False in self.onaylar.values()
        )
        if all(self.onaylar.get(k) for k in self.gerekenler):
            return f"{talep.tutar} TL onaylandı ({', '.join(self.gerekenler)})"
        return "reddedildi"


# --- Alıştırma 2: Sepetten çıkarma ve terk edilme ---
@workflow.defn
class Sepet:
    def __init__(self) -> None:
        self.urunler: list[str] = []
        self.son_islem = 0
        self.odendi = False

    @workflow.update
    def urun_ekle(self, urun: str) -> list[str]:
        self.urunler.append(urun)
        self.son_islem += 1
        return self.urunler

    @workflow.update
    def urun_cikar(self, urun: str) -> list[str]:
        self.urunler.remove(urun)
        self.son_islem += 1
        return self.urunler

    @urun_cikar.validator
    def urun_cikar_dogrula(self, urun: str) -> None:
        if urun not in self.urunler:
            raise ApplicationError(f"'{urun}' sepette yok")

    @workflow.run
    async def run(self, hareketsizlik_sn: float) -> str:
        while True:
            onceki = self.son_islem
            try:
                await workflow.wait_condition(lambda: self.son_islem != onceki or self.odendi,
                                              timeout=timedelta(seconds=hareketsizlik_sn))
            except asyncio.TimeoutError:
                return f"terk edildi (sepette {self.urunler})"
            if self.odendi:
                return "ödendi"


# --- Alıştırma 3: İlerleme sorgusu ---
@activity.defn
async def belge_isle(no: int) -> None:
    await asyncio.sleep(0.3)


@workflow.defn
class BelgeIsleme:
    def __init__(self) -> None:
        self.biten = 0
        self.toplam = 0

    @workflow.query
    def ilerleme(self) -> str:
        return f"{self.biten}/{self.toplam} belge işlendi"

    @workflow.run
    async def run(self, toplam: int) -> str:
        self.toplam = toplam
        for no in range(1, toplam + 1):
            await workflow.execute_activity(belge_isle, no, start_to_close_timeout=timedelta(seconds=10))
            self.biten = no
        return "bitti"


# --- Alıştırma 4: Sinyalle başlatma ---
@workflow.defn
class DestekSohbeti:
    def __init__(self) -> None:
        self.mesajlar: list[str] = []
        self.kapandi = False

    @workflow.signal
    def mesaj(self, metin: str) -> None:
        self.mesajlar.append(metin)

    @workflow.signal
    def kapat(self) -> None:
        self.kapandi = True

    @workflow.query
    def gecmis(self) -> list[str]:
        return self.mesajlar

    @workflow.run
    async def run(self) -> int:
        await workflow.wait_condition(lambda: self.kapandi)
        return len(self.mesajlar)


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, activities=[belge_isle],
                      workflows=[IkiAsamaliOnay, Sepet, BelgeIsleme, DestekSohbeti]):
        print("=== Alıştırma 1 ===")
        t = await client.start_workflow(IkiAsamaliOnay.run, Talep("Selin", 25_000), id="c24-onay", task_queue=KUYRUK)
        await t.signal(IkiAsamaliOnay.karar, args=["yönetici", True])
        print(await t.query(IkiAsamaliOnay.durum))
        await t.signal(IkiAsamaliOnay.karar, args=["finans", True])
        print(await t.result())

        print("\n=== Alıştırma 2 ===")
        s = await client.start_workflow(Sepet.run, 2.0, id="c24-sepet", task_queue=KUYRUK)
        await s.execute_update(Sepet.urun_ekle, "kahve")
        await s.execute_update(Sepet.urun_ekle, "fincan")
        print(await s.execute_update(Sepet.urun_cikar, "kahve"))
        try:
            await s.execute_update(Sepet.urun_cikar, "çaydanlık")
        except WorkflowUpdateFailedError as hata:
            print(f"reddedildi: {hata.cause}")
        print(await s.result())

        print("\n=== Alıştırma 3 ===")
        b = await client.start_workflow(BelgeIsleme.run, 5, id="c24-belge", task_queue=KUYRUK)
        gorulen = []
        while (await b.describe()).status.name == "RUNNING":
            gorulen.append(await b.query(BelgeIsleme.ilerleme))
            await asyncio.sleep(0.5)
        print(f"görülen ilerlemelerden bazıları: {sorted(set(gorulen))[:3]} ... sonuç: {await b.result()}")

        print("\n=== Alıştırma 4 ===")
        for metin in ("Merhaba", "Siparişim gelmedi", "Numara: S-1001"):
            tutamac = await client.start_workflow(DestekSohbeti.run, id="c24-sohbet-musteri-7", task_queue=KUYRUK,
                                                  start_signal="mesaj", start_signal_args=[metin])
        print(await tutamac.query(DestekSohbeti.gecmis))
        await tutamac.signal(DestekSohbeti.kapat)
        print(f"toplam mesaj: {await tutamac.result()}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
