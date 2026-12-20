# Bölüm 20: Test, Hata Ayıklama ve Gözlemlenebilirlik

Bir ajanı ilk kez çalıştırıp güzel bir cevap aldığınızda işin bittiğini düşünmek kolaydır. Sonra bir gün istemde küçük bir değişiklik yaparsınız, yönlendirme fonksiyonuna bir kategori eklersiniz ya da kütüphaneyi güncellersiniz ve daha önce çalışan bir şey sessizce bozulur. Kimse fark etmez, ta ki bir müşteri şikâyet edene kadar.

Bu bölüm, LangGraph uygulamalarınızın doğru çalıştığından emin olmanın, çalışmadığında nedenini bulmanın ve üretimde neler olup bittiğini izlemenin yollarını anlatıyor. Şunları öğreneceksiniz:

- Python'da otomatik test yazmak: `pytest`
- Kodu test edilebilir tasarlamak ve gerçek model yerine **sahte modeller** kullanmak
- Düğümleri, grafları ve ajanları test etmek
- Durum geçmişiyle hata ayıklamak
- Geri çağırmalar (callbacks) ve günlüklerle model çağrılarını izlemek
- Modelin kalitesini bir veri kümesiyle ölçmek: **değerlendirme** (evaluation)

## 20.1 Bir LLM uygulamasında neyi test ederiz?

Bir LangGraph uygulamasının iki tür parçası vardır:

- **Belirlenimci** (deterministic) parçalar: Aynı girdiyle her zaman aynı sonucu veren kod. Yönlendirme fonksiyonları, modelin çıktısını temizleyen fonksiyonlar, araçlar, reducer'lar ve grafın yapısı (hangi düğümden sonra hangisinin çalıştığı).
- **Belirlenimci olmayan** parçalar: Dil modelinin kendisi. Aynı soruya her seferinde biraz farklı cevap verir.

Bu ikisi farklı yöntemlerle test edilir. Belirlenimci parçalar için klasik yazılım testleri yazarsınız: "Bu girdiyle bu çıktı gelmeli." Bu testler hızlıdır, ücretsizdir, her kod değişikliğinden sonra saniyeler içinde çalışır. Modelin davranışını ise **değerlendirme** ile ölçersiniz: Etiketli örneklerden oluşan bir veri kümesi üzerinde modeli çalıştırıp başarı oranını hesaplarsınız. Bu daha yavaş ve ücretlidir; istemi ya da modeli değiştirdiğinizde çalıştırırsınız.

Püf noktası şudur: Grafınızın mantığını test etmek için gerçek bir modele ihtiyacınız yok. Modelin yerine, ne söyleyeceğini sizin belirlediğiniz bir **sahte model** koyarsanız, grafın geri kalanını belirlenimci biçimde test edebilirsiniz. Bu bölümün büyük kısmı bu fikir üzerine kurulu.

## 20.2 `pytest` ile tanışma

Python'da otomatik test yazmak için en yaygın araç **pytest**'tir. Kurulumu her paket gibidir (`uv add --dev pytest`; `--dev`, paketin yalnızca geliştirme sırasında gerektiğini belirtir). Kullanımı şaşırtıcı derecede basittir:

1. Adı `test_` ile başlayan bir dosya oluşturun (ör. `test_destek.py`).
2. İçine adı `test_` ile başlayan fonksiyonlar yazın.
3. Her fonksiyonda, doğru olması gereken şeyleri `assert` ile ifade edin.
4. Terminalde `pytest` komutunu çalıştırın.

`assert`, Python'un bir anahtar kelimesidir: Ardından gelen ifade doğruysa hiçbir şey yapmaz, yanlışsa bir `AssertionError` fırlatır. pytest, klasördeki bütün test dosyalarını bulur, içlerindeki test fonksiyonlarını tek tek çalıştırır ve hangilerinin geçip hangilerinin kaldığını raporlar.

Bir testin başarısız olduğunda neye benzediğini görmek için, bilerek kalacak bir test yazalım. Aşağıdaki fonksiyon, bir modelin serbest metin cevabını bir kategoriye çeviriyor; ama 15. bölümdeki Türkçe "İ" tuzağına düşüyor:

**Dosya:** `kod/bolum20/test_hata_raporu.py`

```python
# kategori_temizle'nin ilk sürümü: Türkçe "İ" harfini hesaba katmıyor
def kategori_temizle_ilk_surum(model_ciktisi: str) -> str:
    kelime = model_ciktisi.strip().strip(".!\"'").lower()
    return kelime if kelime in ("fatura", "teknik", "genel") else "genel"


def test_kucuk_harfli_cikti():
    assert kategori_temizle_ilk_surum("teknik") == "teknik"


def test_buyuk_harfli_cikti():
    assert kategori_temizle_ilk_surum("TEKNİK") == "teknik"
```

`pytest -q test_hata_raporu.py` komutuyla çalıştırdığımızda (`-q`, "quiet", daha kısa çıktı demektir):

*Çıktı:*

