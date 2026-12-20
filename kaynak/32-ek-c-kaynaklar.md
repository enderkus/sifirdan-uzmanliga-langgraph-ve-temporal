# Ek C: Kaynaklar

Bu kitap bir başlangıç noktası. Öğrenmeye devam etmek için en güvenilir kaynaklar, kullandığımız araçların resmî belgeleridir: Kütüphaneler değiştikçe ilk onlar güncellenir. Aşağıdaki adresler bu kitabın yazıldığı tarihte geçerliydi.

## Kitabın kendi kaynakları

- **Kod deposu.** Kitaptaki bütün örnekler `kod/bolumNN/`, alıştırma çözümleri `kod/cozumler/` klasöründe. Her örnek, kitapta gösterilen çıktıyı üreten dosyanın kendisidir.
- **Sürümler.** `pyproject.toml` ve `uv.lock` dosyaları, kitabın test edildiği ortamı birebir kurmanızı sağlar: `uv sync`.

## Python

- **Python belgeleri ve resmî eğitim**: <https://docs.python.org/3/tutorial/>. Kitabın Birinci Kısmı'nda anlattığımız konuların hepsinin daha ayrıntılı anlatımı. Standart kütüphanenin başvuru belgeleri de aynı sitede.
- **uv**: <https://docs.astral.sh/uv/>. Proje yönetimi, Python sürümleri, bağımlılıklar.
- **Pydantic**: <https://docs.pydantic.dev/>. Doğrulama kuralları, özel tipler, ayarlar yönetimi.
- **pytest**: <https://docs.pytest.org/>. Fikstürler, `parametrize`, eklentiler.
- **pytest-asyncio**: <https://pytest-asyncio.readthedocs.io/>. Asenkron testler ve fikstürler.

## LangGraph ve LangChain

- **LangGraph belgeleri**: <https://docs.langchain.com/oss/python/langgraph/overview>. Kavramlar, rehberler ve API başvurusu. Bu kitapta değinip derinleşmediğimiz konular (dayanıklılık modları, önbellek, yeni akış biçimleri) için ilk bakılacak yer.
- **LangChain belgeleri**: <https://docs.langchain.com/oss/python/langchain/overview>. Modeller, mesajlar, araçlar, `create_agent` ve ara katmanlar.
- **LangGraph kaynak kodu**: <https://github.com/langchain-ai/langgraph>. Örnekler ve sürüm notları. Bir davranışı anlamanın en kesin yolu bazen kaynak koda bakmaktır.
- **LangSmith**: <https://docs.smith.langchain.com/>. LLM uygulamaları için izleme ve değerlendirme hizmeti (29. bölüm).

## Claude ve dil modelleri

- **Claude API belgeleri**: <https://platform.claude.com/docs>. Modeller, araç kullanımı, yapısal çıktı, istem önbelleği, toplu işleme, fiyatlar ve hız sınırları.
- **Etkili ajanlar kurmak** (Building effective agents): <https://www.anthropic.com/engineering/building-effective-agents>. 11. bölümdeki "iş akışı mı, ajan mı?" ayrımını ve 12–19. bölümlerdeki desenleri (istem zinciri, yönlendirme, paralellik, yönetici-işçi, değerlendirici-iyileştirici) anlatan kısa ve etkili bir yazı.

## Temporal

- **Temporal belgeleri**: <https://docs.temporal.io/>. Kavramlar (workflow, activity, olay geçmişi), sunucu kurulumu, Temporal Cloud.
- **Python SDK rehberi**: <https://docs.temporal.io/develop/python>. Bu kitapta kullandığımız her özelliğin ayrıntılı anlatımı: zaman aşımları, sinyaller, güncellemeler, sürümleme, test.
- **LangGraph entegrasyonu**: <https://docs.temporal.io/develop/python/integrations/langgraph>. `temporalio-langgraph` eklentisinin belgeleri (27. bölüm). Eklenti genç ve hızla gelişiyor; yeni sürümlerdeki değişiklikleri buradan izleyin.
- **Python SDK API başvurusu**: <https://python.temporal.io/>. Her sınıfın ve fonksiyonun parametreleri.
- **Python örnekleri**: <https://github.com/temporalio/samples-python>. Şifreleme kodeği (`encryption`), ortamdan yapılandırma (`env_config`), Prometheus ve OpenTelemetry, Pydantic dönüştürücü, sürümleme (`patching`, `worker_versioning`), zamanlamalar, yeniden oynatma ve LangGraph eklentisi (`langgraph_plugin`) dâhil birçok konu için çalışan örnekler.
- **Python SDK kaynak kodu**: <https://github.com/temporalio/sdk-python>.
- **Temporal kursları**: <https://learn.temporal.io/>. Ücretsiz, uygulamalı kurslar.
- **Topluluk forumu**: <https://community.temporal.io/>. Sorularınızı sorabileceğiniz, Temporal geliştiricilerinin de yanıt verdiği forum.
- **Kendi sunucunuz için**: Docker Compose örnekleri <https://github.com/temporalio/docker-compose>, Kubernetes için Helm şablonları <https://github.com/temporalio/helm-charts> (29. bölüm).

## Gözlem

- **Prometheus**: <https://prometheus.io/docs/introduction/overview/>. Metrik toplama ve alarmlar.
- **OpenTelemetry**: <https://opentelemetry.io/docs/>. Dağıtık izleme standardı.
- **Langfuse belgeleri**: <https://langfuse.com/docs>. İzleme, puanlar, veri kümeleri ve deneyler, istem yönetimi (20. ve 29. bölüm).
- **Langfuse'u kendi sunucunuza kurmak**: <https://langfuse.com/self-hosting>. Docker Compose, Kubernetes ve bulut kurulumları; üretim için gereken ayarlar. Kitaptaki Compose dosyası yerel deneme içindir; üretimde bu rehberi izleyin.
- **Langfuse kaynak kodu**: <https://github.com/langfuse/langfuse>. Resmî `docker-compose.yml` ve sürüm notları.
- **Docker belgeleri**: <https://docs.docker.com/get-started/>. İmajlar, kapsayıcılar, birimler; Compose dosyasının bütün seçenekleri için <https://docs.docker.com/compose/>.

## Bundan sonra ne yapmalı?

Okumak yetmez; bir şey inşa edin. Birkaç öneri:

1. **Bitirme projesini kendi alanınıza uyarlayın.** İade talepleri yerine kendi işinizden bir süreç seçin: izin talepleri, satın alma onayları, destek biletleri, belge incelemesi. Kararı kime vereceğinizi (model, kod, insan) her adım için ayrı ayrı düşünün.
2. **Bir değerlendirme seti kurun.** Seçtiğiniz süreç için 30–50 etiketli örnek toplayın ve modelin işini ne kadar iyi yaptığını ölçün (20. bölüm). Bir şeyi iyileştirmeden önce ölçmeyi alışkanlık hâline getirin.
3. **Bir şeyi bozun.** Worker'ı öldürün, ağı kesin, bir activity'yi yarıda bırakın, workflow kodunu değiştirip eski geçmişi yeniden oynatın. Sistemin nasıl davrandığını kendi gözünüzle görmek, bu kitaptaki her açıklamadan daha kalıcı bir öğretmendir.
4. **Belgeleri izleyin.** Bu kitapta kullandığımız kütüphanelerin sürüm notlarını takip edin. Yeni bir özellik çıktığında kendinize şunu sorun: Bu, hangi sorunu çözüyor ve ben o sorunu bugün nasıl çözüyorum?
