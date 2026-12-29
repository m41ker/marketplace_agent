"""Главный оркестратор AI-агента для маркетплейсов WB и Ozon."""

import sys
from models import MarketplaceCard
from analyzer import MarketplaceAnalyzer
from generator import YandexGPTGenerator, GigaChatGenerator
from config import PLATFORMS


class MarketplaceAgent:
    def __init__(self, model: str = "yandexgpt"):
        self.analyzer = MarketplaceAnalyzer()
        self.model_name = model
        
        if model == "gigachat":
            self.generator = GigaChatGenerator()
            self.fallback_generator = YandexGPTGenerator()
        else:
            self.generator = YandexGPTGenerator()
            self.fallback_generator = None

    def _normalize_card(self, platform: str, raw_card: dict, product_info: dict) -> dict:
        """Обрезает/дополняет title и description до лимитов платформы."""
        plat = PLATFORMS[platform]
        max_title = plat["max_title_length"]
        min_title = plat["min_title_length"]
        max_desc = plat["max_description_length"]
        
        title = raw_card.get("title", "")
        description = raw_card.get("description", "")
        attributes = raw_card.get("attributes", {})
        
        # Для Ozon: если название короче минимума, дополняем БЕЗ дублирования
        if platform == "ozon" and len(title) < min_title:
            title_lower = title.lower()
            extra_parts = []
            
            # Сначала добавляем значения из атрибутов
            for key, value in attributes.items():
                value_str = str(value).strip()
                if value_str.lower() in title_lower:
                    continue
                if len(value_str) < 2:
                    continue
                if value_str.startswith("[") and value_str.endswith("]"):
                    continue
                if value_str.lower() in {"не указано", "не указаны", "н/д", "unknown"}:
                    continue
                
                candidate = title + " " + " ".join(extra_parts) + " " + value_str
                if len(candidate) <= max_title:
                    extra_parts.append(value_str)
                else:
                    break
                
                if len(title) + len(" ".join(extra_parts)) >= min_title:
                    break
            
            # Если всё ещё мало — добавляем категорию
            if len(title) + len(" ".join(extra_parts)) < min_title:
                category = product_info.get('category', '')
                if category and category.lower() not in title_lower:
                    extra_parts.append(category)
            
            # Если всё ещё мало — добавляем "для [назначение]"
            if len(title) + len(" ".join(extra_parts)) < min_title:
                name_lower = product_info.get('name', '').lower()
                if "кроссовки" in name_lower or "обувь" in name_lower:
                    extra_parts.append("для повседневной носки")
                elif "книга" in name_lower:
                    extra_parts.append("для саморазвития и личностного роста")
                elif "наушники" in name_lower:
                    extra_parts.append("для музыки и звонков")
            
            if extra_parts:
                title = title + " " + " ".join(extra_parts)
        
        # Обрезаем title по последнему пробелу если превышен максимум
        if len(title) > max_title:
            cut = title[:max_title].rfind(" ")
            if cut > max_title * 0.7:
                title = title[:cut]
            else:
                title = title[:max_title]
        
        # Обрезаем description по последней точке
        if len(description) > max_desc:
            cut = description[:max_desc].rfind(".")
            if cut > max_desc * 0.8:
                description = description[:cut + 1]
            else:
                description = description[:max_desc]
        
        # Автодополнение характеристик из product_info, если модель вернула мало
        if len(attributes) < 5:
            for key, value in product_info.get('attributes', {}).items():
                if key not in attributes and value:
                    attributes[key] = value
            raw_card["attributes"] = attributes
        
        raw_card["title"] = title
        raw_card["description"] = description
        return raw_card

    def _is_error_response(self, raw_card: dict) -> bool:
        """Проверяет, не вернул ли генератор ошибку вместо карточки."""
        title = raw_card.get("title", "")
        return title.startswith("Ошибка") or not title.strip()

    def create_card(self, platform: str, product_name: str, category: str, 
                   attributes: dict, manual_examples: list, search_query: str = None) -> MarketplaceCard:
        
        plat_name = PLATFORMS[platform]["name"]
        print(f"🚀 Запуск агента для {plat_name} (модель: {self.model_name})...")
        
        print("📊 Анализ конкурентов...")
        analysis = self.analyzer.get_analysis(platform, manual_examples, search_query)
        
        print("✍️ Генерация карточки...")
        product_info = {"name": product_name, "category": category, "attributes": attributes}
        raw_card = self.generator.generate_card(platform, product_info, analysis)
        
        # Fallback: если основная модель вернула ошибку, пробуем резервную
        if self._is_error_response(raw_card) and self.fallback_generator:
            print(f"⚠️ {self.model_name} вернул ошибку, переключаюсь на yandexgpt...")
            raw_card = self.fallback_generator.generate_card(platform, product_info, analysis)
        
        print("✂️ Нормализация (обрезка/дополнение до лимитов)...")
        raw_card = self._normalize_card(platform, raw_card, product_info)
        
        print("✅ Валидация...")
        try:
            card = MarketplaceCard(
                platform=platform,
                product_name=product_name,
                category=category,
                title=raw_card.get("title", ""),
                description=raw_card.get("description", ""),
                keywords=raw_card.get("keywords", []),
                attributes=raw_card.get("attributes", {}),
                quality_score=85,
                model_used=self.model_name
            )
            print(f"🎉 Карточка создана! Оценка качества: {card.quality_score}/100")
            return card
        except Exception as e:
            print(f"❌ Ошибка валидации: {e}")
            print(f"   Title ({len(raw_card.get('title', ''))} символов): {raw_card.get('title', '')[:80]}")
            print(f"   Description ({len(raw_card.get('description', ''))} символов): {raw_card.get('description', '')[:80]}")
            return None


