# Bölüm 9 — Alıştırma çözümleri
import functools
import time
from contextlib import contextmanager


# --- Alıştırma 1: Çağrı sayacı ---
def say(fonksiyon):
    @functools.wraps(fonksiyon)
    def sarmalayici(*args, **kwargs):
        sarmalayici.cagri_sayisi += 1
        return fonksiyon(*args, **kwargs)

    sarmalayici.cagri_sayisi = 0
    return sarmalayici


@say
def selamla(ad):
    return f"Merhaba {ad}"


for ad in ["Ali", "Ayşe", "Can"]:
    selamla(ad)
print(f"selamla {selamla.cagri_sayisi} kez çağrıldı")


# --- Alıştırma 2: Önbellek ---
def onbellek(fonksiyon):
    saklanan = {}

    @functools.wraps(fonksiyon)
    def sarmalayici(*args):
        if args not in saklanan:          # ilk kez görülen argümanlar: gerçekten hesapla
            saklanan[args] = fonksiyon(*args)
        return saklanan[args]

    return sarmalayici


@onbellek
def yavas_kare(x):
    time.sleep(0.2)
    return x * x


for _ in range(2):
    bas = time.perf_counter()
    sonuc = yavas_kare(9)
    gecen = time.perf_counter() - bas
    print(f"sonuç={sonuc}, {'yavaş' if gecen > 0.1 else 'hızlı (önbellekten)'}")


# --- Alıştırma 3: Parçalara böl ---
def parcala(liste, boyut):
    for i in range(0, len(liste), boyut):
        yield liste[i : i + boyut]


print(list(parcala([1, 2, 3, 4, 5, 6, 7], 3)))


# --- Alıştırma 4: Kronometre ---
@contextmanager
def kronometre(ad):
    bas = time.perf_counter()
    try:
        yield
    finally:
        print(f"[{ad}] {time.perf_counter() - bas:.2f} sn sürdü")


with kronometre("hesap"):
    time.sleep(0.1)
