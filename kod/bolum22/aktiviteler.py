"""Activity'ler: dış dünyayla konuşan, başarısız olabilecek işler."""
import asyncio
import os
from pathlib import Path

from temporalio import activity

from paylasilan import Siparis

OLAY_GUNLUGU = Path("olaylar.log")      # hangi işin, hangi worker'da, kaçıncı denemede yapıldığı


def gunluge_yaz(mesaj: str) -> None:
    calisan = os.environ.get("CALISAN_ADI", "worker")
    deneme = activity.info().attempt
    with OLAY_GUNLUGU.open("a", encoding="utf-8") as dosya:
        dosya.write(f"[{calisan}] {mesaj} (deneme {deneme})\n")


@activity.defn
async def karttan_cek(siparis: Siparis) -> str:
    await asyncio.sleep(1)                       # ödeme servisine istek atıyormuş gibi
    gunluge_yaz(f"karttan {siparis.tutar} TL çekildi")
    return f"ODEME-{siparis.siparis_no}"


@activity.defn
async def stok_ayir(siparis: Siparis) -> None:
    await asyncio.sleep(1)
    gunluge_yaz(f"{len(siparis.urunler)} ürün için stok ayrıldı")


@activity.defn
async def kargoya_ver(siparis: Siparis) -> str:
    gunluge_yaz("kargo kaydı başladı")
    await asyncio.sleep(2)                       # yavaş bir kargo servisi
    gunluge_yaz("kargoya verildi")
    return f"KARGO-{siparis.siparis_no}"
