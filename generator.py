"""Генерация карточек через YandexGPT и GigaChat для WB и Ozon."""

import requests
import json
import os
import time
import base64
import re
import urllib3
from dotenv import load_dotenv
from config import YANDEX_API_KEY, YANDEX_FOLDER_ID, PLATFORMS

load_dotenv()

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ============================================================
# УТИЛИТЫ ОЧИСТКИ
# ============================================================

def _clean_keywords(keywords: list) -> list:
    """Фильтрует keywords: убирает строки вида 'Ключ: значение' и дубликаты."""
    cleaned = []
    for kw in keywords:
        kw = str(kw).strip()
        if ":" in kw and len(kw) > 15:
            continue
        if len(kw) > 50:
            continue
        kw = kw.lower()
        if kw and kw not in cleaned:
            cleaned.append(kw)
    return cleaned[:20]


def _is_placeholder(value: str) -> bool:
    """Проверяет, является ли значение плейсхолдером."""
    if not value:
        return True
    
    value_lower = value.lower().strip()
    
    # Формат "[...]"
    if value.startswith("[") and value.endswith("]"):
        return True
    
    # Python None как строка
    if value_lower in ("none", "null", "undefined"):
        return True
    
    # Фразы-плейсхолдеры
    placeholder_phrases = [
        "не указан", "не указаны", "неизвестно", "н/д",
        "указать", "неизвестен", "неизвестна", "нет данных"
    ]
    for phrase in placeholder_phrases:
        if phrase in value_lower:
            return True
    
    return False


def _clean_attributes(attributes: dict) -> dict:
    """Очищает атрибуты от мусорных значений и плейсхолдеров."""
    cleaned = {}
    
    # Ключи, которые не имеют смысла для большинства товаров
    skip_keys = {"напряжение", "voltage", "напряжение питания", "power_supply"}
    
    for key, value in attributes.items():
        key = str(key).strip()
        
        # Пропускаем None/null значения (могут прийти как объект или строка)
        if value is None:
            continue
        if isinstance(value, str) and value.lower() in ("none", "null", "undefined"):
            continue
        
        value = str(value).strip()
        
        if not key or not value:
            continue
        
        # Пропускаем плейсхолдеры (любого формата)
        if _is_placeholder(value):
            continue
        
        # Пропускаем нерелевантные ключи
        if key.lower() in skip_keys:
            continue
        
        # Пропускаем слишком короткие значения
        if len(value) < 2:
            continue
        
        cleaned[key] = value
    
    return cleaned


def _clean_description(description: str) -> str:
    """Удаляет плейсхолдеры и строки с 'не указано' из описания."""
    if not description:
        return description
    
    lines = description.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line_stripped = line.strip()
        # Пропускаем строки с плейсхолдерами
        if '[указать' in line_stripped.lower():
            continue
        if 'не указано' in line_stripped.lower() or 'не указаны' in line_stripped.lower():
            continue
        if '[...' in line_stripped and ']' in line_stripped:
            continue
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)


def _extract_json_from_text(text: str) -> dict:
    """Извлекает JSON из текста модели, очищая от markdown-обёрток."""
    if not text:
        return None
    
    # Шаг 1: Убираем ВСЕ markdown-обёртки ```json ... ``` и просто ```
    text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()
    
    # Шаг 2: Ищем первый { и последний }
    start = text.find('{')
    end = text.rfind('}') + 1
    
    if start == -1 or end <= start:
        return None
    
    json_str = text[start:end]
    
    # Шаг 3: Пробуем распарсить
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass
    
    # Шаг 4: Если не вышло — пробуем исправить частые проблемы (trailing commas)
    json_str_fixed = re.sub(r',\s*}', '}', json_str)
    json_str_fixed = re.sub(r',\s*]', ']', json_str_fixed)
    
    try:
        return json.loads(json_str_fixed)
    except json.JSONDecodeError:
        pass
    
    # Шаг 5: Если всё ещё не вышло — ищем вложенные JSON-объекты
    pattern = re.compile(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}')
    matches = pattern.findall(text)
    
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    return None


# ============================================================
# WB ПРОМПТЫ
# ============================================================

WB_SYSTEM_PROMPT = (
    "Ты эксперт по маркетплейсу Wildberries с 10-летним опытом SEO-оптимизации карточек. "
    "Твоя цель: создавать продающие карточки, которые ранжируются в топ выдачи WB. "
    "Отвечай СТРОГО в формате JSON, без пояснений перед и после, без markdown-обёртки."
)

