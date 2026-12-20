"""Workflow ile istemciler arasında paylaşılan veri sınıfları."""
from dataclasses import dataclass

KUYRUK = "iade-kuyrugu"


@dataclass
class IadeTalebi:
    musteri: str
    mesaj: str
    onay_suresi_sn: float = 48 * 3600          # yetkili bu süre içinde karar vermeli


@dataclass
class TalepDurumu:
    asama: str                                 # "inceleniyor" | "onay_bekliyor" | "tamamlandi"
    bekleyen_soru: str | None = None


@dataclass
class IadeSonucu:
    karar: str                                 # "onay" | "ret" | "yonlendir"
    karar_nedeni: str
    musteri_yaniti: str
    iade_no: str | None = None
# kontrol: atla
