"""Конфигурация API-ключей и настроек платформ."""

from dotenv import load_dotenv
import os

load_dotenv()

YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
GIGACHAT_AUTH_KEY = os.getenv("GIGACHAT_AUTH_KEY", "")
GIGACHAT_CLIENT_ID = os.getenv("GIGACHAT_CLIENT_ID", "")
GIGACHAT_CLIENT_SECRET = os.getenv("GIGACHAT_CLIENT_SECRET", "")

PLATFORMS = {
    "wb": {
        "name": "Wildberries",
        "max_title_length": 60,
        "min_title_length": 45,
        "max_description_length": 1500,
        "min_description_length": 800,
        "focus": "SEO-ключевые слова, эмоциональное описание, эмодзи, продающие формулировки",
        "style": "emotional",
        "use_emoji": True,
        "api_search_url": "https://search.wb.ru/exactmatch/ru/common/v4/search"
    },
    "ozon": {
        "name": "Ozon",
        "max_title_length": 120,
        "min_title_length": 90,
        "max_description_length": 5000,
        "min_description_length": 1000,
        "focus": "Структурированные факты, Rich-контент, обязательные атрибуты, без воды и эмодзи",
        "style": "factual",
        "use_emoji": False,
        "api_search_url": None
    }
}