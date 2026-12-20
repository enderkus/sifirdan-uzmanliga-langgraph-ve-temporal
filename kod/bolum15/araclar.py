"""Bölüm 15'teki örneklerin ortak araçları. Veriler örnek amaçlıdır."""
from langchain_core.tools import tool

HAVA = {"istanbul": "14°C, yağmurlu", "ankara": "6°C, açık", "izmir": "17°C, parçalı bulutlu"}
KURLAR = {"USD": 40.0, "EUR": 46.0, "GBP": 53.0}       # 1 birim kaç TL (örnek değerler)


def turkce_kucuk(metin: str) -> str:
    """Türkçe kurallarla küçük harfe çevirir: 'İzmir' -> 'izmir', 'IŞIK' -> 'ışık'."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


@tool
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin anlık hava durumunu döndürür."""
    sonuc = HAVA.get(turkce_kucuk(sehir))
    if sonuc is None:
        raise ValueError(f"'{sehir}' bulunamadı. Bilinen şehirler: {', '.join(HAVA)}")
    return sonuc


@tool
def doviz_cevir(miktar: float, kaynak: str, hedef: str) -> float:
    """Bir para miktarını bir para biriminden diğerine çevirir.

    Desteklenen birimler: TRY, USD, EUR, GBP (üç harfli kodlar).
    """
    tl = miktar if kaynak == "TRY" else miktar * KURLAR[kaynak]
    return round(tl if hedef == "TRY" else tl / KURLAR[hedef], 2)


@tool
def hesapla(ifade: str) -> float:
    """Dört işlem ve parantez içeren bir matematik ifadesini hesaplar, ör. '(120 + 30) * 0.18'."""
    if not set(ifade) <= set("0123456789.+-*/() ") or "**" in ifade:
        raise ValueError("İfade yalnızca sayı, + - * / ve parantez içerebilir")
    return round(eval(ifade), 2)          # girdiyi yukarıda sıkı biçimde sınırladık


# kontrol: atla
