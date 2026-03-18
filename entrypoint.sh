#!/bin/sh
set -e

# Создаём схему и тестовую запись (если база пустая).
python -m src.init_db

# Запускаем бота.
exec python -m src.bot

