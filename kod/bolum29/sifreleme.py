"""Olay geçmişindeki verileri şifrelemek: PayloadCodec."""
import asyncio
import base64
import dataclasses
import os
from datetime import timedelta
from typing import Sequence

from temporalio import activity, workflow
from temporalio.api.common.v1 import Payload
from temporalio.client import Client
from temporalio.common import WorkflowIDConflictPolicy
from temporalio.converter import DataConverter, PayloadCodec
from temporalio.worker import Worker

with workflow.unsafe.imports_passed_through():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class SifrelemeKodegi(PayloadCodec):
    """Her veriyi (payload) sunucuya gitmeden önce AES-GCM ile şifreler, dönüşte çözer."""

    def __init__(self, anahtar: bytes, anahtar_kimligi: str) -> None:
        self.sifreleyici = AESGCM(anahtar)
        self.anahtar_kimligi = anahtar_kimligi

    async def encode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            nonce = os.urandom(12)                           # her şifrelemede yeni, rastgele
            sifreli = self.sifreleyici.encrypt(nonce, veri.SerializeToString(), None)
            sonuc.append(Payload(metadata={"encoding": b"binary/encrypted",
                                           "anahtar-kimligi": self.anahtar_kimligi.encode()},
                                 data=nonce + sifreli))
        return sonuc

    async def decode(self, payloads: Sequence[Payload]) -> list[Payload]:
        sonuc = []
        for veri in payloads:
            if veri.metadata.get("encoding") != b"binary/encrypted":
                sonuc.append(veri)                           # şifresiz eski veriler olduğu gibi
                continue
            if veri.metadata["anahtar-kimligi"].decode() != self.anahtar_kimligi:
                raise ValueError("Bilinmeyen şifreleme anahtarı")
            acik = self.sifreleyici.decrypt(veri.data[:12], veri.data[12:], None)
            sonuc.append(Payload.FromString(acik))
        return sonuc


@activity.defn
async def talebi_kaydet(mesaj: str) -> str:
    return f"Kaydedildi: {mesaj}"


@workflow.defn
class GizliTalep:
    @workflow.run
    async def run(self, mesaj: str) -> str:
        return await workflow.execute_activity(talebi_kaydet, mesaj, start_to_close_timeout=timedelta(seconds=10))


async def main():
    # Anahtar ortamdan gelir; burada gösterim için sabit bir yedek kullanıyoruz.
    anahtar = base64.b64decode(os.environ.get("SIFRELEME_ANAHTARI", base64.b64encode(b"0" * 32)))
    kodek = SifrelemeKodegi(anahtar, anahtar_kimligi="anahtar-2026-12")
    donusturucu = dataclasses.replace(DataConverter.default, payload_codec=kodek)

    client = await Client.connect("localhost:7233", data_converter=donusturucu)
    async with Worker(client, task_queue="sifreli", workflows=[GizliTalep], activities=[talebi_kaydet]):
        sonuc = await client.execute_workflow(
            GizliTalep.run, "Ayşe Kara, TC 12345678901, kartımın son dört hanesi 4242", id="gizli-1",
            task_queue="sifreli", id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING)
    print(f"Anahtarı bilen istemcinin gördüğü sonuç:\n  {sonuc}")

    duz_client = await Client.connect("localhost:7233")           # kodeği olmayan bir istemci
    async for olay in duz_client.get_workflow_handle("gizli-1").fetch_history_events():
        if olay.HasField("workflow_execution_started_event_attributes"):
            veri = olay.workflow_execution_started_event_attributes.input.payloads[0]
            print("\nSunucudaki olay geçmişinde workflow girdisi:")
            print(f"  encoding = {veri.metadata['encoding'].decode()}")
            print(f"  ilk 24 bayt = {veri.data[:24].hex()}")
            print(f"  içinde 'Ayşe' geçiyor mu? {'Ayşe'.encode() in veri.data}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
