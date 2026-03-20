"""Database layer for registration operations."""
import re
from typing import Any, Dict, List, Optional

import aiosqlite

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