WB_USER_PROMPT = """Создай продающую карточку товара для Wildberries.

ТОВАР:
- Название: {product_name}
- Категория: {category}
- Характеристики: {attributes}

КОНТЕКСТ КОНКУРЕНТОВ:
- Средняя длина названия: {avg_title_len} символов
- Средняя длина описания: {avg_desc_len} символов
- Ключевые слова конкурентов: {keywords}

СТРОГИЕ ТРЕБОВАНИЯ К НАЗВАНИЮ (title):
- Длина: от {min_title} до {max_title} символов
- Формат: "Тип товара + Бренд + Модель + Ключевая характеристика + Назначение"
- Пример: "Перфоратор Bosch GBH 2-26 DRE 800Вт SDS-plus профессиональный"
- Включи ВСЕ переданные характеристики
- НЕ используй слова "хит", "топ", "лучший" — WB их пессимизирует

СТРОГИЕ ТРЕБОВАНИЯ К ОПИСАНИЮ (description):
- Длина: ОБЯЗАТЕЛЬНО от 800 до {max_desc} символов. Это критично!
- ОБЯЗАТЕЛЬНАЯ структура (3 абзаца, каждый минимум 250 символов):
  АБЗАЦ 1 (Вступление, 5-6 предложений): эмоциональное вступление с преимуществами. Расскажи, какие проблемы решает товар. Используй эмодзи (🔩💪✅⭐🏆).
  АБЗАЦ 2 (Характеристики, список минимум 8 пунктов): перечисли все характеристики в формате "- Параметр: значение". Добавь технические детали.
  АБЗАЦ 3 (Применение + комплектация, 5-6 предложений): где используется, комплектация, призыв к покупке.
- Используй ключевые слова из контекста естественно, без спама
- Эмодзи ОБЯЗАТЕЛЬНЫ в первом абзаце (минимум 4 разных)
- ПИШИ ПОДРОБНЕЕ — каждая характеристика должна иметь пояснение

СТРОГИЕ ТРЕБОВАНИЯ К КЛЮЧЕВЫМ СЛОВАМ (keywords):
- Количество: от 10 до 20 слов/фраз
- keywords — это ТОЛЬКО поисковые запросы, НЕ характеристики!
- Правильно: ["перфоратор", "bosch", "gbh 2-26", "сверление бетона"]
- НЕПРАВИЛЬНО: ["Мощность: 800 Вт"] — это для attributes!

СТРОГИЕ ТРЕБОВАНИЯ К ХАРАКТЕРИСТИКАМ (attributes):
- attributes — это словарь ключ-значение!
- Правильно: {{"Мощность": "800 Вт", "Вес": "2.7 кг"}}
- Заполни ВСЕ переданные атрибуты
- Добавь 5-7 релевантных характеристик, которые знаешь о товаре
- НЕ включай плейсхолдеры вида "[указать ...]" или "[... не указан]"
- НЕ включай значения None, null, "не указано"
- Если не знаешь значение — НЕ включай атрибут

ВЕРНИ СТРОГО JSON БЕЗ ```json ОБЁРТКИ, БЕЗ ПОЯСНЕНИЙ:
{{"title": "...", "description": "...", "keywords": [...], "attributes": {{"...": "..."}}}}"""


# ============================================================
# OZON ПРОМПТЫ
# ============================================================

OZON_SYSTEM_PROMPT = (
    "Ты эксперт по маркетплейсу Ozon с опытом работы с Rich-контентом и атрибутикой. "
    "Твоя цель: создавать структурированные карточки, которые проходят модерацию Ozon и конвертируют. "
    "Отвечай СТРОГО в формате JSON, без пояснений перед и после, без markdown-обёртки."
)

