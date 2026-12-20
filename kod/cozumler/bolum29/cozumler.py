"""Bölüm 29 alıştırmalarının çözümleri (testleri test_cozumler.py içinde)."""
import os
from typing import Sequence

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from temporalio.api.common.v1 import Payload
from temporalio.converter import PayloadCodec


# --- Alıştırma 1: Anahtar döndürme ---
class DonerAnahtarliKodek(PayloadCodec):
    """Yeni veriyi güncel anahtarla şifreler; eski anahtarlarla şifrelenmiş veriyi de çözebilir."""

    def __init__(self, anahtarlar: dict[str, bytes], guncel: str) -> None:
        self.sifreleyiciler = {kimlik: AESGCM(anahtar) for kimlik, anahtar in anahtarlar.items()}
        self.guncel = guncel

    async def encode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            nonce = os.urandom(12)
            sifreli = self.sifreleyiciler[self.guncel].encrypt(nonce, veri.SerializeToString(), None)
            sonuc.append(Payload(metadata={"encoding": b"binary/encrypted",
                                           "anahtar-kimligi": self.guncel.encode()}, data=nonce + sifreli))
        return sonuc

    async def decode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            if veri.metadata.get("encoding") != b"binary/encrypted":
                sonuc.append(veri)
                continue
            kimlik = veri.metadata["anahtar-kimligi"].decode()
            if kimlik not in self.sifreleyiciler:
                raise ValueError(f"Bilinmeyen şifreleme anahtarı: {kimlik}")
            acik = self.sifreleyiciler[kimlik].decrypt(veri.data[:12], veri.data[12:], None)
            sonuc.append(Payload.FromString(acik))
        return sonuc


# --- Alıştırma 2: Yapılandırma profilleri ---
ORNEK_YAPILANDIRMA = """
[profile.default]
address = "localhost:7233"
namespace = "default"

[profile.uretim]
address = "uretim.ornek.com:7233"
namespace = "iade-uretim"
api_key = "dosyaya-yazilmamali"
"""
# kontrol: atla
