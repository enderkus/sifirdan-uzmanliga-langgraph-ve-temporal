import asyncio


async def veri_getir():
    await asyncio.sleep(0.1)
    return {"sicaklik": 18}


async def main():
    veri = veri_getir()             # HATA: await unutuldu!
    print(veri)
    print(type(veri))


asyncio.run(main())
# kontrol: stderr
