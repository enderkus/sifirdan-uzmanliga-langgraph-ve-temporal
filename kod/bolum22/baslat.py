"""Başlatıcı: Temporal'dan bir workflow çalıştırmasını başlatmasını ister."""
import asyncio

from temporalio.client import Client

from aktiviteler import OLAY_GUNLUGU
from is_akislari import SiparisAkisi
from paylasilan import GOREV_KUYRUGU, Siparis


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    siparis = Siparis("S-1001", "Deniz Yılmaz", 750.0, ["kitap", "ayraç"])

    sonuc = await client.execute_workflow(
        SiparisAkisi.run, siparis, id=f"siparis-{siparis.siparis_no}", task_queue=GOREV_KUYRUGU
    )
    print(f"Sonuç: {sonuc}")
    print(f"\nOlay günlüğü:\n{OLAY_GUNLUGU.read_text(encoding='utf-8')}")
    OLAY_GUNLUGU.unlink()


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; worker: calisan.py