```text
.F                                                                                           [100%]
============================================= FAILURES =============================================
_____________________________________ test_buyuk_harfli_cikti ______________________________________

    def test_buyuk_harfli_cikti():
>       assert kategori_temizle_ilk_surum("TEKNİK") == "teknik"
E       AssertionError: assert 'genel' == 'teknik'
E         
E         - teknik
E         + genel

test_hata_raporu.py:12: AssertionError
===================================== short test summary info ======================================
FAILED test_hata_raporu.py::test_buyuk_harfli_cikti - AssertionError: assert 'genel' == 'teknik'
1 failed, 1 passed in N.NNs
```

Bu raporu okumayı öğrenmek önemli:

- İlk satırdaki `.F`, testlerin sonuçlarıdır: Nokta geçen, `F` kalan (failed) bir testi gösterir.
- `FAILURES` bölümü, kalan her test için hatanın tam yerini (`>` işaretli satır) ve nedenini gösterir. pytest, `assert` satırını çözümleyip iki tarafın değerlerini de yazar: Fonksiyon `'genel'` döndürmüş, biz `'teknik'` bekliyorduk. Altındaki `-` ve `+` satırları beklenen ile gerçekleşen arasındaki farkı gösterir.
- En alttaki satır özeti verir: Bir test kaldı, biri geçti. Süre her çalıştırmada farklı olacağı için kitapta `N.NN` olarak gösteriliyor.

Raporu gören biri, hatanın nerede olduğunu kodu açmadan bile anlayabilir. Bu bölümün geri kalanında kullanacağımız uygulamada bu hata düzeltilmiş durumda.

## 20.3 Test edilebilir tasarım

Test edeceğimiz uygulama, 14. bölümdeki müşteri destek yönlendiricisinin sadeleştirilmiş bir hâli:

**Dosya:** `kod/bolum20/destek.py`

```python
"""Test edeceğimiz uygulama: müşteri mesajlarını sınıflandırıp yanıtlayan bir graf."""
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

KATEGORILER = ("fatura", "teknik", "genel")


class Durum(TypedDict, total=False):
    mesaj: str
    kategori: str
    yanit: str


def kategori_temizle(model_ciktisi: str) -> str:
    """Modelin serbest metin cevabını geçerli bir kategoriye çevirir."""
    kelime = model_ciktisi.strip().strip(".!\"'")
    kelime = kelime.replace("İ", "i").replace("I", "ı").lower()     # Türkçe küçük harf
    return kelime if kelime in KATEGORILER else "genel"


def yonlendir(state: Durum) -> Literal["fatura_yaniti", "teknik_yanit", "genel_yanit"]:
    return {"fatura": "fatura_yaniti", "teknik": "teknik_yanit"}.get(state["kategori"], "genel_yanit")


def graf_olustur(model: BaseChatModel, checkpointer=None):
    """Grafı, dışarıdan verilen bir modelle kurar."""

    def siniflandir(state: Durum) -> Durum:
        yanit = model.invoke(
            "Bu müşteri mesajını sınıflandır. Yalnızca tek kelime yaz: fatura, teknik ya da genel.\n"
            f"Mesaj: {state['mesaj']}"
        )
        return {"kategori": kategori_temizle(yanit.text)}

    def fatura_yaniti(state: Durum) -> Durum:
        yanit = model.invoke(f"Fatura ekibi olarak bu mesaja kısa ve nazik bir yanıt yaz:\n{state['mesaj']}")
        return {"yanit": yanit.text}

    def teknik_yanit(state: Durum) -> Durum:
        yanit = model.invoke(f"Teknik destek olarak bu soruna kısa, adım adım bir çözüm yaz:\n{state['mesaj']}")
        return {"yanit": yanit.text}

    def genel_yanit(state: Durum) -> Durum:
        return {"yanit": "Mesajınız ilgili ekibe iletildi. En kısa sürede dönüş yapacağız."}

    kurucu = StateGraph(Durum)
    kurucu.add_node("siniflandir", siniflandir)
    kurucu.add_node("fatura_yaniti", fatura_yaniti)
    kurucu.add_node("teknik_yanit", teknik_yanit)
    kurucu.add_node("genel_yanit", genel_yanit)
    kurucu.add_edge(START, "siniflandir")
    kurucu.add_conditional_edges("siniflandir", yonlendir)
    for dugum in ("fatura_yaniti", "teknik_yanit", "genel_yanit"):
        kurucu.add_edge(dugum, END)
    return kurucu.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    from langchain_anthropic import ChatAnthropic

    graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
    print(graf.invoke({"mesaj": "Bu ay faturama iki kez abonelik ücreti yansımış."}))
```

Bu kodda, test etmeyi kolaylaştıran üç tasarım kararı var:

1. **Saf fonksiyonlar dışarıda.** Modelin çıktısını temizleyen `kategori_temizle` ve `yonlendir`, grafın dışında tanımlanmış, sıradan fonksiyonlar. Bunları test etmek için ne model ne de graf gerekir.
2. **Model dışarıdan veriliyor.** `graf_olustur`, kullanacağı modeli bir parametre olarak alıyor. Kodun içinde `ChatAnthropic(...)` diye sabit bir model yok. Böylece testlerde gerçek model yerine sahte bir model verebiliriz. Bir bileşenin ihtiyaç duyduğu şeyleri kendisinin oluşturması yerine dışarıdan almasına **bağımlılık enjeksiyonu** (dependency injection) denir; test edilebilir kodun temel tekniklerinden biridir.
3. **Checkpointer da dışarıdan veriliyor.** Testlerde `InMemorySaver`, üretimde kalıcı bir checkpointer kullanılabilir.

