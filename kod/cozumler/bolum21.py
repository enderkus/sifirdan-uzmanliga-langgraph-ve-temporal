# Bölüm 21 — Alıştırma çözümleri (2 ve 3; 1 ve 4 metin üzerinde yapılır, cevap 4 aşağıda yorum olarak)
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker

KUYRUK = "bolum21-cozum"


@activity.defn
async def selam_hazirla(ad: str) -> str:
    return f"Merhaba, {ad}!"


@activity.defn
async def buyuk_harfe_cevir(metin: str) -> str:
    return metin.replace("i", "İ").upper()          # Türkçe büyük harf: i -> İ


@workflow.defn
class IkiAdimliSelam:
    @workflow.run
    async def run(self, ad: str) -> str:
        zaman_asimi = timedelta(seconds=10)
        selam = await workflow.execute_activity(selam_hazirla, ad, start_to_close_timeout=zaman_asimi)
        return await workflow.execute_activity(buyuk_harfe_cevir, selam, start_to_close_timeout=zaman_asimi)


async def main():
    client = await Client.connect("localhost:7233")

    # Alıştırma 2: Worker yokken başlat, durumuna bak
    tutamac = await client.start_workflow(IkiAdimliSelam.run, "Elif", id="bolum21-workersiz", task_queue=KUYRUK)
    await asyncio.sleep(2)
    print(f"Worker yokken durum: {(await tutamac.describe()).status.name}")
    olaylar = [o.WhichOneof("attributes").removesuffix("_event_attributes")
               async for o in tutamac.fetch_history_events()]
    print(f"Geçmiş burada duruyor: {olaylar}")

    async with Worker(client, task_queue=KUYRUK, workflows=[IkiAdimliSelam],
                      activities=[selam_hazirla, buyuk_harfe_cevir]):
        print(f"Worker gelince sonuç: {await client.get_workflow_handle('bolum21-workersiz').result()}")

        # Alıştırma 3: Olay sayısı
        await client.execute_workflow(IkiAdimliSelam.run, "Mert", id="bolum21-iki-adim", task_queue=KUYRUK)
        sayi = len([o async for o in client.get_workflow_handle("bolum21-iki-adim").fetch_history_events()])
        print(f"İki activity'li workflow'un olay sayısı: {sayi}")
        # 11 olaylı tek activity'li geçmişe, ikinci activity için 3 activity olayı
        # (scheduled, started, completed) ve sonucu işleyen 3 workflow görevi olayı eklenir: 11 + 6 = 17.


if __name__ == "__main__":
    asyncio.run(main())

# Alıştırma 4:
# (a) LLM'den özet: activity (ağ isteği, her seferinde farklı sonuç, başarısız olabilir).
# (b) "1000 TL'den fazlaysa onay iste": workflow (girdilere bağlı, belirlenimci bir karar).
# (c) Dosyaya rapor yazmak: activity (dış dünyaya yan etki).
# (d) Activity sonuçlarını listede birleştirmek: workflow (saf, belirlenimci hesap).
# (e) Bugünün tarihi: workflow.now() ile workflow'da (kayıtlı zaman) ya da bir activity'de;
#     datetime.now() workflow içinde kullanılamaz.
# kontrol: temporal
