import re
from typing import Any, Dict, List, Optional

import aiosqlite


def normalize_car_input(value: str) -> str:
    """Нормализует номер машины для поиска: убирает пробелы/все пробельные символы и приводит к нижнему регистру."""
    # Удаляем все пробельные символы (пробелы, табы, переносы строк) и приводим к lower.
    compact = re.sub(r"\s+", "", value or "")
    return compact.strip().lower()


def normalize_apartment_input(value: str) -> str:
    """Нормализует номер квартиры для поиска: trim и приведение к нижнему регистру."""
    return (value or "").strip().lower()


def _car_number_sql_normalized_expr(column_name: str = "car_number") -> str:
    """Формирует SQL-выражение для нормализации stored-номера авто (lower + удаление пробелов/переводов)."""
    # SQLite позволяет вкладывать REPLACE.
    # Нормализация в Python: lower + удаление любых whitespace символов.
    # Здесь убираем минимум самые частые разделители: пробел, таб, LF, CR.
    return (
        "lower("
        f"replace(replace(replace(replace({column_name}, ' ', ''), char(9), ''), "
        "char(10), ''), char(13), '')"
        ")"
    )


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

    async def is_user_allowed(self, telegram_id: int) -> bool:
        """Проверяет, есть ли пользователь в белом списке."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM allowed_users WHERE telegram_id = ? LIMIT 1;",
                (telegram_id,),
            ) as cursor:
                row = await cursor.fetchone()
                return row is not None

    async def add_allowed_user(self, telegram_id: int) -> None:
        """Добавляет пользователя в белый список (если его там ещё нет)."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO allowed_users (telegram_id) VALUES (?);",
                (telegram_id,),
            )
            await db.commit()

    async def add_neighbor_if_empty_test_data(
        self,
        *,
        fio: str,
        phone: str,
        car_number: str,
        apartment: str,
        floor: str,
        entrance: str,
    ) -> bool:
        """Добавляет одну тестовую запись, если в базе ещё нет записей в `neighbors`."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(1) FROM neighbors;") as cursor:
                row = await cursor.fetchone()
                count = int(row[0]) if row else 0

            if count > 0:
                return False

            # Нормализуем ФИО для поиска
            fio_normalized = fio.strip().lower()
            
            await db.execute(
                """
                INSERT INTO neighbors (fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )
            await db.commit()
            return True

    async def upsert_pending_registration(
        self,
        *,
        telegram_id: int,
        fio: Optional[str] = None,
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

        # Нормализуем ФИО для поиска
        fio_normalized = fio.strip().lower() if fio else None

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

    async def find_neighbors_by_car_number(self, car_number_input: str) -> List[Dict[str, Any]]:
        """Ищет жильцов по номеру машины (с учетом регистра/пробелов) и по части номера."""
        normalized = normalize_car_input(car_number_input)
        if not normalized:
            return []

        car_expr = _car_number_sql_normalized_expr("car_number")

        # Чтобы снизить риск “слишком широких” запросов, для partial-search
        # используем только достаточно длинный ввод.
        min_partial_len = 3

        if len(normalized) < min_partial_len:
            sql = f"""
                SELECT id, fio, phone, car_number, apartment, floor, entrance
                FROM neighbors
                WHERE {car_expr} = ?
            """
            params = (normalized,)
        else:
            sql = f"""
                SELECT id, fio, phone, car_number, apartment, floor, entrance
                FROM neighbors
                WHERE {car_expr} = ?
                   OR {car_expr} LIKE '%' || ? || '%'
            """
            params = (normalized, normalized)

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def find_neighbors_by_apartment(self, apartment_input: str) -> List[Dict[str, Any]]:
        """Ищет жильцов по номеру квартиры (с учетом пробелов/регистра)."""
        normalized = normalize_apartment_input(apartment_input)
        if not normalized:
            return []

        sql = """
            SELECT id, fio, phone, car_number, apartment, floor, entrance
            FROM neighbors
            WHERE lower(trim(apartment)) = ?
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, (normalized,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def find_neighbors_by_fio(self, fio_input: str) -> List[Dict[str, Any]]:
        """Ищет жильцов по ФИО (частичное совпадение, регистронезависимо)."""
        if not fio_input:
            return []

        # Нормализуем ввод: удаляем лишние пробелы и приводим к нижнему регистру
        normalized_fio = fio_input.strip().lower()
        
        # Ищем по нормализованному ФИО
        sql = """
            SELECT id, fio, phone, car_number, apartment, floor, entrance
            FROM neighbors
            WHERE instr(fio_normalized, ?) > 0
        """
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, (normalized_fio,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def get_all_neighbors(self) -> List[Dict[str, Any]]:
        """Возвращает всех пользователей из таблицы neighbors для отладки."""
        import logging
        logger = logging.getLogger("neighbor-bot")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT id, fio, fio_normalized, phone, car_number, apartment, floor, entrance FROM neighbors;"
            ) as cursor:
                rows = await cursor.fetchall()
                # Логируем всех пользователей для отладки
                for i, row in enumerate(rows):
                    logger.info(f"DEBUG_USER id={row['id']} fio='{row['fio']}' fio_normalized='{row['fio_normalized']}'")
                return [dict(r) for r in rows]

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

    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Удаляет пользователя из таблицы neighbors по ID. Возвращает True, если что-то удалено."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM neighbors WHERE id = ?;",
                (neighbor_id,),
            )
            await db.commit()
            return (cursor.rowcount or 0) > 0

    async def block_user_by_id(self, neighbor_id: int) -> bool:
        """Блокирует пользователя, добавляя его telegram_id в таблицу blocked_users. Возвращает True, если пользователь найден."""
        # Сначала получаем telegram_id по neighbor_id
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT telegram_id FROM pending_registrations WHERE id = ?;",
                (neighbor_id,),
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    return False
                telegram_id = row[0]

            # Создаем таблицу blocked_users, если её нет
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS blocked_users (
                    telegram_id INTEGER PRIMARY KEY
                );
                """
            )
            
            # Добавляем в blocked_users
            await db.execute(
                "INSERT OR IGNORE INTO blocked_users (telegram_id) VALUES (?);",
                (telegram_id,),
            )
            await db.commit()
            return True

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

            # Переносим данные в таблицу neighbors
            await db.execute(
                """
                INSERT INTO neighbors (fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )

            # Удаляем заявку; по факту существования заявки возвращаем True/False.
            del_cur = await db.execute(
                "DELETE FROM pending_registrations WHERE telegram_id = ?;",
                (telegram_id,),
            )
            await db.commit()

            return (del_cur.rowcount or 0) > 0

