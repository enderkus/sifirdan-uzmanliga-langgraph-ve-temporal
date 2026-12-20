import asyncio
import time

BASLANGIC = time.perf_counter()


def zaman():
    """Program başladığından beri geçen süre (saniye, bir basamak)."""
    return f"{time.perf_counter() - BASLANGIC:.1f} sn"


def eski_kutuphane_cagrisi():
    """Asenkron olmayan, engelleyici (blocking) bir işlem."""
    time.sleep(1)
    return "eski kütüphanenin sonucu"


async def kalp_atisi():
    for i in range(3):
        print(f"  [{zaman()}] kalp atışı {i + 1}")
        await asyncio.sleep(0.4)


async def kotu_ornek():
    eski_kutuphane_cagrisi()          # olay döngüsünü 1 saniye kilitler!


async def iyi_ornek():
    await asyncio.to_thread(eski_kutuphane_cagrisi)   # ayrı bir iş parçacığında çalıştır


async def main():
    global BASLANGIC
    print("Kötü örnek:")
    await asyncio.gather(kalp_atisi(), kotu_ornek())
    BASLANGIC = time.perf_counter()
    print("İyi örnek:")
    await asyncio.gather(kalp_atisi(), iyi_ornek())


asyncio.run(main())
