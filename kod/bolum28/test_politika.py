"""Birim testleri: politika ve eşgüdümlü iade. Temporal da dil modeli de gerekmez."""
import pytest

import veri
from politika import politika_karari

BUGUN = "2026-12-20"


def siparis(tutar=500.0, teslim="2026-12-15", musteri="Ali"):
    return {"musteri": musteri, "urun": "Ürün", "tutar": tutar, "teslim_tarihi": teslim}


@pytest.mark.parametrize("kategori, kayit, musteri, beklenen", [
    ("kargo", siparis(), "Ali", "yonlendir"),
    ("iade", None, "Ali", "ret"),                                   # sipariş bulunamadı
    ("iade", siparis(), "Veli", "ret"),                             # başkasının siparişi
    ("iade", siparis(teslim=None), "Ali", "ret"),                   # henüz teslim edilmemiş
    ("iade", siparis(teslim="2026-12-06"), "Ali", "onay"),          # tam 14 gün: hâlâ süre içinde
    ("iade", siparis(teslim="2026-12-05"), "Ali", "ret"),           # 15 gün: süre dolmuş
    ("iade", siparis(tutar=1000.0), "Ali", "onay"),                 # sınırın tam üstü değil
    ("iade", siparis(tutar=1000.01), "Ali", "insan_onayi"),
])
def test_politika(kategori, kayit, musteri, beklenen):
    karar, gerekce = politika_karari(kategori, kayit, musteri, BUGUN)
    assert karar == beklenen
    assert gerekce


def test_ayni_talep_icin_ikinci_iade_yapilmaz():
    ilk = veri.iade_kaydet("talep-9", "S-1001", 850.0)
    ikinci = veri.iade_kaydet("talep-9", "S-1001", 850.0)          # örneğin activity yeniden denendi
    assert ilk == ikinci == "IADE-0001"
    assert veri.iade_kaydet("talep-10", "S-1002", 100.0) == "IADE-0002"
# kontrol: pytest
