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

    async def upsert_pending_registration(
        self,
        *,
        telegram_id: int,
        fio: Optional[str] = None,
        fio_normalized: Optional[str] = None,
        phone: Optional[str] = None,
        car_number: Optional[str] = None,
        apartment: Optional[str] = None,
        floor: Optional[str] = None,
        entrance: Optional[str] = None,
    ) -> None:
        """Сохраняет/обновляет заявку на регистрацию нового пользователя."""
        def empty_to_none(value: Optional[str]) -> Optional[str]:
            if value is None:
                return None
            v = value.strip()
            return v if v else None

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO pending_registrations
                    (telegram_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    fio=excluded.fio,
                    fio_normalized=excluded.fio_normalized,
                    phone=excluded.phone,
                    car_number=excluded.car_number,
                    apartment=excluded.apartment,
                    floor=excluded.floor,
                    entrance=excluded.entrance,
                    created_at=CURRENT_TIMESTAMP;
                """,
                (
                    telegram_id,
                    empty_to_none(fio),
                    fio_normalized,
                    empty_to_none(phone),
                    empty_to_none(car_number),
                    empty_to_none(apartment),
                    empty_to_none(floor),
                    empty_to_none(entrance),
                ),
            )
            await db.commit()

    async def approve_pending_registration(self, telegram_id: int) -> bool:
        """Одобряет заявку: добавляет пользователя в `allowed_users`, переносит данные в `neighbors` и удаляет из `pending_registrations`."""
        # Вводим транзакционную логику для консистентности.
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("BEGIN;")
            
            # Получаем данные из pending_registrations
            async with db.execute(
                "SELECT fio, fio_normalized, phone, car_number, apartment, floor, entrance FROM pending_registrations WHERE telegram_id = ?;",
                (telegram_id,),
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    await db.rollback()
                    return False
                
                fio, fio_normalized, phone, car_number, apartment, floor, entrance = row

            # Добавляем пользователя в основной список allowed_users
            await db.execute(
                """
                INSERT OR IGNORE INTO allowed_users (telegram_id)
                VALUES (?);
                """,
                (telegram_id,),
            )

            # Получаем user_id
            async with db.execute(
                "SELECT id FROM allowed_users WHERE telegram_id = ?;",
                (telegram_id,),
            ) as cursor:
                user_row = await cursor.fetchone()
                if not user_row:
                    await db.rollback()
                    return False
                user_id = user_row[0]

            # Переносим данные в таблицу neighbors с user_id
            await db.execute(
                """
                INSERT INTO neighbors (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )

            # Удаляем заявку; по факту существования заявки возвращаем True/False.
            del_cur = await db.execute(
                "DELETE FROM pending_registrations WHERE telegram_id = ?;",
                (telegram_id,),
            )
            await db.commit()

            return (del_cur.rowcount or 0) > 0

    async def delete_pending_registration(self, telegram_id: int) -> bool:
        """Удаляет заявку из `pending_registrations`. Возвращает True, если что-то удалено."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM pending_registrations WHERE telegram_id = ?;",
                (telegram_id,),
            )
            await db.commit()
            # cursor.rowcount может быть None для некоторых реализаций, поэтому перестрахуемся.
            return (cursor.rowcount or 0) > 0
        
    async def list_pending_registrations(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Возвращает список ожидающих регистрации заявок (для админа)."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT
                    telegram_id, fio, phone, car_number, apartment, floor, entrance, created_at
                FROM pending_registrations
                ORDER BY created_at DESC
                LIMIT ?;
                """,
                (limit,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def get_next_pending_registration(self) -> Optional[Dict[str, Any]]:
        """Возвращает первую по очереди заявку (самую старую), или `None`, если заявок нет."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT
                    telegram_id, fio, phone, car_number, apartment, floor, entrance, created_at
                FROM pending_registrations
                ORDER BY created_at ASC
                LIMIT 1;
                """
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row is not None else None

    