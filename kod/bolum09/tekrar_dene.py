import functools
import time


class GeciciHata(Exception):
    pass


def tekrar_dene(deneme_hakki=3, bekleme=0.1):
    """Geçici hatalarda fonksiyonu yeniden deneyen dekoratörü üretir."""

    def dekorator(fonksiyon):
        @functools.wraps(fonksiyon)
        def sarmalayici(*args, **kwargs):
            sure = bekleme
            for deneme in range(1, deneme_hakki + 1):
                try:
                    return fonksiyon(*args, **kwargs)
                except GeciciHata as hata:
                    if deneme == deneme_hakki:
                        raise
                    print(f"  [{fonksiyon.__name__}] {deneme}. deneme başarısız ({hata}), tekrar...")
                    time.sleep(sure)
                    sure *= 2

        return sarmalayici

    return dekorator


cagri_sayisi = 0


@tekrar_dene(deneme_hakki=5)
def dosya_indir(adres):
    """İlk iki denemede başarısız olan bir indirme işlemini taklit eder."""
    global cagri_sayisi
    cagri_sayisi += 1
    if cagri_sayisi <= 2:
        raise GeciciHata("bağlantı zaman aşımına uğradı")
    return f"{adres} indirildi"


print(dosya_indir("https://ornek.com/rapor.pdf"))
