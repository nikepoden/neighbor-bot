"""Database layer for registration operations."""
import re
from typing import Any, Dict, List, Optional

import aiosqlite

from ..common.logger import logger

class RegistrationDB:
    """Асинхронный слой доступа к SQLite для регистрации."""

    def __init__(self, db_path: str) -> None:
        """Инициализирует объект базы данных."""
        self.db_path = db_path

    async def check_can_register(self, telegram_id: int) -> str:
        """Проверяет, можно ли зарегистрировать пользователя.
        
        Returns:
            Пустая строка если OK, текст ошибки если нет.
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, не заблокирован ли пользователь
            async with db.execute(
                "SELECT 1 FROM blocked_users WHERE telegram_id = ? LIMIT 1;",
                (telegram_id,),
            ) as cursor:
                if await cursor.fetchone():
                    return "Вы заблокированы и не можете зарегистрироваться."
            
            # Проверяем, не зарегистрирован ли уже пользователь
            async with db.execute(
                "SELECT 1 FROM allowed_users WHERE telegram_id = ? LIMIT 1;",
                (telegram_id,),
            ) as cursor:
                if await cursor.fetchone():
                    return "Вы уже зарегистрированы и имеете доступ."
            
            return ""

    async def add_user_to_allowed(self, telegram_id: int) -> bool:
        """Добавляет пользователя в таблицу allowed_users.
        
        Returns:
            True если успешно, False если ошибка.
        """
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute(
                    "INSERT OR IGNORE INTO allowed_users (telegram_id) VALUES (?);",
                    (telegram_id,),
                )
                await db.commit()
                return True
            except Exception as e:
                logger.error(f"Ошибка при добавлении пользователя {telegram_id} в allowed_users: {e}")
                return False