`if __name__ == "__main__":` bloğu (6. bölüm), dosya doğrudan çalıştırıldığında gerçek modelle bir deneme yapıyor; testler dosyayı içe aktardığında bu blok çalışmıyor.

## 20.4 Sahte modeller

LangChain, test için hazır sahte modeller sunar. En kullanışlısı `GenericFakeChatModel`: Ona bir mesaj listesi verirsiniz, her çağrıda sıradakini döndürür. Gerçek bir sohbet modeli gibi davranır: `invoke`, `stream` ve `ainvoke` metotları vardır; LangGraph onu gerçek bir modelden ayırt etmez.

İki eksiğini küçük bir alt sınıfla gideriyoruz:

**Dosya:** `kod/bolum20/sahte_model.py`

```python
"""Testlerde gerçek model yerine kullanacağımız sahte modeller."""
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage


class SahteModel(GenericFakeChatModel):
    """Önceden yazılmış cevapları sırayla veren ve kendisine gelen istemleri kaydeden model."""

    gelen_istemler: list[str] = []

    def _generate(self, messages: list[BaseMessage], *args, **kwargs):
        self.gelen_istemler.append(messages[-1].text)
        return super()._generate(messages, *args, **kwargs)

    def bind_tools(self, tools, **kwargs):
        # Araçları gerçekten kullanmıyoruz; araç çağrılarını cevaplara biz yazıyoruz.
        return self


def sahte_model(*cevaplar: str | AIMessage) -> SahteModel:
    mesajlar = [c if isinstance(c, AIMessage) else AIMessage(c) for c in cevaplar]
    return SahteModel(messages=iter(mesajlar))
```

- **`gelen_istemler`**: Modelin kendisine ne sorulduğunu kaydediyoruz. Böylece testlerde "doğru istem, doğru bilgilerle mi gönderildi?" diye kontrol edebiliyoruz. `_generate`, her sohbet modelinin cevap üretirken çağırdığı iç metottur; onu ezip (7. bölümdeki kalıtım) önce istemi kaydediyor, sonra işi üst sınıfa bırakıyoruz.
- **`bind_tools`**: Hazır sahte model araç bağlamayı desteklemiyor (`NotImplementedError` fırlatıyor). Ajanlar modelin `bind_tools` metodunu çağırdığı için, kendisini olduğu gibi döndüren bir sürüm ekliyoruz. Araç çağrılarını zaten cevaplara biz yazacağız.

`sahte_model(...)` yardımcı fonksiyonu da yazımı kısaltıyor: `sahte_model("fatura", "İade başlatıldı.")`, önce "fatura", sonra "İade başlatıldı." cevabını verecek bir model oluşturur.

## 20.5 Grafı test etmek

Şimdi testlerimizi yazabiliriz:

**Dosya:** `kod/bolum20/test_destek.py`

```python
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
```

*Çıktı:*

```text
............                                                                                 [100%]
12 passed in N.NNs
```

Testler dört gruba ayrılıyor; gerçek projelerde de bu katmanları öneririm:

**1. Saf fonksiyonlar.** `@pytest.mark.parametrize` dekoratörü (9. bölümde dekoratörleri görmüştük), aynı testi farklı girdilerle çalıştırır: `test_kategori_temizle` beş değil, altı ayrı test olarak sayılır. Modelin üretebileceği tuhaf cevapları (boşluklu, noktalı, tırnaklı, cümle hâlinde, boş, büyük harfli) burada tek tek denedik. Bunlar, gerçek bir modelin bir gün gerçekten üreteceği cevaplardır; her biri için güvenli bir davranış tanımlamış olduk.

**2. Uçtan uca graf.** Sahte modelle bütün grafı çalıştırıp üç şeyi kontrol ettik:
- **Sonuç**: Durumun son hâli beklendiği gibi mi?
- **Yol**: `stream_mode="updates"` ile hangi düğümlerin hangi sırayla çalıştığını topladık. Bir yönlendirme hatası en kolay böyle yakalanır.
- **Model ile etkileşim**: `gelen_istemler` sayesinde, müşterinin mesajının isteme gerçekten konduğunu ve genel yanıt yolunda modelin gereksiz yere çağrılmadığını doğruladık. İkincisi bir **maliyet** testi aslında: Model çağrısı sayısının artması, faturanızın artması demektir.

**3. Tek bir düğüm.** Derlenmiş grafın `nodes` sözlüğü düğümlere erişim sağlar; `graf.nodes["siniflandir"].invoke(durum)` yalnızca o düğümü çalıştırıp güncellemesini döndürür. Düğümler `graf_olustur`'un içinde tanımlandığı için onlara başka türlü erişemezdik.

**4. Grafın bir kısmı.** Uzun bir grafın yalnızca sondaki bir bölümünü test etmek istediğinizde, başını çalıştırmak zorunda değilsiniz. 16. bölümdeki `update_state`'i `as_node` parametresiyle kullanırsanız, durumu "o düğüm çalışmış ve bunu yazmış" gibi kaydedersiniz; ardından `invoke(None, ...)` grafı o noktadan sürdürür.

