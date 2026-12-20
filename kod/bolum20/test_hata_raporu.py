# kategori_temizle'nin ilk sürümü: Türkçe "İ" harfini hesaba katmıyor
def kategori_temizle_ilk_surum(model_ciktisi: str) -> str:
    kelime = model_ciktisi.strip().strip(".!\"'").lower()
    return kelime if kelime in ("fatura", "teknik", "genel") else "genel"


def test_kucuk_harfli_cikti():
    assert kategori_temizle_ilk_surum("teknik") == "teknik"


def test_buyuk_harfli_cikti():
    assert kategori_temizle_ilk_surum("TEKNİK") == "teknik"
# kontrol: pytest; hata-beklenir
