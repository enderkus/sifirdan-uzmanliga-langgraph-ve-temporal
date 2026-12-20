from magaza.sepet import sepet_toplami
from magaza import urunler

sepetim = {"kalem": 4, "defter": 2}
print(f"Ürün çeşidi: {len(urunler.URUNLER)}")
print(f"Sepet toplamı: {sepet_toplami(sepetim):.2f} TL")
