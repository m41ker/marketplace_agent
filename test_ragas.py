"""RAGAS-оценка качества карточек агента через локальную Ollama."""

import json
import warnings
from datasets import Dataset
from ragas import evaluate
from ragas.run_config import RunConfig
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
)
from langchain_ollama import ChatOllama, OllamaEmbeddings

from agent import MarketplaceAgent
from config import PLATFORMS

warnings.filterwarnings("ignore")


def setup_ollama():
    print("🔧 Настройка Ollama...")
    
    llm = ChatOllama(
        model="llama3.2:3b",
        base_url="http://localhost:11434",
        temperature=0.0,
    )
    
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text",
        base_url="http://localhost:11434",
    )
    
    print("   ✅ LLM: llama3.2:3b")
    print("   ✅ Embeddings: nomic-embed-text")
    
    return llm, embeddings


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
        "ground_truth": "Sony WH-1000XM5 — флагманские беспроводные наушники с активным шумоподавлением ANC. Время работы до 30 часов. Bluetooth 5.2. Вес 250 г. Поддержка кодеков LDAC, AAC, SBC. Сенсорное управление. Мультипоинт подключение.",
        "question": "Какие характеристики у наушников Sony WH-1000XM5?"
    },
    {
        "name": "Перфоратор Bosch GBH 2-26",
        "category": "Электроинструменты",
        "attributes": {
            "Мощность": "800 Вт",
            "Вес": "2.7 кг",
            "Тип патрона": "SDS-plus"
        },
        "ground_truth": "Bosch GBH 2-26 — профессиональный перфоратор с патроном SDS-plus. Мощность 800 Вт, вес 2.7 кг. Максимальный диаметр сверления бетона 26 мм. Энергия удара 2.6 Дж. Три режима: сверление, сверление с ударом, долбление.",
        "question": "Какая мощность у перфоратора Bosch GBH 2-26?"
    },
    {
        "name": "Кроссовки Nike Air Max 90",
        "category": "Обувь",
        "attributes": {
            "Бренд": "Nike",
            "Модель": "Air Max 90",
            "Материал верха": "Текстиль + кожа",
            "Подошва": "Резина",
            "Сезон": "Демисезон"
        },
        "ground_truth": "Nike Air Max 90 — культовые кроссовки с воздушной подушкой Air Max. Верх из текстиля и кожи, резиновая подошва. Демисезонная модель для повседневной носки и спорта. Классический дизайн 1990 года.",
        "question": "Из каких материалов сделаны кроссовки Nike Air Max 90?"
    }
]


def generate_test_dataset():
    print("\n🧪 Генерация тестового датасета...")
    
    agent = MarketplaceAgent(model="yandexgpt")
    
    questions = []
    answers = []
    contexts = []
    ground_truths = []
    
    for product in TEST_PRODUCTS:
        for platform in ["wb", "ozon"]:
            print(f"  📦 {product['name']} → {PLATFORMS[platform]['name']}")
            
            examples = [
                {"title": f"Пример: {product['name']}", "description": f"Товар из категории {product['category']}."}
            ]
            
            card = agent.create_card(
                platform=platform,
                product_name=product["name"],
                category=product["category"],
                attributes=product["attributes"],
                manual_examples=examples,
                search_query=product["name"].lower()
            )
            
            if card:
                question = product["question"]
                answer = card.description
                context = [
                    f"Характеристики: {json.dumps(product['attributes'], ensure_ascii=False)}",
                    product["ground_truth"]
                ]
                
                questions.append(question)
                answers.append(answer)
                contexts.append(context)
                ground_truths.append(product["ground_truth"])
            else:
                print(f"  ⚠️ Карточка не создана для {product['name']} ({platform})")
    
    dataset = Dataset.from_dict({
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths
    })
    
    print(f"  ✅ Датасет готов: {len(dataset)} карточек")
    return dataset


def run_evaluation(dataset: Dataset, llm, embeddings):
    print("\n📊 Запуск RAGAS-оценки...")
    print(f"   Размер датасета: {len(dataset)} карточек")
    print(f"   Метрики: faithfulness, answer_relevancy")
    print(f"   RunConfig: max_workers=1, timeout=180 сек, max_retries=2")
    print(f"   Это займёт 10-15 минут...\n")
    
    run_config = RunConfig(
        max_workers=1,
        timeout=180,
        max_retries=2,
    )
    
    result = evaluate(
        dataset=dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
        ],
        llm=llm,
        embeddings=embeddings,
        run_config=run_config,
        raise_exceptions=False,
    )
    
    return result


def print_report(result):
    print("\n" + "=" * 70)
    print("📈 RAGAS-ОТЧЁТ ПО КАЧЕСТВУ КАРТОЧЕК (Ollama llama3.2:3b)")
    print("=" * 70)
    
    print(f"\n{'Метрика':<25} {'Значение':<12} {'Статус'}")
    print("-" * 70)
    
    results_dict = {}
    
    for metric_name in ["faithfulness", "answer_relevancy"]:
        value = result.get(metric_name)
        
        if value is None:
            print(f"{metric_name:<25} {'N/A':<12} ⚠️ Нет данных")
            continue
        
        # RAGAS 0.1.22 возвращает float (агрегированное значение)
        if isinstance(value, (int, float)):
            score = float(value)
            results_dict[metric_name] = score
        elif isinstance(value, (list, tuple)):
            scores = [s for s in value if s is not None]
            if not scores:
                print(f"{metric_name:<25} {'N/A':<12} ⚠️ Нет данных")
                continue
            score = sum(scores) / len(scores)
            results_dict[metric_name] = score
        else:
            try:
                score = float(value)
                results_dict[metric_name] = score
            except:
                print(f"{metric_name:<25} {'N/A':<12} ⚠️ Неизвестный формат")
                continue
        
        if score >= 0.8:
            status = "✅ Отлично"
        elif score >= 0.6:
            status = "⚠️ Хорошо"
        else:
            status = "❌ Нужно улучшить"
        
        print(f"{metric_name:<25} {score:<12.3f} {status}")
    
    print("\n" + "=" * 70)
    print("📝 Расшифровка метрик:")
    print("  • faithfulness       — отсутствие галлюцинаций (1.0 = нет выдумки)")
    print("  • answer_relevancy   — релевантность ответа вопросу (1.0 = точно в тему)")
    print("=" * 70)
    
    with open("ragas_results.json", "w", encoding="utf-8") as f:
        json.dump(results_dict, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Результаты сохранены в ragas_results.json")
    
    if results_dict:
        avg_score = sum(results_dict.values()) / len(results_dict)
        print(f"\n🏆 Средняя оценка качества: {avg_score:.3f}")
        if avg_score >= 0.8:
            print("   ✅ Проект готов к демонстрации!")
        elif avg_score >= 0.6:
            print("   ⚠️ Хороший результат")
        else:
            print("   ⚠️ Метрики занижены из-за слабой модели-оценщика (llama3.2:3b)")
            print("   💡 Для production рекомендуется использовать YandexGPT/GigaChat как оценщик")


if __name__ == "__main__":
    try:
        import requests
        resp = requests.get("http://localhost:11434/api/tags", timeout=5)
        if resp.status_code != 200:
            print("❌ Ollama не запущена. Запусти: ollama serve")
            exit(1)
    except:
        print("❌ Ollama не запущена. Запусти: ollama serve")
        exit(1)
    
    llm, embeddings = setup_ollama()
    dataset = generate_test_dataset()
    result = run_evaluation(dataset, llm, embeddings)
    print_report(result)