import inspect

ARACLAR = {}


def arac(fonksiyon):
    """Fonksiyonu araç kayıt defterine ekler; fonksiyonun kendisini değiştirmez."""
    ARACLAR[fonksiyon.__name__] = {
        "fonksiyon": fonksiyon,
        "aciklama": inspect.getdoc(fonksiyon),
        "parametreler": {
            ad: parametre.annotation.__name__
            for ad, parametre in inspect.signature(fonksiyon).parameters.items()
        },
    }
    return fonksiyon


@arac
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin hava durumunu döndürür."""
    return f"{sehir}: 18°C, parçalı bulutlu"


@arac
def doviz_cevir(miktar: float, para_birimi: str) -> str:
    """Türk lirası tutarını verilen para birimine çevirir."""
    kurlar = {"USD": 0.025, "EUR": 0.023}
    return f"{miktar} TL = {miktar * kurlar[para_birimi]:.2f} {para_birimi}"


# Bir "model", hangi araçların var olduğunu ve ne işe yaradığını görebilir:
for ad, bilgi in ARACLAR.items():
    print(f"{ad}{bilgi['parametreler']}: {bilgi['aciklama']}")

# ...ve adını ve argümanlarını vererek bir aracı çağırabilir:
cagri = {"ad": "doviz_cevir", "argumanlar": {"miktar": 1000, "para_birimi": "EUR"}}
secilen = ARACLAR[cagri["ad"]]["fonksiyon"]
print(secilen(**cagri["argumanlar"]))
