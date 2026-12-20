import asyncio
import time

# Üç farklı "uzmana" aynı soruyu soruyoruz; her birinin yanıt süresi farklı.
UZMANLAR = {
    "tarihçi": (0.8, "İstanbul 1453'te fethedildi."),
    "coğrafyacı": (0.5, "İstanbul iki kıtaya yayılır."),
    "yavaş_uzman": (3.0, "Bu yanıt hiç gelmeyecek."),
}


async def uzmana_sor(uzman, soru):
    sure, yanit = UZMANLAR[uzman]
    await asyncio.sleep(sure)        # gerçekte burada bir yapay zekâ API çağrısı olurdu
    return f"{uzman}: {yanit}"


async def zaman_sinirli_sor(uzman, soru, sinir):
    try:
        async with asyncio.timeout(sinir):
            return await uzmana_sor(uzman, soru)
    except TimeoutError:
        return f"{uzman}: (zaman aşımı)"


async def main():
    soru = "İstanbul hakkında bir bilgi ver."
    bas = time.perf_counter()
    yanitlar = await asyncio.gather(*(zaman_sinirli_sor(u, soru, 1.0) for u in UZMANLAR))
    for yanit in yanitlar:
        print(yanit)
    print(f"Toplam süre: {time.perf_counter() - bas:.1f} sn")


asyncio.run(main())
