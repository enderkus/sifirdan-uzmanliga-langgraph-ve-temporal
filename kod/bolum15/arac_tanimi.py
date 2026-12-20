import json

from langchain_core.tools import tool


@tool(parse_docstring=True)
def kargo_ucreti(agirlik_kg: float, sehir: str, hizli: bool = False) -> str:
    """Bir paketin kargo ücretini hesaplar.

    Args:
        agirlik_kg: Paketin kilogram cinsinden ağırlığı.
        sehir: Teslimat yapılacak şehir.
        hizli: Ertesi gün teslimat istenip istenmediği.
    """
    ucret = 50 + agirlik_kg * 12 + (40 if hizli else 0)
    return f"{sehir} için {ucret:.2f} TL"


print(f"Tipi       : {type(kargo_ucreti).__name__}")
print(f"Adı        : {kargo_ucreti.name}")
print(f"Açıklaması : {kargo_ucreti.description}")

# Araç sıradan bir Runnable: invoke ile doğrudan çağrılabilir
print(f"Deneme     : {kargo_ucreti.invoke({'agirlik_kg': 2.5, 'sehir': 'Trabzon'})}")

# Modele gönderilen tanım: ad, açıklama ve parametrelerin JSON şeması
sema = kargo_ucreti.tool_call_schema.model_json_schema()
print(json.dumps(sema["properties"], ensure_ascii=False, indent=2))
print(f"Zorunlu    : {sema['required']}")
