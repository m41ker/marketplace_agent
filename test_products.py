"""Тест агента на разных товарах и платформах."""

from agent import MarketplaceAgent, print_card_report


# Тестовые товары
TEST_PRODUCTS = [
    {
        "name": "Наушники Sony WH-1000XM5",
        "category": "Электроника",
        "attributes": {
            "Тип": "Беспроводные наушники",
            "Шумоподавление": "Активное (ANC)",
            "Время работы": "30 часов",
            "Bluetooth": "5.2",
            "Вес": "250 г"
        },
        "search_query": "sony wh-1000xm5 наушники"
    },
    {
        "name": "Кроссовки Nike Air Max 90",
        "category": "Обувь",
        "attributes": {
            "Бренд": "Nike",
            "Модель": "Air Max 90",
            "Материал верха": "Текстиль + кожа",
            "Подошва": "Резина",
            "Сезон": "Демисезон",
            "Пол": "Мужские"
        },
        "search_query": "nike air max 90 кроссовки"
    },
    {
        "name": "Книга 'Атомные привычки' Джеймс Клир",
        "category": "Книги",
        "attributes": {
            "Автор": "Джеймс Клир",
            "Жанр": "Саморазвитие",
            "Язык": "Русский",
            "Количество страниц": "304",
            "Издательство": "Питер",
            "Год": "2021",
            "Формат": "Твёрдая обложка"
        },
        "search_query": "атомные привычки джеймс клир"
    }
]

PLATFORMS = ["wb", "ozon"]


def run_tests():
    """Прогоняет все тесты и выводит сводку."""
    print("=" * 70)
    print("🧪 МУЛЬТИ-ТЕСТ АГЕНТА: 3 товара × 2 платформы = 6 карточек")
    print("=" * 70)
    
    results = []
    
    for product in TEST_PRODUCTS:
        for platform in PLATFORMS:
            print(f"\n{'─' * 70}")
            print(f"📦 ТОВАР: {product['name']}")
            print(f"🎯 ПЛАТФОРМА: {platform.upper()}")
            print(f"{'─' * 70}")
            
            agent = MarketplaceAgent(model="yandexgpt")
            
            examples = [
                {
                    "title": f"Пример: {product['name']} качественный",
                    "description": f"Хороший товар из категории {product['category']}."
                }
            ]
            
            card = agent.create_card(
                platform=platform,
                product_name=product["name"],
                category=product["category"],
                attributes=product["attributes"],
                manual_examples=examples,
                search_query=product["search_query"]
            )
            
            if card:
                print_card_report(card)
                results.append({
                    "product": product["name"],
                    "platform": platform,
                    "title_len": len(card.title),
                    "desc_len": len(card.description),
                    "keywords": len(card.keywords),
                    "attributes": len(card.attributes),
                    "status": "✅"
                })
            else:
                print(f"❌ Карточка не создана")
                results.append({
                    "product": product["name"],
                    "platform": platform,
                    "title_len": 0,
                    "desc_len": 0,
                    "keywords": 0,
                    "attributes": 0,
                    "status": "❌"
                })
    
    # Сводная таблица
    print("\n" + "=" * 70)
    print("📊 СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ")
    print("=" * 70)
    print(f"{'Товар':<30} {'Платформа':<10} {'Название':<10} {'Описание':<10} {'Ключи':<8} {'Атрибуты':<10} {'Статус'}")
    print("-" * 70)
    
    for r in results:
        short_name = r["product"][:28] + ".." if len(r["product"]) > 30 else r["product"]
        print(f"{short_name:<30} {r['platform'].upper():<10} {r['title_len']:<10} {r['desc_len']:<10} {r['keywords']:<8} {r['attributes']:<10} {r['status']}")
    
    # Итог
    success = sum(1 for r in results if r["status"] == "✅")
    total = len(results)
    print(f"\n🏆 Итог: {success}/{total} карточек создано успешно")
    
    if success == total:
        print("✅ Агент универсален — работает на разных категориях товаров!")
    else:
        print("⚠️ Есть проблемы — нужно доработать промпты")


if __name__ == "__main__":
    run_tests()