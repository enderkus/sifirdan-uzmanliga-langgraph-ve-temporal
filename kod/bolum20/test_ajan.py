import pytest
from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from sahte_model import sahte_model

STOK = {"kalem": 120, "defter": 0}


@tool
def stok_sorgula(urun: str) -> str:
    """Bir ürünün depodaki adedini döndürür."""
    if urun not in STOK:
        raise ValueError(f"'{urun}' adlı ürün katalogda yok")
    return f"{urun}: {STOK[urun]} adet"


def arac_istegi(ad: str, **argumanlar) -> AIMessage:
    """Sahte modelin 'şu aracı çağır' demesi için bir AI mesajı üretir."""
    return AIMessage("", tool_calls=[{"name": ad, "args": argumanlar, "id": f"cagri-{ad}"}])


def test_ajan_araci_dogru_argumanla_cagirir():
    model = sahte_model(arac_istegi("stok_sorgula", urun="kalem"), "Depoda 120 kalem var.")
    ajan = create_agent(model, [stok_sorgula])

    mesajlar = ajan.invoke({"messages": [("user", "Kaç kalem var?")]})["messages"]

    assert [m.type for m in mesajlar] == ["human", "ai", "tool", "ai"]
    assert mesajlar[2].content == "kalem: 120 adet"        # araç gerçekten çalıştı
    assert mesajlar[-1].text == "Depoda 120 kalem var."
    assert "kalem: 120 adet" in model.gelen_istemler[1]    # araç sonucu modele geri gitti


def test_bilinmeyen_urun_hatasi_ajani_durdurur():
    model = sahte_model(arac_istegi("stok_sorgula", urun="silgi"))
    ajan = create_agent(model, [stok_sorgula])

    with pytest.raises(ValueError, match="katalogda yok"):
        ajan.invoke({"messages": [("user", "Silgi var mı?")]})
# kontrol: pytest
