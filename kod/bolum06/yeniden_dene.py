import time


class GeciciHata(Exception):
    """Tekrar denendiğinde düzelebilecek hatalar (ör. ağ kesintisi)."""


deneme_sayaci = 0


def hava_durumu_getir(sehir):
    """Bir hava durumu servisini taklit eder: ilk iki çağrıda 'ağ hatası' verir."""
    global deneme_sayaci  # yalnızca bu taklit için; gerçek kodda kaçının
    deneme_sayaci += 1
    if deneme_sayaci < 3:
        raise GeciciHata("servise ulaşılamadı")
    return {"sehir": sehir, "sicaklik": 18}


def yeniden_deneyerek(islem, *args, deneme_hakki=5, bekleme=0.1):
    """Geçici hatalarda işlemi, her seferinde bekleme süresini ikiye katlayarak tekrarlar."""
    for deneme in range(1, deneme_hakki + 1):
        try:
            return islem(*args)
        except GeciciHata as hata:
            print(f"  {deneme}. deneme başarısız: {hata}. {bekleme:.1f} sn sonra tekrar...")
            time.sleep(bekleme)
            bekleme *= 2
    raise RuntimeError(f"{deneme_hakki} denemede de başarılamadı")


sonuc = yeniden_deneyerek(hava_durumu_getir, "İzmir")
print(f"Sonuç: {sonuc}")
