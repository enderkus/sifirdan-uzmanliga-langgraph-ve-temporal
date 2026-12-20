import json
from pathlib import Path

HESAP_DOKUMU = Path("hesap_dokumu.json")       # bankanın kayıtlarını taklit ediyor


def karttan_cek(siparis_no: str, tutar: float) -> None:
    kayitlar = json.loads(HESAP_DOKUMU.read_text()) if HESAP_DOKUMU.exists() else []
    kayitlar.append({"siparis": siparis_no, "tutar": tutar})
    HESAP_DOKUMU.write_text(json.dumps(kayitlar))
    print(f"  karttan {tutar} TL çekildi")


def stok_ayir(siparis_no: str) -> None:
    print("  stok ayrıldı")


def kargoya_ver(siparis_no: str, sunucu_coksun: bool) -> None:
    if sunucu_coksun:
        raise SystemExit("  !!! sunucu çöktü (elektrik kesildi, bellek doldu, yeni sürüm yüklendi...)")
    print("  kargoya verildi")


def siparisi_isle(siparis_no: str, sunucu_coksun: bool = False) -> None:
    karttan_cek(siparis_no, 750.0)
    stok_ayir(siparis_no)
    kargoya_ver(siparis_no, sunucu_coksun)
    print("  sipariş tamamlandı")


HESAP_DOKUMU.unlink(missing_ok=True)
print("1. deneme:")
try:
    siparisi_isle("S-1001", sunucu_coksun=True)
except SystemExit as e:
    print(e)

print("2. deneme (program yeniden başlatıldı, sipariş baştan işleniyor):")
siparisi_isle("S-1001")

print(f"\nHesap dökümü: {json.loads(HESAP_DOKUMU.read_text())}")
HESAP_DOKUMU.unlink()
