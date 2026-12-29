"""Тест API-ключей YandexGPT и GigaChat."""

import os
from dotenv import load_dotenv
import requests

load_dotenv()

print("=" * 60)
print("ТЕСТ API-КЛЮЧЕЙ")
print("=" * 60)

# YandexGPT
yandex_key = os.getenv("YANDEX_API_KEY")
yandex_folder = os.getenv("YANDEX_FOLDER_ID")

print(f"\n1. YandexGPT:")
print(f"   API Key: {yandex_key[:10] if yandex_key else 'НЕ НАЙДЕН'}...")
print(f"   Folder ID: {yandex_folder}")

if yandex_key and yandex_folder:
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {"Authorization": f"Api-Key {yandex_key}", "Content-Type": "application/json"}
    data = {
        "modelUri": f"gpt://{yandex_folder}/yandexgpt-lite/latest",
        "completionOptions": {"stream": False, "temperature": 0.6, "maxTokens": "50"},
        "messages": [{"role": "user", "text": "Привет"}]
    }
    
    try:
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        print(f"   Статус: {resp.status_code}")
        if resp.status_code == 200:
            print(f"   ✅ YandexGPT работает!")
        elif resp.status_code == 401:
            print(f"   ❌ 401: Неверный API-ключ или Folder ID")
        elif resp.status_code == 403:
            print(f"   ❌ 403: Нет прав или FM не подключён")
        else:
            print(f"   ⚠️ Ответ: {resp.text[:200]}")
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
else:
    print(f"   ❌ Ключи не найдены в .env")

# GigaChat
gigachat_key = os.getenv("GIGACHAT_API_KEY")

print(f"\n2. GigaChat:")
print(f"   API Key: {gigachat_key[:20] if gigachat_key else 'НЕ НАЙДЕН'}...")

if gigachat_key:
    import base64
    try:
        decoded = base64.b64decode(gigachat_key).decode()
        print(f"   Декодировано: {decoded[:30]}...")
    except:
        print(f"   ⚠️ Ключ не в base64 формате!")
    
    headers = {
        "Authorization": f"Basic {gigachat_key}",
        "Content-Type": "application/x-www-form-urlencoded",
        "RqUID": "test-uuid-1234"
    }
    
    try:
        resp = requests.post(
            "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
            headers=headers,
            data={"scope": "GIGACHAT_API_PERS"},
            timeout=30,
            verify=False
        )
        print(f"   Статус: {resp.status_code}")
        if resp.status_code == 200:
            print(f"   ✅ GigaChat работает!")
            token = resp.json().get("access_token")
            print(f"   Токен: {token[:30]}...")
        elif resp.status_code == 400:
            print(f"   ❌ 400: Неверный формат ключа или scope")
            print(f"   Ответ: {resp.text[:200]}")
        elif resp.status_code == 401:
            print(f"   ❌ 401: Неверный ключ")
        else:
            print(f"   ⚠️ Ответ: {resp.text[:200]}")
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
else:
    print(f"   ❌ Ключ не найден в .env")

print("\n" + "=" * 60)