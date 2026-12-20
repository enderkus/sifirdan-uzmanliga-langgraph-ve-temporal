"""Yetkili paneli: onay bekleyen iade taleplerini listeler ve kararları workflow'lara iletir."""
import asyncio

from temporalio.client import Client, WorkflowUpdateFailedError

from is_akisi import IadeAkisi
from veri import GIDEN_KUTUSU, IADE_DOSYASI


async def bekleyenleri_bul(client: Client) -> list:
    bekleyenler = []
    async for kayit in client.list_workflows('WorkflowType = "IadeAkisi" AND ExecutionStatus = "Running"'):
        tutamac = client.get_workflow_handle_for(IadeAkisi.run, kayit.id)   # sonuç tipini bilen tutamaç
        durum = await tutamac.query(IadeAkisi.durum)
        if durum.asama == "onay_bekliyor":
            bekleyenler.append((tutamac, durum.bekleyen_soru))
    return bekleyenler


async def main():
    client = await Client.connect("localhost:7233")
    bekleyenler = await bekleyenleri_bul(client)
    print(f"Onay bekleyen {len(bekleyenler)} talep var.")
    for tutamac, soru in bekleyenler:
        print(f"\n[{tutamac.id}] {soru}")
        while True:
            karar = input("Kararınız: ")
            try:
                print(await tutamac.execute_update(IadeAkisi.karar_ver, karar))
                break
            except WorkflowUpdateFailedError as hata:
                print(f"Kabul edilmedi: {hata.cause.message}")
        sonuc = await tutamac.result()
        print(f"Sonuç: {sonuc.karar} [{sonuc.iade_no}] - {sonuc.karar_nedeni}")
    print(f"\nİade kayıtları:\n{IADE_DOSYASI.read_text(encoding='utf-8')}")
    print(f"\nGiden kutusunun son mesajı:\n{GIDEN_KUTUSU.read_text(encoding='utf-8').split('-' * 40)[-2].strip()}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal; llm; worker: calisan.py; girdi: belki\nevet
