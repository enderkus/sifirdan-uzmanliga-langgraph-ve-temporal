from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, SystemMessage, trim_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

# --- Yöntem 1: Modele göndermeden önce kırpmak (durum değişmez) ---
sohbet = [SystemMessage("Sen yardımsever bir asistansın.")]
for i in range(1, 6):
    sohbet += [HumanMessage(f"soru {i}"), AIMessage(f"cevap {i}")]

kirpilmis = trim_messages(
    sohbet,
    max_tokens=5,             # en fazla 5 "birim"
    token_counter=len,        # burada her mesajı 1 birim sayıyoruz
    strategy="last",          # en yenileri tut
    start_on="human",         # kırpılmış geçmiş bir kullanıcı mesajıyla başlasın
    include_system=True,      # sistem mesajını her zaman koru
)
print("Kırpılmış:", [m.content for m in kirpilmis])


# --- Yöntem 2: Eski mesajları durumdan silmek ---
def cevapla(state: MessagesState) -> dict:
    return {"messages": [AIMessage(f"{len(state['messages'])} mesaj görüyorum")]}


def temizle(state: MessagesState) -> dict:
    eskiler = state["messages"][:-4]                  # son 4 mesaj dışındakiler
    return {"messages": [RemoveMessage(id=m.id) for m in eskiler]}


kurucu = StateGraph(MessagesState)
kurucu.add_sequence([cevapla, temizle])
kurucu.add_edge(START, "cevapla")
kurucu.add_edge("temizle", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "kirpma"}}

for i in range(1, 5):
    sonuc = graf.invoke({"messages": [HumanMessage(f"mesaj {i}")]}, yapilandirma)
    print(f"Tur {i}: {sonuc['messages'][-1].content!r:>22} | durumda: {[m.content for m in sonuc['messages']]}")
