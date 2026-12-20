# Annotated ile bir tipe "nasıl birleştirileceği" bilgisini iliştirip,
# bu bilgiyi okuyarak durumu güncelleyen minik bir motor.
# LangGraph'ın reducer (birleştirici) mekanizmasının el yapımı bir minyatürü.
import operator
from typing import Annotated, TypedDict, get_type_hints


class Durum(TypedDict):
    soru: str                                   # birleştirici yok: üzerine yaz
    notlar: Annotated[list[str], operator.add]  # birleştirici: listeleri ekle
    adim_sayisi: Annotated[int, operator.add]   # birleştirici: sayıları topla


def birlestiricileri_bul(durum_tipi):
    """Her alan için Annotated içine yazılmış birleştirici fonksiyonu bulur."""
    ipuclari = get_type_hints(durum_tipi, include_extras=True)
    sonuc = {}
    for alan, ipucu in ipuclari.items():
        ek_bilgiler = getattr(ipucu, "__metadata__", ())
        sonuc[alan] = ek_bilgiler[0] if ek_bilgiler else None
    return sonuc


def guncelle(durum, guncelleme, birlestiriciler):
    yeni = dict(durum)
    for alan, deger in guncelleme.items():
        birlestirici = birlestiriciler[alan]
        if birlestirici is None:
            yeni[alan] = deger                         # varsayılan: üzerine yaz
        else:
            yeni[alan] = birlestirici(yeni[alan], deger)  # ör. operator.add(eski, yeni)
    return yeni


birlestiriciler = birlestiricileri_bul(Durum)
print("Birleştiriciler:", {k: (v.__name__ if v else None) for k, v in birlestiriciler.items()})

durum = {"soru": "Hava nasıl?", "notlar": [], "adim_sayisi": 0}
durum = guncelle(durum, {"notlar": ["şehri sor"], "adim_sayisi": 1}, birlestiriciler)
durum = guncelle(durum, {"notlar": ["hava aracını çağır"], "adim_sayisi": 1}, birlestiriciler)
durum = guncelle(durum, {"soru": "İzmir'de hava nasıl?"}, birlestiriciler)
print(durum)
