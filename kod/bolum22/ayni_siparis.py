import asyncio

from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis


async def siparis_baslat(client: Client, siparis: Siparis) -> None:
    try:
        await client.start_workflow(
            SiparisAkisi.run, siparis,
            id=f"siparis-{siparis.siparis_no}",                    # iş anlamı taşıyan kimlik
            task_queue=GOREV_KUYRUGU,
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,  # biten kimlik de tekrar kullanılamasın
        )
        print(f"{siparis.siparis_no}: başlatıldı")
    except WorkflowAlreadyStartedError:
        print(f"{siparis.siparis_no}: REDDEDİLDİ, bu sipariş zaten işlendi ya da işleniyor")


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    siparis = Siparis("S-3003", "Ece Kara", 420.0, ["defter"])

    await siparis_baslat(client, siparis)
    await siparis_baslat(client, siparis)        # kullanıcı "Satın al"a iki kez bastı

    await client.get_workflow_handle("siparis-S-3003").result()
    print("İlk çalıştırma bitti.")
    await siparis_baslat(client, siparis)        # bir gün sonra aynı istek yeniden geldi

    odemeler = OLAY_GUNLUGU.read_text(encoding="utf-8").count("karttan") if OLAY_GUNLUGU.exists() else 0
    print(f"Bu programın yol açtığı karttan çekim sayısı: {odemeler}")
    OLAY_GUNLUGU.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; worker: calisan.py