Bu testlerin hepsi bir saniyeden kısa sürede, internete bağlanmadan ve hiç para harcamadan çalıştı. Her kod değişikliğinden sonra çalıştırabilirsiniz.

## 20.6 Ajanları test etmek

Araç kullanan bir ajanda en çok merak ettiğimiz şey, modelin istediği aracın doğru argümanlarla çalıştırılıp sonucunun modele geri iletilmesidir. Sahte modelin cevaplarına araç isteklerini biz yazarak bunu test edebiliriz:

**Dosya:** `kod/bolum20/test_ajan.py`

```python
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
```

*Çıktı:*

```text
..                                                                                           [100%]
2 passed in N.NNs
```

- `arac_istegi` yardımcı fonksiyonu, 11. bölümde gördüğümüz biçimde, `tool_calls` alanı dolu bir `AIMessage` üretiyor. Sahte model ilk çağrıda bunu döndürünce ajan aracı çalıştırıyor, ikinci çağrıda da son cevabı veriyor.
- İlk test, mesaj türlerinin sırasını (`human`, `ai`, `tool`, `ai`), aracın gerçek sonucunu ve bu sonucun ikinci model çağrısına girdiğini kontrol ediyor.
- İkinci test bir **hata durumunu** belgeliyor: `create_agent`, araçta oluşan bir istisnayı varsayılan olarak yeniden fırlatıyor (15. bölümdeki `ToolNode` davranışı). `pytest.raises(...)` bağlam yöneticisi, içindeki kodun belirtilen istisnayı fırlatmasını bekler; fırlatmazsa test kalır. `match` parametresi hata mesajında aranacak metni belirtir. Bu tür testler, bir gün varsayılan davranış değişirse ya da birisi hata yönetimini değiştirirse sizi uyarır.

Gerçek modelin aracı doğru seçip seçmediği ise bir model davranışıdır; onu bu testlerle değil, 20.9'daki değerlendirmeyle ölçeriz.

## 20.7 Hata ayıklama

Testler bir şeyin bozulduğunu söyler; nedenini bulmak ise ayrı bir iştir. LangGraph'ta en güçlü hata ayıklama aracı, 16. bölümde tanıştığımız **durum geçmişidir**. Her adımdan sonra durumun tamamı kaydedildiği için, hatanın hangi adımda ortaya çıktığını geriye dönüp görebilirsiniz:

**Dosya:** `kod/bolum20/hata_ayiklama.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sepet: list[str]
    notlar: list[str]          # HATA: reducer yok, her yazım öncekini siler


def sepeti_kontrol_et(state: Durum) -> dict:
    return {"notlar": [f"sepette {len(state['sepet'])} ürün var"]}


def stok_kontrol_et(state: Durum) -> dict:
    return {"notlar": ["bütün ürünler stokta"]}


def kargo_hesapla(state: Durum) -> dict:
    return {"notlar": ["kargo ücretsiz"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([sepeti_kontrol_et, stok_kontrol_et, kargo_hesapla])
kurucu.add_edge(START, "sepeti_kontrol_et")
kurucu.add_edge("kargo_hesapla", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "siparis-42"}}

print("1) Belirti: Üç not bekliyorduk.")
sonuc = graf.invoke({"sepet": ["kitap", "kalem"], "notlar": []}, yapilandirma)
print(f"   notlar = {sonuc['notlar']}\n")

print("2) Durum geçmişini eskiden yeniye inceleyelim:")
for anlik in reversed(list(graf.get_state_history(yapilandirma))):
    adim = anlik.metadata["step"]
    sonraki = anlik.next[0] if anlik.next else "-"
    print(f"   adım {adim:>2} | sıradaki: {sonraki:<18} | notlar = {anlik.values.get('notlar')}")

print("\n3) Aynı grafı print_mode ile çalıştıralım (her adımın güncellemesi ekrana basılır):")
graf.invoke({"sepet": ["kitap"], "notlar": []}, {"configurable": {"thread_id": "siparis-43"}},
            print_mode="updates")
```

*Çıktı:*

```text
1) Belirti: Üç not bekliyorduk.
   notlar = ['kargo ücretsiz']

2) Durum geçmişini eskiden yeniye inceleyelim:
   adım -1 | sıradaki: __start__          | notlar = None
   adım  0 | sıradaki: sepeti_kontrol_et  | notlar = []
   adım  1 | sıradaki: stok_kontrol_et    | notlar = ['sepette 2 ürün var']
   adım  2 | sıradaki: kargo_hesapla      | notlar = ['bütün ürünler stokta']
   adım  3 | sıradaki: -                  | notlar = ['kargo ücretsiz']

3) Aynı grafı print_mode ile çalıştıralım (her adımın güncellemesi ekrana basılır):
[updates] {'sepeti_kontrol_et': {'notlar': ['sepette 1 ürün var']}}
[updates] {'stok_kontrol_et': {'notlar': ['bütün ürünler stokta']}}
[updates] {'kargo_hesapla': {'notlar': ['kargo ücretsiz']}}
```

