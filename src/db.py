import re
from typing import Any, Dict, List, Optional

import aiosqlite

class Database:
    """Асинхронный слой доступа к SQLite для бота."""

    def __init__(self, db_path: str) -> None:
        """Инициализирует объект базы данных."""
        self.db_path = db_path

    async def ensure_schema(self) -> None:
        """Создаёт таблицы, если они ещё не существуют."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS neighbors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fio TEXT NOT NULL,
                    fio_normalized TEXT NOT NULL,
                    phone TEXT,
                    car_number TEXT NOT NULL,
                    apartment TEXT NOT NULL,
                    floor TEXT,
                    entrance TEXT
                );
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS allowed_users (
                    telegram_id INTEGER PRIMARY KEY
                );
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS pending_registrations (
                    telegram_id INTEGER PRIMARY KEY,
                    fio TEXT,
                    fio_normalized TEXT,
                    phone TEXT,
                    car_number TEXT,
                    apartment TEXT,
                    floor TEXT,
                    entrance TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            await db.commit()
