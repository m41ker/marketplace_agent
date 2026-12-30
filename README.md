# 🛒 AI Agent для маркетплейсов

AI-агент для генерации SEO-оптимизированных карточек товаров для **Wildberries** и **Ozon** с использованием YandexGPT и GigaChat.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Pydantic](https://img.shields.io/badge/Pydantic-2.14-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30-red)
![Docker](https://img.shields.io/badge/Docker-ready-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 🎯 Проблема и решение

Продавцы на маркетплейсах тратят часы на написание карточек: нужно уложиться в лимиты символов, вписать ключевые слова, заполнить характеристики и адаптировать текст под требования каждой площадки.

**Этот агент решает задачу за 15 секунд:** принимает название, категорию и характеристики товара — на выходе отдаёт готовую SEO-карточку для WB или Ozon с названием, описанием, ключевыми словами и атрибутами.

## ✨ Возможности

- ✅ Генерация карточек для **Wildberries** и **Ozon** с учётом лимитов платформ
- ✅ Поддержка **YandexGPT** и **GigaChat** с автоматическим fallback при ошибке
- ✅ Retry-логика (3 попытки) для устойчивости к сбоям API
- ✅ SEO-оптимизированные названия, описания и ключевые слова
- ✅ Автозаполнение и очистка характеристик (убирает `None`, плейсхолдеры `[указать ...]`)
- ✅ Жёсткая валидация через **Pydantic** (лимиты, типы, значения)
- ✅ Умная нормализация: обрезка длинного / автодополнение короткого названия
- ✅ Веб-интерфейс на **Streamlit** с примерами и JSON-экспортом
- ✅ **Docker** + Docker Compose для production-деплоя
- ✅ Мульти-тест на разных категориях (электроника, обувь, книги)
- ✅ Оценка качества через **RAGAS** (faithfulness, answer_relevancy)

## 🏗 Архитектура

```
marketplace_agent/
├── agent.py              # Оркестратор: анализ → генерация → нормализация → валидация
├── generator.py          # Генераторы YandexGPT и GigaChat + очистка JSON/плейсхолдеров
├── analyzer.py           # Анализ конкурентов через API WB (с graceful fallback)
├── models.py             # Pydantic-модели (MarketplaceCard) с валидаторами лимитов
├── config.py             # Конфигурация платформ и загрузка ключей из .env
├── app.py                # Streamlit веб-интерфейс
├── test_products.py      # Мульти-тест: 3 товара × 2 платформы
├── test_ragas.py         # Оценка качества через RAGAS
├── test_keys.py          # Диагностика API-ключей
├── requirements.txt      # Python-зависимости
├── Dockerfile            # Образ контейнера
├── docker-compose.yml    # Оркестрация контейнера
├── .env                  # API-ключи (НЕ в git, НЕ в образ)
├── .gitignore
└── .dockerignore
```

### Пайплайн обработки

```
Ввод товара
   │
   ▼
[Analyzer]  ── парсит конкурентов WB (или использует примеры при 403)
   │
   ▼
[Generator] ── формирует промпт под платформу → запрос к LLM (retry ×3)
   │
   ▼
[Parser]    ── извлекает JSON из ответа (5 уровней очистки от markdown)
   │
   ▼
[Cleaner]   ── убирает плейсхолдеры, None, мусор из keywords/attributes
   │
   ▼
[Normalizer]── обрезает длинное / дополняет короткое название и описание
   │
   ▼
[Validator] ── Pydantic проверяет лимиты и типы
   │
   ▼
Готовая карточка + JSON-экспорт
```

## 🚀 Быстрый старт

### 1. Клонирование

```bash
git clone https://github.com/m41ker/marketplace_agent.git
cd marketplace_agent
```

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Настройка ключей

Создайте файл `.env` в корне проекта:

```env
YANDEX_API_KEY=ваш_ключ_yandexgpt
YANDEX_FOLDER_ID=ваш_folder_id
GIGACHAT_AUTH_KEY=ваш_ключ_gigachat
```

> ⚠️ `.env` не попадает в Git и в Docker-образ (см. `.gitignore` / `.dockerignore`).

**Где взять ключи:**
- **YandexGPT:** https://cloud.yandex.ru/services/foundation-models
- **GigaChat:** https://developers.sber.ru/docs/ru/gigachat/quickstart

### 4. CLI

```bash
python agent.py wb yandexgpt      # Wildberries + YandexGPT
python agent.py ozon yandexgpt    # Ozon + YandexGPT
python agent.py wb gigachat       # GigaChat (с fallback на YandexGPT)
```

### 5. Веб-интерфейс

```bash
streamlit run app.py
# → http://localhost:8501
```

### 6. Docker

```bash
docker build -t marketplace-agent .
docker-compose up -d
# → http://localhost:8501
docker-compose down
```

## 📊 Пример результата

**Wildberries — наушники Sony WH-1000XM5:**

```json
{
  "platform": "wb",
  "title": "Наушники Sony WH-1000XM5 беспроводные с активным",
  "description": "🔊🔩💪 Наушники Sony WH-1000XM5 — это то, что вам нужно для полного погружения в музыку! ...",
  "keywords": ["наушники", "sony", "wh-1000xm5", "беспроводные", "шумоподавление", "bluetooth 5.2"],
  "attributes": {
    "Тип": "Беспроводные",
    "Шумоподавление": "Активное (ANC)",
    "Время работы": "30 часов",
    "Bluetooth": "5.2",
    "Вес": "250 г"
  },
  "model_used": "yandexgpt"
}
```

Название: 48/60 символов ✅ · Описание: 906/1500 ✅ · Ключи: 10 ✅ · Атрибуты: 8 ✅

## 🧪 Тестирование

```bash
python test_products.py   # 3 товара × 2 платформы = 6 карточек
python test_ragas.py      # Оценка качества через RAGAS
python test_keys.py       # Диагностика API-ключей
```

## 📈 Оценка качества (RAGAS)

Проект интегрирован с **RAGAS** для автоматической оценки качества генерации:

```bash
python test_ragas.py
```

**Текущие метрики (Ollama llama3.2:3b):**
- Faithfulness: 0.389
- Answer Relevancy: 0.593
- Средняя: 0.491

**Почему метрики ниже идеала:**
1. RAGAS создан для RAG-систем, а не для генерации карточек
2. Локальная модель-оценщик (llama3.2:3b) слабее облачных аналогов
3. Ground truth короткий — модель добавляет релевантные детали (эмодзи, структура), которые оценщик считает "галлюцинациями"

**Планируется:**
- Переход на YandexGPT/GigaChat как оценщик (требует InstructorLLM в RAGAS 0.4.x)
- Адаптация метрик под задачу генерации карточек
- Добавление кастомных метрик (SEO-оптимизация, соответствие лимитам)

## 🔧 Технологии

| Компонент | Технология |
|---|---|
| Язык | Python 3.12 |
| Валидация | Pydantic 2.14 |
| LLM | YandexGPT Lite, GigaChat |
| Интерфейс | Streamlit 1.30 |
| Контейнеризация | Docker + Docker Compose |
| HTTP | requests |
| Конфигурация | python-dotenv |
| Оценка качества | RAGAS 0.1.22 |

## 🛡 Безопасность

- API-ключи только в `.env` (никогда в коде)
- `.env` в `.gitignore` и `.dockerignore`
- В Docker ключи монтируются через volume `:ro` (read-only)
- `verify=False` только для sandbox-сервера Сбера (GigaChat)

## 📈 Roadmap

- [ ] Официальные API WB и Ozon (кабинет продавца)
- [ ] Переход на RAGAS 0.4.x с YandexGPT через InstructorLLM
- [ ] Кастомные метрики качества (SEO-оптимизация, соответствие лимитам)
- [ ] История генераций в SQLite
- [ ] Пакетный импорт из CSV
- [ ] Telegram-бот
- [ ] Поддержка Яндекс Маркет и MegaMarket
- [ ] A/B-тестирование карточек

## 👤 Автор

**Игнатов Михаил**
- GitHub: https://github.com/m41ker
- Email: ai-mikhail.pro@yandex.ru
- Telegram @i_mikhail1

## 📄 Лицензия

MIT License