Belirti açık: Üç düğüm birer not ekledi ama sonuçta tek not var. Durum geçmişinde her adımda `notlar` alanının **büyümek yerine değiştiğini** görüyoruz: Adım 1'de bir not var, adım 2'de o not gitmiş, yerine yenisi gelmiş. Bu, 13. bölümde öğrendiğiniz durumun tam belirtisidir: Alanda reducer yok, her güncelleme öncekinin üzerine yazıyor. Çözüm `notlar: Annotated[list[str], operator.add]`.

Üçüncü bölümde `invoke`'a verdiğimiz `print_mode="updates"` parametresi, sonucu döndürmenin yanında her adımın güncellemesini ekrana da basar. Kodunuzu değiştirmeden "içeride neler oluyor?" sorusuna hızlıca bakmanın en kolay yoludur. Daha da ayrıntılı bilgi için `stream_mode="debug"` her görevin başlangıcını ve sonucunu ayrı olaylar olarak verir.

Hata ayıklarken işinize yarayacak diğer araçları önceki bölümlerde gördünüz:

- **Grafın çizimi** (12. bölüm): `graf.get_graph().draw_mermaid()`. Bir kenarın yanlış düğüme gittiğinden şüphelendiğinizde önce çizime bakın.
- **Zaman yolculuğu** (16. bölüm): Hatalı bir adımdan önceki kontrol noktasına dönüp durumu düzeltin ve oradan devam edin. Özellikle uzun ve pahalı ajan çalıştırmalarında, her şeyi baştan çalıştırmadan farklı bir şey denemenizi sağlar.
- **Tip denetimi** (13. bölüm): `mypy`, durumu yanlış yazılmış anahtarlarla güncellemek gibi hataları kod çalışmadan yakalar.

## 20.8 Gözlemlenebilirlik

Testler ve hata ayıklama, geliştirme sırasında işe yarar. Uygulamanız üretimde, gerçek kullanıcılarla çalışırken ise başka sorular önem kazanır: Hangi düğüm yavaş? Bir sohbet ortalama kaç token harcıyor? Hangi model çağrıları hata veriyor? Bir sistemin iç durumunu dışarıdan, ürettiği kayıtlara bakarak anlayabilme yeteneğine **gözlemlenebilirlik** (observability) denir.

LangChain ve LangGraph'ta bunun temel mekanizması **geri çağırmalardır** (callbacks): Bir model çağrısı başladığında, bittiğinde ya da hata verdiğinde sizin yazdığınız metotları çağıran nesneler. Bir geri çağırma işleyicisi yazıp çalıştırma yapılandırmasına eklediğinizde, grafın içindeki bütün model çağrıları ona bildirilir:

**Dosya:** `kod/bolum20/gozlemleme.py`

```python
import logging
import sys
import time

from langchain_anthropic import ChatAnthropic
from langchain_core.callbacks import BaseCallbackHandler, get_usage_metadata_callback

from destek import graf_olustur

# Kütüphanelerin günlükleri yalnızca uyarı ve üstünde; bizimki bilgi düzeyinde
logging.basicConfig(stream=sys.stdout, level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
gunluk = logging.getLogger("destek")
gunluk.setLevel(logging.INFO)


class ModelGunlugu(BaseCallbackHandler):
    """Her model çağrısının hangi düğümden yapıldığını, süresini ve token sayısını kaydeder."""

    def __init__(self):
        self.baslangiclar = {}

    def on_chat_model_start(self, serialized, messages, *, run_id, metadata=None, **kwargs):
        self.baslangiclar[run_id] = (time.perf_counter(), (metadata or {}).get("langgraph_node", "?"))

    def on_llm_end(self, response, *, run_id, **kwargs):
        baslangic, dugum = self.baslangiclar.pop(run_id)
        kullanim = response.generations[0][0].message.usage_metadata or {}
        gunluk.info(
            "düğüm=%s süre=%.1fsn girdi=%s çıktı=%s token",
            dugum, time.perf_counter() - baslangic,
            kullanim.get("input_tokens"), kullanim.get("output_tokens"),
        )

    def on_llm_error(self, error, *, run_id, **kwargs):
        _, dugum = self.baslangiclar.pop(run_id, (0, "?"))
        gunluk.error("düğüm=%s model çağrısı başarısız: %r", dugum, error)


graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
mesajlar = ["Kartımdan iki kez çekim yapılmış.", "Uygulama açılışta donuyor."]

with get_usage_metadata_callback() as toplam_kullanim:
    for mesaj in mesajlar:
        sonuc = graf.invoke({"mesaj": mesaj}, {"callbacks": [ModelGunlugu()]})
        gunluk.info("kategori=%s yanıt uzunluğu=%d karakter", sonuc["kategori"], len(sonuc["yanit"]))

for model_adi, kullanim in toplam_kullanim.usage_metadata.items():
    print(f"\nToplam ({model_adi}): {kullanim['input_tokens']} girdi + {kullanim['output_tokens']} çıktı token")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
INFO destek: düğüm=siniflandir süre=0.2sn girdi=64 çıktı=3 token
INFO destek: düğüm=fatura_yaniti süre=0.6sn girdi=54 çıktı=43 token
INFO destek: kategori=fatura yanıt uzunluğu=155 karakter
INFO destek: düğüm=siniflandir süre=0.2sn girdi=63 çıktı=4 token
INFO destek: düğüm=teknik_yanit süre=2.6sn girdi=50 çıktı=331 token
INFO destek: kategori=teknik yanıt uzunluğu=1045 karakter

Toplam (qwen4-35b-a3b): 231 girdi + 381 çıktı token
```

