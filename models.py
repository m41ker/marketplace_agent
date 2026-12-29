"""Pydantic-модели для валидации карточек маркетплейсов."""

from pydantic import BaseModel, field_validator
from config import PLATFORMS


class MarketplaceCard(BaseModel):
    platform: str
    product_name: str
    category: str
    title: str
    description: str
    keywords: list[str]
    attributes: dict
    quality_score: int = 85
    model_used: str = "yandexgpt"

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, v):
        if v not in PLATFORMS:
            raise ValueError(f"Неизвестная платформа: {v}. Допустимые: {list(PLATFORMS.keys())}")
        return v

    @field_validator("title")
    @classmethod
    def validate_title(cls, v, info):
        platform = info.data.get("platform")
        if platform and platform in PLATFORMS:
            max_len = PLATFORMS[platform]["max_title_length"]
            if len(v) > max_len:
                raise ValueError(f"Название слишком длинное для {platform} (макс {max_len})")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v, info):
        platform = info.data.get("platform")
        if platform and platform in PLATFORMS:
            max_len = PLATFORMS[platform]["max_description_length"]
            if len(v) > max_len:
                raise ValueError(f"Описание слишком длинное для {platform} (макс {max_len})")
        return v

    @field_validator("keywords")
    @classmethod
    def validate_keywords(cls, v):
        if not isinstance(v, list):
            raise ValueError("keywords должен быть списком")
        return v

    @field_validator("quality_score")
    @classmethod
    def validate_quality_score(cls, v):
        if not (0 <= v <= 100):
            raise ValueError("quality_score должен быть от 0 до 100")
        return v