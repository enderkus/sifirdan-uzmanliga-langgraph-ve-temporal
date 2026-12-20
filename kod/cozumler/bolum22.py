# Bölüm 22 — Alıştırma çözümleri
import asyncio
import sys
import time
from datetime import timedelta
from pathlib import Path

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    # Bu dosya kum havuzunda da içe aktarılır; Path.resolve() gibi dosya sistemi çağrıları orada
    # yasak olduğundan, 22. bölümün modüllerinin yolunu da bu bloğun içinde ekliyoruz.
    sys.path.insert(0, str(Path(__file__).parent.parent / "bolum22"))
    from aktiviteler import OLAY_GUNLUGU, gunluge_yaz, kargoya_ver, karttan_cek, stok_ayir
    from paylasilan import Siparis, SiparisSonucu

KUYRUK = "bolum22-cozum"
ZAMAN_ASIMI = timedelta(seconds=10)


# --- Alıştırma 1: Eşgüdümlü bildirim ---
@activity.defn
async def musteriye_bildir(siparis: Siparis, takip_no: str) -> None:
    info = activity.info()
    anahtar = f"{info.workflow_id}-{info.activity_type}"        # eşgüdüm anahtarı
    if OLAY_GUNLUGU.exists() and anahtar in OLAY_GUNLUGU.read_text(encoding="utf-8"):
        gunluge_yaz(f"bildirim zaten gönderilmiş, atlandı [{anahtar}]")
        return
    gunluge_yaz(f"{siparis.musteri}'a e-posta gönderildi: {takip_no} [{anahtar}]")


@workflow.defn
class BildirimliSiparis:
    @workflow.run
    async def run(self, siparis: Siparis) -> SiparisSonucu:
        odeme = await workflow.execute_activity(karttan_cek, siparis, start_to_close_timeout=ZAMAN_ASIMI)
        await workflow.execute_activity(stok_ayir, siparis, start_to_close_timeout=ZAMAN_ASIMI)
        takip = await workflow.execute_activity(kargoya_ver, siparis, start_to_close_timeout=ZAMAN_ASIMI)
        await workflow.execute_activity(musteriye_bildir, args=[siparis, takip], start_to_close_timeout=ZAMAN_ASIMI)
        return SiparisSonucu(siparis.siparis_no, odeme, takip)


# --- Alıştırma 2: Paralel adımlar ---
@activity.defn
async def kargo_teklifi_al(siparis: Siparis) -> float:
    await asyncio.sleep(1)
    return 49.9


@workflow.defn
class ParalelSiparis:
    @workflow.run
    async def run(self, siparis: Siparis) -> str:
        await workflow.execute_activity(karttan_cek, siparis, start_to_close_timeout=ZAMAN_ASIMI)
        _, teklif = await asyncio.gather(
            workflow.execute_activity(stok_ayir, siparis, start_to_close_timeout=ZAMAN_ASIMI),
            workflow.execute_activity(kargo_teklifi_al, siparis, start_to_close_timeout=ZAMAN_ASIMI),
        )
        return f"kargo teklifi {teklif} TL"


# --- Alıştırma 4: Düzeltilmiş kampanya akışı ---
@activity.defn
async def kupon_gonder(musteri: str) -> None:
    pass


@workflow.defn
class KampanyaAkisi:
    @workflow.run
    async def run(self, musteriler: list[str]) -> str:
        baslangic = workflow.now()                                     # 1. time.time() yerine
        secilenler = sorted({m for m in musteriler if len(m) > 3})      # 2. küme sırası yerine sıralı liste
        for musteri in secilenler:
            await workflow.execute_activity(kupon_gonder, musteri, start_to_close_timeout=ZAMAN_ASIMI)
        kod = str(workflow.uuid4())[:8]                                 # 3. uuid.uuid4() yerine
        sure = (workflow.now() - baslangic).total_seconds()
        return f"{len(kod)} karakterlik kod, {len(secilenler)} kupon, {sure:.0f} sn"


async def main():
    OLAY_GUNLUGU.unlink(missing_ok=True)
    client = await Client.connect("localhost:7233")
    async with Worker(
        client, task_queue=KUYRUK,
        workflows=[BildirimliSiparis, ParalelSiparis, KampanyaAkisi],
        activities=[karttan_cek, stok_ayir, kargoya_ver, musteriye_bildir, kargo_teklifi_al, kupon_gonder],
    ):
        print("=== Alıştırma 1 ===")
        siparis = Siparis("C-1", "Deniz Yılmaz", 750.0, ["kitap"])
        await client.execute_workflow(BildirimliSiparis.run, siparis, id="cozum22-bildirim", task_queue=KUYRUK)
        # Bildirim activity'si iki kez çalışmış gibi yapalım: aynı workflow kimliğiyle yeniden çalıştırıyoruz
        await client.execute_workflow(BildirimliSiparis.run, siparis, id="cozum22-bildirim", task_queue=KUYRUK)
        print("\n".join(s for s in OLAY_GUNLUGU.read_text(encoding="utf-8").splitlines() if "bildirim" in s
                        or "e-posta" in s))

        print("\n=== Alıştırma 2 ===")
        bas = time.perf_counter()
        sonuc = await client.execute_workflow(ParalelSiparis.run, siparis, id="cozum22-paralel", task_queue=KUYRUK)
        print(f"{sonuc}; süre {time.perf_counter() - bas:.0f} sn (sıralı olsaydı yaklaşık 3 sn)")

        print("\n=== Alıştırma 3 ===")
        bas = time.perf_counter()
        tutamaclar = [
            await client.start_workflow(BildirimliSiparis.run, Siparis(f"T-{i}", "Toplu", 10.0, ["kalem"]),
                                        id=f"cozum22-toplu-{i}", task_queue=KUYRUK)
            for i in range(5)
        ]
        sonuclar = [await t.result() for t in tutamaclar]
        print(f"{len(sonuclar)} sipariş {time.perf_counter() - bas:.0f} sn'de bitti (tek sipariş ~4 sn): "
              "worker hepsini aynı anda işledi")

        print("\n=== Alıştırma 4 ===")
        print(await client.execute_workflow(KampanyaAkisi.run, ["Ali", "Zeynep", "Mehmet", "Ayşe"],
                                            id="cozum22-kampanya", task_queue=KUYRUK))
    OLAY_GUNLUGU.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
