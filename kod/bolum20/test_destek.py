import pytest
from langgraph.checkpoint.memory import InMemorySaver

from destek import graf_olustur, kategori_temizle, yonlendir
from sahte_model import sahte_model


# --- 1. Saf fonksiyonların testleri: model yok, graf yok ---
@pytest.mark.parametrize(
    ("model_ciktisi", "beklenen"),
    [
        ("fatura", "fatura"),
        ("  Teknik.\n", "teknik"),
        ('"genel"', "genel"),
        ("TEKNİK", "teknik"),                          # Türkçe büyük harf (15. bölüm)
        ("Bence bu bir fatura sorunu", "genel"),      # tek kelime değil -> güvenli varsayılan
        ("", "genel"),
    ],
)
def test_kategori_temizle(model_ciktisi, beklenen):
    assert kategori_temizle(model_ciktisi) == beklenen


def test_yonlendir():
    assert yonlendir({"kategori": "fatura"}) == "fatura_yaniti"
    assert yonlendir({"kategori": "teknik"}) == "teknik_yanit"
    assert yonlendir({"kategori": "genel"}) == "genel_yanit"


# --- 2. Grafın uçtan uca testleri: sahte modelle ---
def test_fatura_mesaji_fatura_ekibine_gider():
    model = sahte_model("fatura", "İade işleminiz başlatıldı.")
    graf = graf_olustur(model)

    sonuc = graf.invoke({"mesaj": "Faturam yanlış geldi."})

    assert sonuc["kategori"] == "fatura"
    assert sonuc["yanit"] == "İade işleminiz başlatıldı."
    assert "Faturam yanlış geldi." in model.gelen_istemler[0]     # mesaj isteme konmuş mu?
    assert "Fatura ekibi" in model.gelen_istemler[1]


def test_calisan_dugumlerin_sirasi():
    graf = graf_olustur(sahte_model("teknik", "Modemi yeniden başlatın."))
    adimlar = [list(parca)[0] for parca in graf.stream({"mesaj": "İnternet yok."}, stream_mode="updates")]
    assert adimlar == ["siniflandir", "teknik_yanit"]


def test_anlamsiz_model_ciktisi_genel_yanita_duser():
    model = sahte_model("Bilemedim, üzgünüm!")
    sonuc = graf_olustur(model).invoke({"mesaj": "Merhaba"})
    assert sonuc["kategori"] == "genel"
    assert "ilgili ekibe iletildi" in sonuc["yanit"]
    assert len(model.gelen_istemler) == 1          # genel yanıt için model çağrılmamalı


# --- 3. Tek bir düğümün testi ---
def test_siniflandir_dugumu_tek_basina():
    graf = graf_olustur(sahte_model("Teknik"))
    assert graf.nodes["siniflandir"].invoke({"mesaj": "Uygulama açılmıyor."}) == {"kategori": "teknik"}


# --- 4. Grafın bir kısmını çalıştırmak ---
def test_siniflandirmadan_sonrasi():
    graf = graf_olustur(sahte_model("Faturanızı inceliyoruz."), checkpointer=InMemorySaver())
    yapilandirma = {"configurable": {"thread_id": "test"}}
    # Durumu, 'siniflandir' düğümü çalışmış gibi elle yazıyoruz
    graf.update_state(yapilandirma, {"mesaj": "Çift ödeme", "kategori": "fatura"}, as_node="siniflandir")
    sonuc = graf.invoke(None, yapilandirma)
    assert sonuc["yanit"] == "Faturanızı inceliyoruz."
# kontrol: pytest
