import asyncio


async def selamla(ad):
    print(f"Merhaba {ad}, biraz bekle...")
    await asyncio.sleep(1)          # 1 saniye bekle, ama beklerken başkalarına yol ver
    print(f"...tamam {ad}, bekleme bitti.")
    return f"{ad} selamlandı"


async def main():
    sonuc = await selamla("Deniz")
    print(sonuc)


asyncio.run(main())
