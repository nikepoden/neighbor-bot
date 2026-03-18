#!/bin/sh
set -e

# Создаём схему и тестовую запись (если база пустая).
python init_db.py

# Запускаем бота.
exec python bot.py

