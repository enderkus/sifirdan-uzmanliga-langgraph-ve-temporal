import functools


def kayit_tut(fonksiyon):
    """Fonksiyonun her çağrısını ve sonucunu ekrana yazan bir dekoratör."""

    @functools.wraps(fonksiyon)
    def sarmalayici(*args, **kwargs):
        print(f"-> {fonksiyon.__name__} çağrılıyor: args={args}, kwargs={kwargs}")
        sonuc = fonksiyon(*args, **kwargs)
        print(f"<- {fonksiyon.__name__} sonucu: {sonuc!r}")
        return sonuc

    return sarmalayici


@kayit_tut
def kdv_ekle(tutar, oran=0.20):
    """KDV hariç tutara KDV ekler."""
    return round(tutar * (1 + oran), 2)


@kayit_tut
def selamla(ad):
    """Kişiyi selamlar."""
    return f"Merhaba {ad}!"


kdv_ekle(100)
kdv_ekle(250, oran=0.10)
selamla("Zeynep")
print(f"Ad: {kdv_ekle.__name__}, açıklama: {kdv_ekle.__doc__}")
