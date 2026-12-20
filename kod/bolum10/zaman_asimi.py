import asyncio


async def yavas_servis():
    try:
        await asyncio.sleep(5)
        return "yanıt"
    except asyncio.CancelledError:
        print("  (servis çağrısı iptal edildi, kaynaklar temizleniyor)")
        raise                        # iptali yutmayın, yukarı iletin


async def main():
    try:
        async with asyncio.timeout(0.5):
            sonuc = await yavas_servis()
            print(sonuc)
    except TimeoutError:
        print("Servis 0.5 saniyede yanıt vermedi, vazgeçildi.")


asyncio.run(main())
