"""Langfuse için rastgele parolalar ve anahtarlar üretip .env dosyasına yazar.

docker-compose.yml ile aynı klasörde çalıştırın:
    uv run python ayarlari_olustur.py
"""
import os
import secrets
from pathlib import Path

hedef = Path(".env")
if hedef.exists():
    raise SystemExit(
        ".env zaten var; üzerine yazmıyorum. Baştan kurmak için önce Langfuse'u verileriyle "
        "birlikte silin (docker compose down -v), sonra .env dosyasını silip yeniden çalıştırın."
    )

ayarlar = {
    # Langfuse'un kullandığı servislerin parolaları
    "POSTGRES_PASSWORD": secrets.token_hex(16),
    "CLICKHOUSE_PASSWORD": secrets.token_hex(16),
    "REDIS_AUTH": secrets.token_hex(16),
    "MINIO_ROOT_PASSWORD": secrets.token_hex(16),
    # Oturumları imzalamak ve hassas verileri şifrelemek için anahtarlar
    "NEXTAUTH_SECRET": secrets.token_hex(32),
    "SALT": secrets.token_hex(32),
    "ENCRYPTION_KEY": secrets.token_hex(32),      # tam 64 onaltılık karakter olmalı
    # İlk açılışta oluşturulacak kullanıcı ve projenin API anahtarları
    "LANGFUSE_INIT_USER_EMAIL": "okur@example.com",
    "LANGFUSE_INIT_USER_PASSWORD": secrets.token_urlsafe(12),
    "LANGFUSE_INIT_PROJECT_PUBLIC_KEY": "pk-lf-" + secrets.token_hex(16),
    "LANGFUSE_INIT_PROJECT_SECRET_KEY": "sk-lf-" + secrets.token_hex(16),
}

satirlar = ["# ayarlari_olustur.py üretti. Parola içerir: paylaşmayın, git'e eklemeyin."]
satirlar += [f"{ad}={deger}" for ad, deger in ayarlar.items()]
hedef.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
hedef.chmod(0o600)          # yalnızca siz okuyabilin (Windows'ta etkisizdir)
print(".env dosyası oluşturuldu.\n")

print("Langfuse arayüzü: http://localhost:3000")
print(f"  e-posta: {ayarlar['LANGFUSE_INIT_USER_EMAIL']}")
print(f"  parola : {ayarlar['LANGFUSE_INIT_USER_PASSWORD']}\n")

ortam = {
    "LANGFUSE_PUBLIC_KEY": ayarlar["LANGFUSE_INIT_PROJECT_PUBLIC_KEY"],
    "LANGFUSE_SECRET_KEY": ayarlar["LANGFUSE_INIT_PROJECT_SECRET_KEY"],
    "LANGFUSE_BASE_URL": "http://localhost:3000",
}
print("Örnekleri çalıştıracağınız terminalde şu ortam değişkenlerini tanımlayın:")
for ad, deger in ortam.items():
    if os.name == "nt":                         # Windows PowerShell
        print(f'  $env:{ad} = "{deger}"')
    else:                                       # macOS ve Linux
        print(f'  export {ad}="{deger}"')
# kontrol: gecici-klasor
