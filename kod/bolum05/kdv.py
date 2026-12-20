def kdv_ekle(tutar, oran=0.20):
    """Bir tutara KDV ekler ve KDV dahil tutarı döndürür.

    tutar: KDV hariç fiyat
    oran:  KDV oranı (varsayılan %20)
    """
    return tutar * (1 + oran)


def fiyat_etiketi(urun, tutar, oran=0.20, para_birimi="TL"):
    """Bir ürün için okunaklı bir fiyat etiketi metni üretir."""
    toplam = kdv_ekle(tutar, oran)
    return f"{urun}: {toplam:.2f} {para_birimi} (KDV %{oran * 100:.0f} dahil)"


print(f"{kdv_ekle(100):.2f}")                     # varsayılan oran kullanılır
print(f"{kdv_ekle(100, 0.10):.2f}")               # konumsal argümanlar
print(f"{kdv_ekle(oran=0.01, tutar=100):.2f}")    # anahtar kelimeli argümanlar
print(fiyat_etiketi("Kitap", 250, oran=0.10))
print(fiyat_etiketi("Kulaklık", 1500, para_birimi="₺"))
