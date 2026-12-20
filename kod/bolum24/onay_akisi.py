import asyncio
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "masraf-kuyrugu"


@dataclass
class Masraf:
    calisan: str
    aciklama: str
    tutar: float
    onay_suresi_sn: float = 3 * 24 * 3600          # timedelta JSON'a çevrilemez; saniye taşıyoruz


@dataclass
class Karar:
    onaylandi: bool
    yonetici: str
    not_: str = ""


@activity.defn
async def odeme_yap(masraf: Masraf) -> str:
    return f"{masraf.calisan} hesabına {masraf.tutar} TL ödendi"


@workflow.defn
class MasrafOnayi:
    def __init__(self) -> None:
        self.karar: Karar | None = None
        self.asama = "onay bekleniyor"

    @workflow.signal
    async def karar_ver(self, karar: Karar) -> None:          # dışarıdan gelen tek yönlü mesaj
        self.karar = karar

    @workflow.query
    def durum(self) -> str:                                   # salt okunur bilgi
        return self.asama

    @workflow.run
    async def run(self, masraf: Masraf) -> str:
        bekleme_suresi = timedelta(seconds=masraf.onay_suresi_sn)
        try:
            # Bir karar gelene kadar ya da süre dolana kadar bekle (dayanıklı bir bekleme)
            await workflow.wait_condition(lambda: self.karar is not None, timeout=bekleme_suresi)
        except asyncio.TimeoutError:
            self.asama = "zaman aşımı"
            return f"Otomatik ret: {bekleme_suresi.total_seconds():.0f} sn içinde karar verilmedi"

        if not self.karar.onaylandi:
            self.asama = "reddedildi"
            return f"Reddedildi ({self.karar.yonetici}): {self.karar.not_}"

        self.asama = "ödeniyor"
        sonuc = await workflow.execute_activity(odeme_yap, masraf, start_to_close_timeout=timedelta(seconds=10))
        self.asama = "tamamlandı"
        return f"Onaylandı ({self.karar.yonetici}). {sonuc}"


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[MasrafOnayi], activities=[odeme_yap]):
        # 1) Yönetici onaylıyor
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Selin", "İzmir fuarı konaklama", 4800.0),
            id="masraf-101", task_queue=KUYRUK,
        )
        print(f"masraf-101 durumu: {await tutamac.query(MasrafOnayi.durum)}")
        await tutamac.signal(MasrafOnayi.karar_ver, Karar(True, "Burak Bey"))
        print(f"masraf-101 sonucu: {await tutamac.result()}")
        print(f"masraf-101 durumu: {await tutamac.query(MasrafOnayi.durum)}\n")

        # 2) Yönetici reddediyor
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Okan", "Yeni koltuk", 15000.0),
            id="masraf-102", task_queue=KUYRUK,
        )
        await tutamac.signal(MasrafOnayi.karar_ver, Karar(False, "Burak Bey", "Bütçe bu çeyrek dolu"))
        print(f"masraf-102 sonucu: {await tutamac.result()}\n")

        # 3) Kimse karar vermiyor (örnek hızlı bitsin diye onay süresi 3 sn)
        tutamac = await client.start_workflow(
            MasrafOnayi.run, Masraf("Ece", "Kitap", 350.0, onay_suresi_sn=3),
            id="masraf-103", task_queue=KUYRUK,
        )
        print(f"masraf-103 sonucu: {await tutamac.result()}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
