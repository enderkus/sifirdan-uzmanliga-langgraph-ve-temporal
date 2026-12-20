URUNLER = {
    "kalem": 15.0,
    "defter": 45.0,
    "silgi": 7.5,
}


def fiyat_bul(urun_adi):
    """Ürünün fiyatını döndürür; ürün yoksa KeyError fırlatır."""
    return URUNLER[urun_adi]
# kontrol: atla
