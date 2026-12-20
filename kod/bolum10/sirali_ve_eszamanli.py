import asyncio
import time


async def siparis_hazirla(masa, sure):
    print(f"  Masa {masa}: sipariş mutfağa iletildi ({sure} sn)")
    await asyncio.sleep(sure)       # mutfak hazırlarken garson boşta değil
    print(f"  Masa {masa}: sipariş hazır")
    return f"masa {masa}"


async def sirali():
    bas = time.perf_counter()
    sonuclar = []
    for masa, sure in [(1, 1.0), (2, 1.5), (3, 0.5)]:
        sonuclar.append(await siparis_hazirla(masa, sure))
    return sonuclar, time.perf_counter() - bas


async def eszamanli():
    bas = time.perf_counter()
    sonuclar = await asyncio.gather(
        siparis_hazirla(1, 1.0),
        siparis_hazirla(2, 1.5),
        siparis_hazirla(3, 0.5),
    )
    return sonuclar, time.perf_counter() - bas


async def main():
    print("Sıralı (garson her masada mutfağı bekliyor):")
    sonuclar, sure = await sirali()
    print(f"Sonuç: {sonuclar}, süre: {sure:.1f} sn\n")

    print("Eşzamanlı (garson siparişleri iletip diğer masalara geçiyor):")
    sonuclar, sure = await eszamanli()
    print(f"Sonuç: {sonuclar}, süre: {sure:.1f} sn")


asyncio.run(main())
