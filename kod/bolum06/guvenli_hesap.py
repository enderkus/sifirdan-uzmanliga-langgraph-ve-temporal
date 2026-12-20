from magaza.sepet import sepet_toplami


def guvenli_toplam(sepet):
    """Sepet toplamını hesaplar; sorunları kullanıcı dostu mesajlara çevirir."""
    try:
        toplam = sepet_toplami(sepet)
    except KeyError as hata:
        print(f"Hata: {hata} adlı ürün mağazada yok.")
        return None
    except TypeError:
        print("Hata: Adetler sayı olmalı.")
        return None
    else:
        print(f"Toplam başarıyla hesaplandı: {toplam:.2f} TL")
        return toplam
    finally:
        print("(hesaplama denemesi bitti)")


guvenli_toplam({"kalem": 2, "silgi": 4})
print()
guvenli_toplam({"kalem": 2, "cetvel": 1})
print()
guvenli_toplam({"defter": "iki"})
