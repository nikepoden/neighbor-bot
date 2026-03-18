"""
Небольшой wrapper для локального запуска.

Скрипт создает таблицы в SQLite и добавляет тестовую строку.
"""

import asyncio

from src.init_db import main


if __name__ == "__main__":
    asyncio.run(main())

