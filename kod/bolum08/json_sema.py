import json

from pydantic import BaseModel, Field


class HavaDurumuSorgusu(BaseModel):
    """Bir şehrin hava durumunu sorgular."""

    sehir: str = Field(description="Hava durumu istenen şehir, ör. 'İzmir'")
    gun_sayisi: int = Field(default=1, ge=1, le=7, description="Kaç günlük tahmin")


sema = HavaDurumuSorgusu.model_json_schema()
print(json.dumps(sema, ensure_ascii=False, indent=2))