- **`BaseCallbackHandler`**'dan türeyen sınıfımız üç olayı dinliyor: `on_chat_model_start` (çağrı başladı), `on_llm_end` (bitti) ve `on_llm_error` (hata). Her çağrının bir `run_id`'si (çalıştırma kimliği) var; başlangıç zamanını bu kimlikle saklayıp bitişte süreyi hesaplıyoruz. `metadata` içindeki `langgraph_node`, 18. bölümdeki akış bilgisinde gördüğümüz alanın aynısı: çağrıyı yapan düğüm.
- **`logging`**, Python'un standart **günlük** (log) modülüdür. `print`'ten farkı, her mesajın bir düzeyi (`DEBUG`, `INFO`, `WARNING`, `ERROR`) ve bir kaynağı (`getLogger("destek")`) olmasıdır; hangi düzeydeki mesajların nereye yazılacağını tek bir yerden ayarlarsınız. Örnekte kütüphanelerin günlüklerini yalnızca uyarı düzeyine, kendi günlüğümüzü bilgi düzeyine ayarladık. Üretimde bu günlükler bir dosyaya ya da bir günlük toplama servisine gider.
- **`get_usage_metadata_callback()`**, içindeki bütün model çağrılarının token kullanımını modele göre toplayan hazır bir bağlam yöneticisi. Sözlüğün anahtarı, API'nin bildirdiği model adıdır; kitaptaki çıktıda bu yüzden test için kullandığım yerel modelin adı görünüyor.

Çıktıdaki tablo tek başına çok şey anlatıyor: Sınıflandırma çağrıları kısa ve hızlı; teknik yanıt ise diğerlerinden çok daha fazla token üretiyor ve en uzun süren adım. Bir maliyet ya da hız sorunu yaşadığınızda nereye bakacağınızı böyle bir kayıt söyler.

### LangSmith

Kendi geri çağırma işleyicinizi yazmak öğretici ve esnektir, ama üretimde genellikle hazır bir **izleme** (tracing) platformu kullanılır. LangChain ekibinin **LangSmith** platformu, LangGraph ile neredeyse hiç kod yazmadan çalışır: Birkaç ortam değişkeni (`LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` ve isteğe bağlı olarak `LANGSMITH_PROJECT`) ayarladığınızda, her çalıştırmanın bütün adımları, model çağrıları, istemler, cevaplar, süreler ve token sayıları bir web arayüzünde ağaç yapısında görüntülenir. Bu harici, ücretli bir servis olduğu için kitapta test etmedim; ayrıntılar için belgelerine bakabilirsiniz. Benzer işi gören başka platformlar ve OpenTelemetry gibi açık standartlar da vardır.

Hangisini kullanırsanız kullanın, bir uyarı: İzleme kayıtları, kullanıcıların mesajlarını ve modelin cevaplarını içerir. Kişisel verileri hangi servise gönderdiğinize ve ne kadar süre sakladığınıza dikkat edin.

## 20.9 Değerlendirme

Sahte modellerle grafın mantığını test ettik. Ama asıl soru hâlâ ortada: Gerçek model mesajları **doğru** sınıflandırıyor mu? Bunu ölçmenin yolu, doğru cevabını bildiğiniz örneklerden oluşan bir **veri kümesi** hazırlayıp modeli bu örnekler üzerinde çalıştırmaktır. Buna **değerlendirme** (evaluation, kısaca "eval") denir:

**Dosya:** `kod/bolum20/degerlendirme.py`

