import time


def model_yaniti_akit(yanit):
    """Bir dil modelinin yanıtını kelime kelime akıtıyormuş gibi davranan üreteç."""
    for kelime in yanit.split(" "):
        time.sleep(0.05)          # modelin bir sonraki parçayı üretmesini bekliyormuşuz gibi
        yield kelime + " "


yanit = "Üreteçler sayesinde uzun bir yanıtın tamamını beklemeden ilk kelimeleri gösterebiliriz."
for parca in model_yaniti_akit(yanit):
    print(parca, end="", flush=True)
print()

toplam_uzunluk = sum(len(parca) for parca in model_yaniti_akit(yanit))
print(f"Toplam karakter: {toplam_uzunluk}")
