FROM python:3.12-slim

WORKDIR /app

# Системные зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код проекта
COPY . .

# Переменные окружения (передаются при запуске)
ENV YANDEX_API_KEY=""
ENV YANDEX_FOLDER_ID=""
ENV GIGACHAT_AUTH_KEY=""
ENV GIGACHAT_CLIENT_ID=""
ENV GIGACHAT_CLIENT_SECRET=""

# Port для Streamlit
EXPOSE 8501

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Запуск
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0", "--server.headless", "true"]