```python
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field

from destek import graf_olustur

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
graf = graf_olustur(model)

# --- 1. Etiketli veri kümesiyle sınıflandırıcıyı ölçmek ---
VERI_KUMESI = [
    ("Faturamda tanımadığım bir ücret var.", "fatura"),
    ("Otomatik ödeme talimatımı nasıl iptal ederim?", "fatura"),
    ("Kartımdan iki kez çekim yapılmış.", "fatura"),
    ("Şifremi sıfırlama e-postası gelmiyor.", "teknik"),
    ("Uygulama güncellemeden sonra açılmıyor.", "teknik"),
    ("Modemin ışığı kırmızı yanıp sönüyor.", "teknik"),
    ("Mağazanız pazar günleri açık mı?", "genel"),
    ("Çalışanınız çok yardımcı oldu, teşekkürler.", "genel"),
    ("Ödeme sayfası sürekli hata veriyor.", "?"),       # belirsiz: fatura mı, teknik mi?
]

dogru = 0
olculen = 0
for mesaj, beklenen in VERI_KUMESI:
    tahmin = graf.nodes["siniflandir"].invoke({"mesaj": mesaj})["kategori"]
    if beklenen == "?":
        print(f"  [belirsiz] {mesaj!r} -> {tahmin}")
        continue
    olculen += 1
    dogru += tahmin == beklenen
    if tahmin != beklenen:
        print(f"  [HATA] {mesaj!r}: beklenen={beklenen}, tahmin={tahmin}")
print(f"Doğruluk: {dogru}/{olculen} = %{100 * dogru / olculen:.0f}\n")


# --- 2. Bir modelle başka bir modelin cevabını puanlamak ---
class Puan(BaseModel):
    gerekce: str = Field(description="Önce yanıtı üç ölçüte göre kısaca değerlendir (en fazla iki cümle)")
    nazik: bool = Field(description="Yanıt nazik ve saygılı mı?")
    somut_adim: bool = Field(description="Yanıt, müşterinin uygulayabileceği en az bir somut adım içeriyor mu?")
    uydurma_yok: bool = Field(description="Yanıt, müşterinin mesajında olmayan şeyleri (sipariş numarası, "
                                          "tarih, tutar gibi) kesin bilgi gibi sunmaktan kaçınıyor mu?")


hakem = model.with_structured_output(Puan, method="json_schema")
mesaj = "Uygulama güncellemeden sonra açılmıyor."
yanit = graf.invoke({"mesaj": mesaj})["yanit"]
puan = hakem.invoke(
    "Bir müşteri destek yanıtını değerlendiriyorsun.\n"
    f"Müşteri mesajı: {mesaj}\nDestek yanıtı:\n{yanit}"
)
print(f"Hakem: nazik={puan.nazik}, somut_adim={puan.somut_adim}, uydurma_yok={puan.uydurma_yok}")
print(f"Gerekçe: {puan.gerekce}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
  [HATA] 'Otomatik ödeme talimatımı nasıl iptal ederim?': beklenen=fatura, tahmin=genel
  [belirsiz] 'Ödeme sayfası sürekli hata veriyor.' -> teknik
Doğruluk: 7/8 = %88

Hakem: nazik=True, somut_adim=True, uydurma_yok=True
Gerekçe: Destek yanıtı temel olarak doğru ve kapsamlı adımlar içeriyor (yeniden başlatma, önbellek temizleme, yeniden yükleme, OS kontrolü, depolama kontrolü). Ancak iki dil hatası var: (1) 'çoğu zaman işe yarasını' ifadesi bozuk — doğru şe …(satır kısaltıldı)
```

**Birinci bölüm**, sınıflandırıcıyı etiketli sekiz örnek üzerinde ölçüyor. Yine `graf.nodes["siniflandir"]` ile yalnızca sınıflandırma düğümünü çalıştırdık; yanıt üretmenin maliyetine katlanmadık. Sonuç tek bir sayı ("doğruluk") ve hatalı örneklerin listesi. Test modelim "otomatik ödeme talimatı iptali" mesajını fatura yerine genel olarak sınıflandırdı. Bu bilgiyle istemi geliştirebilir (ör. "Ödeme talimatları ve abonelik işlemleri de faturadır.") ve değerlendirmeyi yeniden çalıştırıp doğruluğun arttığını görebilirsiniz. İstem mühendisliğini tahmine değil ölçüme dayandırmanın yolu budur.

Veri kümesine bilerek bir **belirsiz** örnek de koydum: "Ödeme sayfası sürekli hata veriyor." Fatura mı, teknik mi? Böyle örnekler doğruluk hesabına katılmaz, ama gözden geçirmek önemlidir: Ekibinizin bile üzerinde anlaşamadığı bir örnekte modelden tutarlılık bekleyemezsiniz. Belirsiz örnekler genellikle kategori tanımlarınızın netleştirilmesi gerektiğini gösterir.

**İkinci bölüm** daha zor bir soruyla uğraşıyor: Serbest metin bir yanıtın kalitesi nasıl ölçülür? Tek bir doğru cevap yoktur. Yaygın bir yöntem, yanıtı **başka bir model çağrısıyla puanlamaktır**; buna **hakem model** (LLM-as-a-judge) yöntemi denir. Hakeme açık ölçütler verdik: nazik mi, somut bir adım içeriyor mu, uydurma bilgi var mı? Her ölçüt evet/hayır biçiminde; "1'den 10'a puan ver" gibi belirsiz ölçekler yerine net sorular sormak, hakem kararlarını çok daha tutarlı yapar.

`gerekce` alanının şemada **ilk sırada** olduğuna dikkat edin. Model, yapılandırılmış çıktıyı alanların sırasıyla üretir; gerekçe önde olunca önce değerlendirmeyi yazar, sonra karar verir. Bu sırayı başta tersine yazmıştım ve test modelim üç ölçüte de "hayır" derken gerekçesinde yanıtı övdü. Sırayı değiştirdikten sonra da bir çalıştırmada aynı çelişki bir kez daha ortaya çıktı. Buradan çıkarılacak ders şu: **Hakem de bir modeldir ve hata yapar.** Hakemi kullanmadan önce, birkaç düzine örnekte onun kararlarını kendi kararlarınızla karşılaştırın; tutarlılığı düşükse ölçütleri netleştirin ya da daha güçlü bir model kullanın.

