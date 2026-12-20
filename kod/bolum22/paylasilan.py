"""Worker'ın ve başlatıcının birlikte kullandığı tanımlar."""
from dataclasses import dataclass

GOREV_KUYRUGU = "siparis-kuyrugu"


@dataclass
class Siparis:
    siparis_no: str
    musteri: str
    tutar: float
    urunler: list[str]


@dataclass
class SiparisSonucu:
    siparis_no: str
    odeme_kodu: str
    kargo_takip_no: str
