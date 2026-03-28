"""Database layer for search operations."""
from typing import Any, Dict, List, Optional

import aiosqlite
from ..common.utils import normalize_fio_input, _car_number_sql_normalized_expr
from ..common.logger import logger


class SearchDB:
    """Асинхронный слой доступа к SQLite для поиска."""

    def __init__(self, db_path: str) -> None:
        """Инициализирует объект базы данных."""
        self.db_path = db_path

    async def find_neighbors_by_car_number(self, car_number_input: str) -> List[Dict[str, Any]]:
        """Ищет жильцов по номеру машины (с учетом регистра/пробелов) и по части номера."""
        normalized = car_number_input
        if not normalized:
            return []

        # TODO избавиться от нормализации в базе.ю нужно нормализовывать при сохранении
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
        normalized = apartment_input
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
        """Ищет жильцов по ФИО (с учетом пробелов/регистра)."""
        normalized = fio_input
        if not normalized:
            return []

        sql = """
            SELECT id, fio, phone, car_number, apartment, floor, entrance
            FROM neighbors
            WHERE lower(trim(fio)) = ? 
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, (normalized,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]
