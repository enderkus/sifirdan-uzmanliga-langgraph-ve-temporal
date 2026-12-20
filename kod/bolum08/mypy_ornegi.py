def kdv_ekle(tutar: float, oran: float = 0.20) -> float:
    return tutar * (1 + oran)


def etiket(urun: str, tutar: float) -> str:
    return urun + ": " + kdv_ekle(tutar) + " TL"


fiyat = kdv_ekle("100")
# kontrol: atla
