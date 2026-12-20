"""Alışveriş hesaplarıyla ilgili küçük yardımcı fonksiyonlar."""

KDV_ORANI = 0.20


def kdv_ekle(tutar, oran=KDV_ORANI):
    """KDV hariç tutara KDV ekler."""
    return tutar * (1 + oran)


def indirim_uygula(tutar, yuzde):
    """Tutara yüzde cinsinden indirim uygular."""
    return tutar * (1 - yuzde / 100)


if __name__ == "__main__":
    # Bu blok yalnızca dosya doğrudan çalıştırıldığında çalışır,
    # başka bir dosya tarafından içe aktarıldığında çalışmaz.
    print("hesaplar.py doğrudan çalıştırıldı, küçük bir deneme yapılıyor:")
    print(kdv_ekle(100))
    print(indirim_uygula(200, 25))
