from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from langgraph.graph import add_messages

gecmis = [
    HumanMessage("İstanbul'un nüfusu kaç?", id="m1"),
    AIMessage("Yaklaşık 16 milyon.", id="m2"),
]


def goster(baslik, mesajlar):
    print(baslik)
    for m in mesajlar:
        print(f"  {m.id}  {type(m).__name__:<12} {m.content}")


# 1) Yeni kimlikli mesajlar sona eklenir
gecmis = add_messages(gecmis, [HumanMessage("Peki Ankara'nın?", id="m3")])
goster("Ekleme:", gecmis)

# 2) Aynı kimlikli mesaj, eskisinin yerine geçer
gecmis = add_messages(gecmis, [AIMessage("Yaklaşık 15,7 milyon (2024).", id="m2")])
goster("Güncelleme:", gecmis)

# 3) RemoveMessage, verilen kimlikli mesajı siler
gecmis = add_messages(gecmis, [RemoveMessage(id="m1")])
goster("Silme:", gecmis)

# 4) Demetler ve sözlükler mesaj nesnelerine çevrilir; kimliksizlere kimlik verilir
yeni = add_messages([], [("user", "Merhaba"), {"role": "assistant", "content": "Selam!"}])
for m in yeni:
    print(f"{type(m).__name__}: {m.content!r}, kimlik verildi mi? {m.id is not None}")