OZON_USER_PROMPT = """Создай структурированную карточку товара для Ozon.

ТОВАР:
- Название: {product_name}
- Категория: {category}
- Характеристики: {attributes}

КОНТЕКСТ КОНКУРЕНТОВ:
- Средняя длина названия: {avg_title_len} символов
- Средняя длина описания: {avg_desc_len} символов
- Ключевые слова конкурентов: {keywords}

СТРОГИЕ ТРЕБОВАНИЯ К НАЗВАНИЮ (title):
- Длина: ОБЯЗАТЕЛЬНО от {min_title} до {max_title} символов
- Формат: "Тип + Бренд + Модель + Серия + Ключевая характеристика + Назначение"
- Пример: "Перфоратор Bosch GBH 2-26 DRE Professional 800 Вт SDS-plus для бетона и кирпича"
- НЕ используй маркетинговые слова ("хит", "топ", "лучший", "скидка")
- НЕ используй эмодзи
- Включи все ключевые характеристики товара
- НЕ дублируй слова и фразы внутри названия

СТРОГИЕ ТРЕБОВАНИЯ К ОПИСАНИЮ (description):
- Длина: ОБЯЗАТЕЛЬНО от 1000 до {max_desc} символов
- СТРОГО БЕЗ ЭМОДЗИ — Ozon их не любит
- ОБЯЗАТЕЛЬНАЯ структура:

  ## Преимущества
  (5-6 предложений о ключевых преимуществах, с фактами и цифрами)

  ## Технические характеристики
  - Характеристика 1: значение
  - Характеристика 2: значение
  - ... (минимум 10 пунктов с конкретными значениями)

  ## Области применения
  (4-5 предложений о том, где используется товар)

  ## Комплектация
  (подробное перечисление того, что входит в комплект)

  ## Почему стоит выбрать
  (4-5 предложений с аргументами в пользу покупки)

- Используй факты, цифры, конкретные значения
- Ключевые слова вписывай естественно, без спама

СТРОГИЕ ТРЕБОВАНИЯ К КЛЮЧЕВЫМ СЛОВАМ (keywords):
- Количество: от 10 до 20 слов/фраз
- keywords — это ТОЛЬКО поисковые запросы, НЕ характеристики!
- Правильно: ["перфоратор", "bosch", "сверление бетона"]
- НЕПРАВИЛЬНО: ["Мощность: 800 Вт"] — это для attributes!
- Включи: название, бренд, модель, синонимы, сценарии использования
- НЕ дублируй слова из названия — добавляй новые

СТРОГИЕ ТРЕБОВАНИЯ К ХАРАКТЕРИСТИКАМ (attributes):
- attributes — это словарь ключ-значение!
- Правильно: {{"brand": "Bosch", "model": "GBH 2-26", "power": "800 Вт"}}
- Заполни ВСЕ переданные атрибуты
- Добавь релевантные характеристики, которые ТОЧНО знаешь о товаре
- НЕ добавляй атрибуты со значениями "не указано", "[указать ...]", "[... не указан]", None, null
- НЕ добавляй нерелевантные атрибуты (например, "напряжение" для обуви или книг)
- Если не знаешь значение — лучше не включай атрибут вообще
- Минимум: все переданные + 3-5 дополнительных релевантных

ВЕРНИ СТРОГО JSON БЕЗ ```json ОБЁРТКИ, БЕЗ ПОЯСНЕНИЙ:
{{"title": "...", "description": "...", "keywords": [...], "attributes": {{"...": "..."}}}}"""


# ============================================================
# ГЕНЕРАТОРЫ
# ============================================================

class YandexGPTGenerator:
    def __init__(self, model: str = "yandexgpt-lite"):
        self.api_key = YANDEX_API_KEY
        self.folder_id = YANDEX_FOLDER_ID
        self.model = model
        self.url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    def _get_prompts(self, platform: str, product_info: dict, analysis: dict):
        plat = PLATFORMS[platform]
        context = {
            "product_name": product_info['name'],
            "category": product_info['category'],
            "attributes": product_info.get('attributes', {}),
            "avg_title_len": analysis['avg_title_len'],
            "avg_desc_len": analysis['avg_desc_len'],
            "keywords": ', '.join(analysis.get('keywords', [])[:10]),
            "min_title": plat['min_title_length'],
            "max_title": plat['max_title_length'],
            "min_desc": plat['min_description_length'],
            "max_desc": plat['max_description_length']
        }
        if platform == "ozon":
            return OZON_SYSTEM_PROMPT, OZON_USER_PROMPT.format(**context)
        else:
            return WB_SYSTEM_PROMPT, WB_USER_PROMPT.format(**context)

    def _call_api(self, system_prompt: str, user_prompt: str, retries: int = 2) -> str:
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "modelUri": f"gpt://{self.folder_id}/{self.model}/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.6,
                "maxTokens": "3000"
            },
            "messages": [
                {"role": "system", "text": system_prompt},
                {"role": "user", "text": user_prompt}
            ]
        }
        for attempt in range(retries + 1):
            try:
                resp = requests.post(self.url, headers=headers, json=data, timeout=90)
                resp.raise_for_status()
                return resp.json()["result"]["alternatives"][0]["message"]["text"]
            except Exception as e:
                if attempt < retries:
                    print(f"   ⚠️ Попытка {attempt + 1} не удалась, повторяю...")
                    time.sleep(2)
                else:
                    return f"Ошибка API: {e}"

    def generate_card(self, platform: str, product_info: dict, analysis: dict) -> dict:
        system_prompt, user_prompt = self._get_prompts(platform, product_info, analysis)
        response_text = self._call_api(system_prompt, user_prompt)
        
        parsed = _extract_json_from_text(response_text)
        if not parsed:
            return {"title": response_text, "description": "", "keywords": [], "attributes": {}}
        
        parsed["keywords"] = _clean_keywords(parsed.get("keywords", []))
        parsed["attributes"] = _clean_attributes(parsed.get("attributes", {}))
        parsed["description"] = _clean_description(parsed.get("description", ""))
        
        return parsed


