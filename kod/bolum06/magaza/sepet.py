from magaza.urunler import fiyat_bul


def sepet_toplami(sepet):
    """{ürün: adet} biçimindeki bir sepetin toplam tutarını hesaplar."""
    return sum(fiyat_bul(urun) * adet for urun, adet in sepet.items())
# kontrol: atla
