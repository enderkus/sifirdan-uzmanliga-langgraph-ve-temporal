import asyncio


async def dosya_indir(ad, sure):
    await asyncio.sleep(sure)
    if ad == "bozuk.pdf":
        raise ValueError(f"{ad} indirilemedi")
    return f"{ad} ({sure} sn)"


async def main():
    # 1) create_task: görevi hemen başlat, sonucunu sonra al
    gorev = asyncio.create_task(dosya_indir("rapor.pdf", 0.3))
    print("Görev başlatıldı, bu arada başka işler yapılabilir...")
    print(f"Sonuç: {await gorev}")

    # 2) TaskGroup: bir grup görevi birlikte başlat, hepsinin bitmesini bekle
    async with asyncio.TaskGroup() as grup:
        g1 = grup.create_task(dosya_indir("a.pdf", 0.2))
        g2 = grup.create_task(dosya_indir("b.pdf", 0.1))
    print(f"Grup bitti: {g1.result()}, {g2.result()}")

    # 3) Gruptaki bir görev hata verirse, diğerleri iptal edilir ve hata yükselir
    try:
        async with asyncio.TaskGroup() as grup:
            grup.create_task(dosya_indir("c.pdf", 1.0))
            grup.create_task(dosya_indir("bozuk.pdf", 0.1))
    except* ValueError as hatalar:
        for hata in hatalar.exceptions:
            print(f"Hata: {hata}")

    # 4) gather(return_exceptions=True): hatalar da sonuç listesine konur
    sonuclar = await asyncio.gather(
        dosya_indir("d.pdf", 0.1),
        dosya_indir("bozuk.pdf", 0.1),
        return_exceptions=True,
    )
    for sonuc in sonuclar:
        durum = "HATA" if isinstance(sonuc, Exception) else "TAMAM"
        print(f"  [{durum}] {sonuc}")


asyncio.run(main())
