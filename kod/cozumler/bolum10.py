# Bölüm 10 — Alıştırma çözümleri
import asyncio
import time


# --- Alıştırma 1: Hava durumu panosu ---
SEHIRLER = {"İstanbul": 0.6, "Ankara": 0.3, "İzmir": 1.0, "Bursa": 0.2, "Antalya": 0.5}


async def hava_getir(sehir):
    await asyncio.sleep(SEHIRLER[sehir])
    return f"{sehir}: {15 + len(sehir)}°C"


async def alistirma1():
    bas = time.perf_counter()
    for sehir in SEHIRLER:
        await hava_getir(sehir)
    sirali = time.perf_counter() - bas

    bas = time.perf_counter()
    sonuclar = await asyncio.gather(*(hava_getir(s) for s in SEHIRLER))
    eszamanli = time.perf_counter() - bas
    print(sonuclar)
    print(f"Sıralı: {sirali:.1f} sn, eşzamanlı: {eszamanli:.1f} sn")


# --- Alıştırma 2: İlk gelen kazanır ---
async def yansidan_iste(ad, sure):
    try:
        await asyncio.sleep(sure)
        return f"{ad} yanıt verdi"
    except asyncio.CancelledError:
        print(f"  {ad} iptal edildi")
        raise


async def alistirma2():
    gorevler = {
        asyncio.create_task(yansidan_iste("yansı-A", 0.5)),
        asyncio.create_task(yansidan_iste("yansı-B", 0.2)),
        asyncio.create_task(yansidan_iste("yansı-C", 0.8)),
    }
    bitenler, bekleyenler = await asyncio.wait(gorevler, return_when=asyncio.FIRST_COMPLETED)
    for gorev in bekleyenler:
        gorev.cancel()
    await asyncio.gather(*bekleyenler, return_exceptions=True)  # iptallerin tamamlanmasını bekle
    print(f"Kazanan: {bitenler.pop().result()}")


# --- Alıştırma 3: Asenkron yeniden deneme ---
class GeciciHata(Exception):
    pass


async def yeniden_deneyerek(islem, *args, deneme_hakki=5):
    bekleme = 0.1
    for deneme in range(1, deneme_hakki + 1):
        try:
            async with asyncio.timeout(0.5):
                return await islem(*args)
        except (GeciciHata, TimeoutError) as hata:
            print(f"  {deneme}. deneme başarısız: {type(hata).__name__}")
            await asyncio.sleep(bekleme)
            bekleme *= 2
    raise RuntimeError("Bütün denemeler başarısız")


sayac = 0


async def kararsiz_servis():
    global sayac
    sayac += 1
    if sayac == 1:
        raise GeciciHata()
    if sayac == 2:
        await asyncio.sleep(2)   # zaman aşımına uğrayacak
    return "nihayet başarılı"


# --- Alıştırma 4: Sınırlı eşzamanlılık ---
async def istek_gonder(no, sinirlayici, aktif):
    async with sinirlayici:
        aktif.append(no)
        print(f"  istek {no} başladı (aynı anda çalışan: {len(aktif)})")
        await asyncio.sleep(0.2)
        aktif.remove(no)


async def alistirma4():
    sinirlayici = asyncio.Semaphore(2)
    aktif = []
    await asyncio.gather(*(istek_gonder(i, sinirlayici, aktif) for i in range(1, 7)))


async def main():
    print("Alıştırma 1:")
    await alistirma1()
    print("Alıştırma 2:")
    await alistirma2()
    print("Alıştırma 3:")
    print(await yeniden_deneyerek(kararsiz_servis))
    print("Alıştırma 4:")
    await alistirma4()


asyncio.run(main())
