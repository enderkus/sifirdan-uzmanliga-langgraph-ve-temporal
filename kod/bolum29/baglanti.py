"""Bağlantı ayarlarını koddan değil, ortamdan almak."""
import asyncio

from temporalio.client import Client
from temporalio.envconfig import ClientConfig


async def client_olustur(**ek_ayarlar) -> Client:
    ayarlar = ClientConfig.load_client_connect_config()         # TEMPORAL_ADDRESS, TEMPORAL_NAMESPACE, ...
    ayarlar.setdefault("target_host", "localhost:7233")
    return await Client.connect(**ayarlar, **ek_ayarlar)


async def main():
    for ortam in ({}, {"TEMPORAL_NAMESPACE": "uretim", "TEMPORAL_API_KEY": "gizli-anahtar"}):
        ayarlar = ClientConfig.load_client_connect_config(override_env_vars=ortam)
        gosterim = {anahtar: ("***" if anahtar == "api_key" else deger) for anahtar, deger in ayarlar.items()}
        print(f"Ortam değişkenleri {sorted(ortam) or 'yok'} -> {gosterim}")
    client = await client_olustur()
    print(f"\nBağlanıldı: ad alanı = {client.namespace}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
