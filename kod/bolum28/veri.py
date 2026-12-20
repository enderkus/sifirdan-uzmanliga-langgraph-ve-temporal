"""Sahte sipariş veritabanı, iade kayıtları ve giden e-posta kutusu.

Gerçek bir sistemde bunlar bir veritabanı, bir ödeme sağlayıcısı ve bir e-posta servisi olurdu.
"""
import json
from datetime import date, timedelta
from pathlib import Path

IADE_DOSYASI = Path("iadeler.json")
GIDEN_KUTUSU = Path("giden_kutusu.txt")

_bugun = date.today()
SIPARISLER = {
    "S-1001": {"musteri": "Ayşe Kara", "urun": "Kablosuz kulaklık", "tutar": 850.0,
               "teslim_tarihi": (_bugun - timedelta(days=3)).isoformat()},
    "S-1002": {"musteri": "Burak Şen", "urun": "Dizüstü bilgisayar", "tutar": 32500.0,
               "teslim_tarihi": (_bugun - timedelta(days=5)).isoformat()},
    "S-1003": {"musteri": "Cem Ak", "urun": "Kahve makinesi", "tutar": 2400.0,
               "teslim_tarihi": (_bugun - timedelta(days=30)).isoformat()},
    "S-1004": {"musteri": "Deniz Ay", "urun": "Masa lambası", "tutar": 600.0, "teslim_tarihi": None},
}


def siparis_getir(siparis_no: str | None) -> dict | None:
    return SIPARISLER.get((siparis_no or "").strip().upper())


def iade_kaydet(talep_no: str, siparis_no: str, tutar: float) -> str:
    """Para iadesini kaydeder. Aynı talep için ikinci kez çağrılırsa yeni iade YAPMAZ (eşgüdüm)."""
    kayitlar = json.loads(IADE_DOSYASI.read_text(encoding="utf-8")) if IADE_DOSYASI.exists() else {}
    if talep_no in kayitlar:
        return kayitlar[talep_no]["iade_no"]
    iade_no = f"IADE-{len(kayitlar) + 1:04d}"
    kayitlar[talep_no] = {"iade_no": iade_no, "siparis_no": siparis_no, "tutar": tutar}
    IADE_DOSYASI.write_text(json.dumps(kayitlar, ensure_ascii=False, indent=2), encoding="utf-8")
    return iade_no


def eposta_gonder(kime: str, metin: str) -> None:
    with GIDEN_KUTUSU.open("a", encoding="utf-8") as kutu:
        kutu.write(f"Kime: {kime}\n{metin.strip()}\n{'-' * 40}\n")
# kontrol: atla
