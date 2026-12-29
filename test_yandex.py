"""Тест подключения к YandexGPT API."""

import requests
from config import YANDEX_API_KEY, YANDEX_FOLDER_ID

print("=" * 60)
print("ТЕСТ YANDEXGPT API")
print("=" * 60)

print(f"\nAPI Key: {YANDEX_API_KEY[:10]}...")
print(f"Folder ID: {YANDEX_FOLDER_ID}")

# Проверка 1: доступен ли хост
print("\n1. Проверка доступности хоста...")
try:
    resp = requests.get("https://llm.api.cloud.yandex.net", timeout=10)
    print(f"   Статус: {resp.status_code}")
except Exception as e:
    print(f"   Ошибка: {e}")

# Проверка 2: тестовый запрос к YandexGPT
print("\n2. Тестовый запрос к YandexGPT...")
url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
headers = {
    "Authorization": f"Api-Key {YANDEX_API_KEY}",
    "Content-Type": "application/json",
}
data = {
    "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt/latest",
    "completionOptions": {
        "stream": False,
        "temperature": 0.6,
        "maxTokens": "100",
    },
    "messages": [
        {"role": "user", "text": "Напиши одно слово: привет"}
    ],
}

print("   Отправка запроса (таймаут 60 секунд)...")
try:
    resp = requests.post(url, headers=headers, json=data, timeout=60)
    print(f"   Статус ответа: {resp.status_code}")
    print(f"   Тело ответа: {resp.text[:500]}")
    
    if resp.status_code == 200:
        result = resp.json()
        text = result.get("result", {}).get("alternatives", [{}])[0].get("message", {}).get("text", "")
        print(f"\n✅ УСПЕХ! YandexGPT ответил: '{text}'")
    elif resp.status_code == 401:
        print("\n❌ ОШИБКА 401: Неверный API-ключ")
    elif resp.status_code == 403:
        print("\n❌ ОШИБКА 403: Foundation Models не подключён или нет прав")
    elif resp.status_code == 404:
        print("\n❌ ОШИБКА 404: Неверный Folder ID или модель")
    else:
        print(f"\n⚠️ Неожиданный статус: {resp.status_code}")
except requests.exceptions.Timeout:
    print("\n❌ ТАЙМАУТ: YandexGPT не ответил за 60 секунд")
    print("   Возможные причины:")
    print("   - Плохой интернет")
    print("   - Прокси/фаервол блокирует запрос")
    print("   - Yandex Cloud перегружен")
except Exception as e:
    print(f"\n❌ ОШИБКА: {e}")

print("\n" + "=" * 60)
