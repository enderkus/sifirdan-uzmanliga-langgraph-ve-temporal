import asyncio


async def model_yaniti_akit(yanit):
    """Parçaları, her biri için ağdan veri bekliyormuş gibi akıtan asenkron üreteç."""
    for kelime in yanit.split():
        await asyncio.sleep(0.05)
        yield kelime


async def main():
    parcalar = []
    async for parca in model_yaniti_akit("Asenkron üreteçler async for ile dolaşılır"):
        print(f"[{parca}]", end=" ", flush=True)
        parcalar.append(parca)
    print()
    print(f"{len(parcalar)} parça alındı")


asyncio.run(main())
