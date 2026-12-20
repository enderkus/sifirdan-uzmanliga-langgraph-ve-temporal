"""Bitirme projesindeki bir talebin token kullanımını ölçüp maliyetini tahmin etmek."""
import asyncio
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "bolum28"))

from langchain_core.callbacks import get_usage_metadata_callback

import veri
from graf import graf_olustur

# Dolar / milyon token (girdi, çıktı). Fiyatlar değişir: güncelini sağlayıcının fiyat sayfasından alın.
FIYAT_GIRDI, FIYAT_CIKTI = 4.00, 20.00
GUNLUK_TALEP = 10_000

gecici = Path(tempfile.mkdtemp())                        # iade ve e-posta dosyaları buraya
veri.IADE_DOSYASI, veri.GIDEN_KUTUSU = gecici / "iadeler.json", gecici / "giden.txt"

graf = graf_olustur().compile()                          # aynı graf, Temporal olmadan da çalışır
with get_usage_metadata_callback() as olcum:
    sonuc = asyncio.run(graf.ainvoke({                   # düğümler async def: ainvoke gerekli
        "talep_no": "olcum-1", "musteri": "Ayşe Kara", "bugun": date.today().isoformat(),
        "musteri_mesaji": "S-1001 numaralı siparişteki kulaklığın sol tarafı çalışmıyor, iade etmek istiyorum.",
    }))

girdi = sum(k["input_tokens"] for k in olcum.usage_metadata.values())
cikti = sum(k["output_tokens"] for k in olcum.usage_metadata.values())
talep_basina = girdi / 1e6 * FIYAT_GIRDI + cikti / 1e6 * FIYAT_CIKTI
print(f"Karar: {sonuc['karar']}, iade: {sonuc['iade_no']}")
print(f"Model çağrılarında toplam: {girdi} girdi, {cikti} çıktı tokenı")
print(f"Talep başına tahmini maliyet: ${talep_basina:.4f}")
print(f"Günde {GUNLUK_TALEP:,} talep için aylık (30 gün): ${talep_basina * GUNLUK_TALEP * 30:,.0f}")
# kontrol: llm