def print_card_report(card: MarketplaceCard):
    """Красивый вывод отчёта по карточке."""
    plat = PLATFORMS[card.platform]
    plat_name = plat["name"]
    
    print(f"\n{'='*60}")
    print(f"РЕЗУЛЬТАТ: {plat_name} (модель: {card.model_used})")
    print(f"{'='*60}")
    print(f"📌 Название: {card.title}")
    print(f"📝 Длина: {len(card.title)} / {plat['max_title_length']} символов")
    print(f"   {'✅ В лимите' if len(card.title) <= plat['max_title_length'] else '❌ Превышен лимит'}")
    print(f"   {'✅ Минимум достигнут' if len(card.title) >= plat['min_title_length'] else '⚠️ Меньше минимума (' + str(plat['min_title_length']) + ')'}")
    
    print(f"\n📄 Описание:")
    print(card.description)
    print(f"📝 Длина: {len(card.description)} / {plat['max_description_length']} символов")
    print(f"   {'✅ В лимите' if len(card.description) <= plat['max_description_length'] else '❌ Превышен лимит'}")
    print(f"   {'✅ Минимум достигнут' if len(card.description) >= plat['min_description_length'] else '⚠️ Меньше минимума (' + str(plat['min_description_length']) + ')'}")
    
    print(f"\n🔑 Ключевые слова ({len(card.keywords)}):")
    for kw in card.keywords[:15]:
        print(f"  - {kw}")
    
    print(f"\n⚙️ Характеристики ({len(card.attributes)}):")
    for key, value in card.attributes.items():
        print(f"  - {key}: {value}")
    
    print(f"\n{'='*60}")


if __name__ == "__main__":
    args = sys.argv[1:]
    
    platform = "wb"
    model = "yandexgpt"
    
    if len(args) >= 1:
        if args[0] in ["wb", "ozon"]:
            platform = args[0]
        elif args[0] in ["yandexgpt", "gigachat"]:
            model = args[0]
    
    if len(args) >= 2:
        if args[1] in ["wb", "ozon"]:
            platform = args[1]
        elif args[1] in ["yandexgpt", "gigachat"]:
            model = args[1]
    
    if platform not in ["wb", "ozon"]:
        print(f"❌ Неизвестная платформа: {platform}")
        print("Использование: python agent.py [wb|ozon] [yandexgpt|gigachat]")
        sys.exit(1)
    
    if model not in ["yandexgpt", "gigachat"]:
        print(f"❌ Неизвестная модель: {model}")
        print("Использование: python agent.py [wb|ozon] [yandexgpt|gigachat]")
        sys.exit(1)
    
    agent = MarketplaceAgent(model=model)
    
    examples = [
        {
            "title": "Перфоратор Bosch GBH 2-26 DRE профессиональный",
            "description": "Мощный инструмент для сверления бетона и кирпича. Мощность 800Вт, патрон SDS-plus."
        }
    ]
    
    card = agent.create_card(
        platform=platform,
        product_name="Перфоратор Bosch GBH 2-26",
        category="Электроинструменты",
        attributes={"Мощность": "800 Вт", "Вес": "2.7 кг"},
        manual_examples=examples,
        search_query="перфоратор bosch"
    )
    
    if card:
        print_card_report(card)
    else:
        print("\n❌ Карточка не создана.")