> **Değerlendirmeyi ne zaman çalıştırmalı?** İstemi, modeli ya da grafın yapısını her değiştirdiğinizde. Veri kümenizi zamanla büyütün: Üretimde karşılaştığınız her hatalı örnek, doğru etiketiyle veri kümesine eklenmeyi hak eder. Yazılım testlerinde "bir hatayı düzelttiğinde, onu yakalayan bir test ekle" kuralı neyse, değerlendirmede de budur.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| pytest hiç test bulamıyor (`no tests ran`) | Dosya ya da fonksiyon adı `test_` ile başlamıyor | Dosyayı `test_*.py`, fonksiyonları `test_*` olarak adlandırın |
| Testler gerçek API'ye istek atıyor, yavaş ve ücretli | Model kodun içinde sabit olarak oluşturulmuş | Modeli parametre olarak alın; testlerde sahte model verin |
| `NotImplementedError` (sahte modelle ajan testi) | Hazır sahte model `bind_tools`'u desteklemiyor | Alt sınıfta `bind_tools`'u kendisini döndürecek şekilde tanımlayın |
| `StopIteration` ya da benzeri bir hata | Sahte modele verilen cevaplar tükendi; graf beklenenden fazla model çağrısı yaptı | Cevap sayısını kontrol edin; bu, aslında bir hatayı yakalamış olabilir |
| Testler birbirini etkiliyor | Testler arasında ortak bir checkpointer, model ya da `thread_id` paylaşılıyor | Her testte yeni bir sahte model ve checkpointer oluşturun |
| Hakem model kendi gerekçesiyle çelişen kararlar veriyor | Karar alanları gerekçeden önce üretiliyor; ölçütler belirsiz | Gerekçeyi şemada başa alın, ölçütleri evet/hayır sorularına çevirin, hakemi insan etiketleriyle doğrulayın |
| Günlükler kütüphane mesajlarıyla doluyor | Kök günlükçünün düzeyi `INFO` | Kök düzeyi `WARNING` yapıp yalnızca kendi günlükçünüzü `INFO`'ya ayarlayın |

## Özet

- LLM uygulamalarında belirlenimci parçalar (kod, yönlendirme, araçlar, grafın yapısı) klasik testlerle, model davranışı ise değerlendirmeyle sınanır.
- `pytest`, `test_` ile başlayan dosya ve fonksiyonları bulup çalıştırır; `assert` başarısız olduğunda ayrıntılı bir rapor verir. `parametrize` aynı testi farklı girdilerle, `pytest.raises` bir istisnanın fırlatıldığını sınar.
- Modeli ve checkpointer'ı dışarıdan almak (bağımlılık enjeksiyonu), kodu test edilebilir kılar. `GenericFakeChatModel` önceden belirlenmiş cevaplar verir; küçük bir alt sınıfla gelen istemleri kaydedip araç bağlamayı destekleyebilirsiniz.
- Grafı katmanlar hâlinde test edin: saf fonksiyonlar, tek düğüm (`graf.nodes[...]`), uçtan uca graf (sonuç, yol, model etkileşimi) ve `update_state(..., as_node=...)` ile grafın bir kısmı.
- Hata ayıklamada durum geçmişi (`get_state_history`), `print_mode="updates"` ve `stream_mode="debug"` içeride ne olduğunu gösterir.
- Geri çağırma işleyicileri ve `logging` ile model çağrılarının süresini, token sayısını ve hatalarını kaydedersiniz; `get_usage_metadata_callback` token kullanımını toplar. LangSmith gibi platformlar bunu hazır sunar.
- Değerlendirme, etiketli bir veri kümesiyle model davranışını ölçer. Serbest metinler için hakem model kullanılabilir, ama hakemin kendisi de doğrulanmalıdır.

## Alıştırmalar

1. **Eksik testler.** `test_destek.py`'ye iki test ekleyin: (a) Teknik bir mesajda modelin ikinci çağrısına giden istemin "Teknik destek" ifadesini içerdiğini, (b) `graf_olustur`'a checkpointer verildiğinde aynı `thread_id` ile ikinci bir mesaj gönderildiğinde durumun yeni mesajla güncellendiğini doğrulayın.
2. **Asenkron test.** 12. bölümdeki gibi asenkron bir düğümü olan küçük bir graf yazın ve onu `ainvoke` ile test edin. pytest asenkron testleri doğrudan çalıştıramaz; `pytest-asyncio` eklentisini kurup test fonksiyonunu `async def` ile tanımlayın ve `@pytest.mark.asyncio` ile işaretleyin. Sahte modelin `ainvoke` ile de çalıştığını gözlemleyin.
3. **Araç kullanım sayacı.** 20.8'deki geri çağırma işleyicisine `on_tool_start` ve `on_tool_end` metotlarını ekleyerek, bir ajan çalıştırmasında hangi aracın kaç kez çağrıldığını sayan bir sınıf yazın. 15. bölümdeki ajanlardan biriyle deneyin.
4. **İstemi ölçerek geliştirmek.** 20.9'daki veri kümesine kendi örneklerinizden en az altı tane daha ekleyin (özellikle zor olanlardan). Sınıflandırma istemini iyileştirin ve değerlendirmeyi önceki ve sonraki istemle çalıştırıp iki doğruluk oranını karşılaştırın. (İpucu: `graf_olustur`'a istemi de parametre olarak verebilirsiniz.)

Çözümler: `kod/cozumler/bolum20.py`