class GigaChatGenerator:
    def __init__(self):
        self.auth_key = os.getenv("GIGACHAT_AUTH_KEY", "")
        self.client_id = os.getenv("GIGACHAT_CLIENT_ID", "")
        self.client_secret = os.getenv("GIGACHAT_CLIENT_SECRET", "")
        self.token = None
        self.token_expiry = 0
        self.api_url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

    def _get_prompts(self, platform: str, product_info: dict, analysis: dict):
        plat = PLATFORMS[platform]
        context = {
            "product_name": product_info['name'],
            "category": product_info['category'],
            "attributes": product_info.get('attributes', {}),
            "avg_title_len": analysis['avg_title_len'],
            "avg_desc_len": analysis['avg_desc_len'],
            "keywords": ', '.join(analysis.get('keywords', [])[:10]),
            "min_title": plat['min_title_length'],
            "max_title": plat['max_title_length'],
            "min_desc": plat['min_description_length'],
            "max_desc": plat['max_description_length']
        }
        if platform == "ozon":
            return OZON_SYSTEM_PROMPT, OZON_USER_PROMPT.format(**context)
        else:
            return WB_SYSTEM_PROMPT, WB_USER_PROMPT.format(**context)

    def _get_token(self) -> str:
        if self.auth_key:
            return self.auth_key
        if not self.client_id or not self.client_secret:
            return ""
        if self.token and time.time() < self.token_expiry - 60:
            return self.token
        credentials = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        headers = {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
            "RqUID": "marketplace-agent-001"
        }
        try:
            resp = requests.post(
                "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
                headers=headers,
                data={"scope": "GIGACHAT_API_PERS"},
                timeout=30,
                verify=False
            )
            resp.raise_for_status()
            data = resp.json()
            self.token = data["access_token"]
            self.token_expiry = time.time() + (data["expires_at"] / 1000)
            return self.token
        except Exception as e:
            print(f"⚠️ Ошибка получения токена GigaChat: {e}")
            return ""

    def _call_api(self, system_prompt: str, user_prompt: str, retries: int = 3) -> str:
        token = self._get_token()
        if not token:
            return "Ошибка: нет токена GigaChat"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        data = {
            "model": "GigaChat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.6,
            "max_tokens": 3000,
            "update_interval": 0
        }
        for attempt in range(retries + 1):
            try:
                resp = requests.post(
                    self.api_url,
                    headers=headers,
                    json=data,
                    timeout=90,
                    verify=False
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
            except Exception as e:
                if attempt < retries:
                    print(f"   ⚠️ Попытка {attempt + 1} не удалась ({e}), повторяю через 3 сек...")
                    time.sleep(3)
                else:
                    return f"Ошибка API GigaChat: {e}"

    def generate_card(self, platform: str, product_info: dict, analysis: dict) -> dict:
        system_prompt, user_prompt = self._get_prompts(platform, product_info, analysis)
        response_text = self._call_api(system_prompt, user_prompt)
        
        parsed = _extract_json_from_text(response_text)
        if not parsed:
            return {"title": response_text, "description": "", "keywords": [], "attributes": {}}
        
        parsed["keywords"] = _clean_keywords(parsed.get("keywords", []))
        parsed["attributes"] = _clean_attributes(parsed.get("attributes", {}))
        parsed["description"] = _clean_description(parsed.get("description", ""))
        
        return parsed