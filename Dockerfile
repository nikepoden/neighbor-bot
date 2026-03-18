FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Запускаем инициализацию БД и бота при старте контейнера.
# Важно: запускаем напрямую (без entrypoint.sh), чтобы избежать проблем с переводами строк.
ENTRYPOINT ["sh", "-c", "python -m src.init_db; exec python -m src.bot"]

