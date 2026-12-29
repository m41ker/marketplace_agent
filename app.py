"""Streamlit веб-интерфейс для AI-агента маркетплейсов."""

import streamlit as st
import json
from agent import MarketplaceAgent
from config import PLATFORMS


st.set_page_config(
    page_title="AI Agent для маркетплейсов",
    page_icon="🛒",
    layout="wide"
)

st.title("🛒 AI-агент для генерации карточек маркетплейсов")
st.markdown("""
**Wildberries** и **Ozon** — генерация SEO-оптимизированных карточек товаров  
с помощью YandexGPT и GigaChat.
""")

# Боковая панель
with st.sidebar:
    st.header("⚙️ Настройки")
    
    platform = st.selectbox(
        "🎯 Платформа",
        options=["wb", "ozon"],
        format_func=lambda x: PLATFORMS[x]["name"]
    )
    
    model = st.selectbox(
        "🤖 Модель",
        options=["yandexgpt", "gigachat"],
        format_func=lambda x: "YandexGPT Lite" if x == "yandexgpt" else "GigaChat"
    )
    
    st.divider()
    st.header("📋 Примеры")
    
    if st.button("🔩 Перфоратор Bosch"):
        st.session_state["product_name"] = "Перфоратор Bosch GBH 2-26"
        st.session_state["category"] = "Электроинструменты"
        st.session_state["attributes_text"] = "Мощность: 800 Вт\nВес: 2.7 кг\nТип патрона: SDS-plus"
    
    if st.button("🎧 Наушники Sony"):
        st.session_state["product_name"] = "Наушники Sony WH-1000XM5"
        st.session_state["category"] = "Электроника"
        st.session_state["attributes_text"] = "Тип: Беспроводные\nШумоподавление: Активное (ANC)\nВремя работы: 30 часов\nBluetooth: 5.2\nВес: 250 г"
    
    if st.button("👟 Кроссовки Nike"):
        st.session_state["product_name"] = "Кроссовки Nike Air Max 90"
        st.session_state["category"] = "Обувь"
        st.session_state["attributes_text"] = "Бренд: Nike\nМодель: Air Max 90\nМатериал верха: Текстиль + кожа\nПодошва: Резина\nСезон: Демисезон\nПол: Мужские"
    
    if st.button("📚 Книга"):
        st.session_state["product_name"] = "Книга 'Атомные привычки' Джеймс Клир"
        st.session_state["category"] = "Книги"
        st.session_state["attributes_text"] = "Автор: Джеймс Клир\nЖанр: Саморазвитие\nЯзык: Русский\nСтраниц: 304\nИздательство: Питер\nГод: 2021"

# Основная форма
st.subheader("📦 Данные товара")

col1, col2 = st.columns(2)

with col1:
    product_name = st.text_input(
        "Название товара",
        value=st.session_state.get("product_name", ""),
        placeholder="Например: Перфоратор Bosch GBH 2-26"
    )
    
    category = st.text_input(
        "Категория",
        value=st.session_state.get("category", ""),
        placeholder="Например: Электроинструменты"
    )

with col2:
    attributes_text = st.text_area(
        "Характеристики (Ключ: Значение, каждая с новой строки)",
        value=st.session_state.get("attributes_text", ""),
        height=150,
        placeholder="Мощность: 800 Вт\nВес: 2.7 кг"
    )

def parse_attributes(text: str) -> dict:
    attributes = {}
    if not text.strip():
        return attributes
    for line in text.strip().split("\n"):
        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()
            if key and value:
                attributes[key] = value
    return attributes

st.divider()

col_gen, col_clear = st.columns([3, 1])

with col_gen:
    generate_btn = st.button("🚀 Сгенерировать карточку", type="primary", use_container_width=True)

with col_clear:
    if st.button("🗑️ Очистить", use_container_width=True):
        st.session_state.pop("product_name", None)
        st.session_state.pop("category", None)
        st.session_state.pop("attributes_text", None)
        st.rerun()

if generate_btn:
    if not product_name or not category:
        st.error("❌ Заполните название товара и категорию")
    else:
        attributes = parse_attributes(attributes_text)
        
        if not attributes:
            st.warning("⚠️ Характеристики не указаны — агент сгенерирует их сам")
        
        with st.spinner(f"🤖 Генерирую карточку для {PLATFORMS[platform]['name']}..."):
            agent = MarketplaceAgent(model=model)
            
            examples = [
                {"title": f"Пример: {product_name}", "description": f"Товар из категории {category}."}
            ]
            
            card = agent.create_card(
                platform=platform,
                product_name=product_name,
                category=category,
                attributes=attributes,
                manual_examples=examples,
                search_query=product_name.lower()
            )
        
        if card:
            st.success(f"✅ Карточка создана! Модель: {card.model_used}")
            
            plat = PLATFORMS[platform]
            
            st.subheader("📌 Название")
            st.text(card.title)
            st.caption(f"Длина: {len(card.title)} / {plat['max_title_length']} символов")
            st.progress(min(len(card.title) / plat['max_title_length'], 1.0))
            
            st.subheader("📄 Описание")
            st.text_area("Описание товара", value=card.description, height=300, disabled=True)
            st.caption(f"Длина: {len(card.description)} / {plat['max_description_length']} символов")
            st.progress(min(len(card.description) / plat['max_description_length'], 1.0))
            
            col_kw, col_attr = st.columns(2)
            
            with col_kw:
                st.subheader(f"🔑 Ключевые слова ({len(card.keywords)})")
                st.text_area("Ключевые слова", value=", ".join(card.keywords), height=150, disabled=True)
            
            with col_attr:
                st.subheader(f"⚙️ Характеристики ({len(card.attributes)})")
                attrs_display = "\n".join([f"{k}: {v}" for k, v in card.attributes.items()])
                st.text_area("Характеристики", value=attrs_display, height=150, disabled=True)
            
            st.divider()
            st.subheader("📦 JSON экспорт")
            json_output = json.dumps({
                "platform": platform,
                "title": card.title,
                "description": card.description,
                "keywords": card.keywords,
                "attributes": card.attributes,
                "model_used": card.model_used
            }, ensure_ascii=False, indent=2)
            
            st.code(json_output, language="json")
            
            st.download_button(
                "💾 Скачать JSON",
                data=json_output,
                file_name=f"card_{platform}_{product_name[:20].replace(' ', '_')}.json",
                mime="application/json"
            )
        else:
            st.error("❌ Не удалось создать карточку. Проверьте настройки API.")

st.divider()
st.markdown("""
**О проекте:** AI-агент для генерации карточек маркетплейсов  
**Стек:** Python, Pydantic, YandexGPT, GigaChat, Streamlit  
**GitHub:** github.com/m41ker  
**Автор:** Игнатов Михаил
""")