class YetersizBakiyeHatasi(Exception):
    """Hesapta işlem için yeterli para olmadığında fırlatılır."""


def para_cek(bakiye, miktar):
    if miktar <= 0:
        raise ValueError("Çekilecek miktar pozitif olmalı")
    if miktar > bakiye:
        raise YetersizBakiyeHatasi(f"Bakiye {bakiye} TL, istenen {miktar} TL")
    return bakiye - miktar


print(para_cek(500, 200))
print(para_cek(500, 800))
# kontrol: hata-beklenir
