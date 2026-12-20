# Bölüm 29 — Alıştırma çözümlerinin testleri
import pytest
from langchain_core.messages import AIMessage
from temporalio.converter import DataConverter

from cozumler import ORNEK_YAPILANDIRMA, DonerAnahtarliKodek
from sifreleme import SifrelemeKodegi
from temporalio.envconfig import ClientConfig
from uretim_modeli import ModelReddetti, yaniti_denetle

ESKI, YENI = b"1" * 32, b"2" * 32


# --- Alıştırma 1 ---
@pytest.mark.asyncio
async def test_eski_anahtarla_sifrelenmis_veri_cozulur():
    donusturucu = DataConverter.default.payload_converter
    eski_kodek = SifrelemeKodegi(ESKI, "anahtar-2026-06")
    eski_veri = await eski_kodek.encode(donusturucu.to_payloads(["eski sipariş"]))

    yeni_kodek = DonerAnahtarliKodek({"anahtar-2026-06": ESKI, "anahtar-2026-12": YENI}, guncel="anahtar-2026-12")
    assert donusturucu.from_payloads(await yeni_kodek.decode(eski_veri))[0] == "eski sipariş"

    yeni_veri = await yeni_kodek.encode(donusturucu.to_payloads(["yeni sipariş"]))
    assert yeni_veri[0].metadata["anahtar-kimligi"] == b"anahtar-2026-12"
    assert donusturucu.from_payloads(await yeni_kodek.decode(yeni_veri))[0] == "yeni sipariş"


@pytest.mark.asyncio
async def test_bilinmeyen_anahtar_acik_bir_hata_verir():
    veri = await SifrelemeKodegi(ESKI, "anahtar-2025").encode(DataConverter.default.payload_converter.to_payloads([1]))
    with pytest.raises(ValueError, match="anahtar-2025"):
        await DonerAnahtarliKodek({"anahtar-2026-12": YENI}, "anahtar-2026-12").decode(veri)


# --- Alıştırma 2 ---
def test_profiller(tmp_path):
    dosya = tmp_path / "temporal.toml"
    dosya.write_text(ORNEK_YAPILANDIRMA, encoding="utf-8")
    gelistirme = ClientConfig.load_client_connect_config(config_file=str(dosya), override_env_vars={})
    assert gelistirme["target_host"] == "localhost:7233"

    uretim = ClientConfig.load_client_connect_config(
        profile="uretim", config_file=str(dosya),
        override_env_vars={"TEMPORAL_API_KEY": "ortamdan-gelen-anahtar"})       # ortam dosyayı ezer
    assert (uretim["target_host"], uretim["namespace"]) == ("uretim.ornek.com:7233", "iade-uretim")
    assert uretim["api_key"] == "ortamdan-gelen-anahtar"
    assert uretim["tls"] is True                                                  # API anahtarı TLS'i açar


# --- Alıştırma 3 ---
@pytest.mark.parametrize("durma, hata", [
    ("end_turn", None),
    ("refusal", ModelReddetti),
    ("max_tokens", ValueError),
])
def test_yanit_denetimi(durma, hata):
    yanit = AIMessage(content="...", response_metadata={"stop_reason": durma})
    if hata is None:
        assert yaniti_denetle(yanit) is yanit
    else:
        with pytest.raises(hata):
            yaniti_denetle(yanit)
# kontrol: pytest
