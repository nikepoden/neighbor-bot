"""Database layer for neighbor operations."""
import logging
import re
from typing import Any, Dict, List, Optional
import aiosqlite


class NeighborDB:
    """Database operations for neighbor management."""
    
    def __init__(self, db_path: str, logger=None) -> None:
        """Initialize the neighbor database."""
        self.db_path = db_path
        self.logger = logger or logging.getLogger("neighbor-bot")

    async def add_neighbor_if_empty_test_data(
        self,
        *,
        user_id: int,
        fio: str,
        phone: str,
        car_number: str,
        apartment: str,
        floor: str,
        entrance: str,
    ) -> bool:
        """Add test data if neighbors table is empty."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(1) FROM neighbors;") as cursor:
                row = await cursor.fetchone()
                count = int(row[0]) if row else 0

            if count > 0:
                return False

            # Normalize FIO for search
            fio_normalized = fio.strip().lower()
            
            await db.execute(
                """
                INSERT INTO neighbors (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )
            await db.commit()
            return True

    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Delete neighbor by ID. Returns True if something was deleted."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM neighbors WHERE id = ?;",
                (neighbor_id,),
            )
            await db.commit()
            return (cursor.rowcount or 0) > 0

    async def get_all_neighbors(self) -> List[Dict[str, Any]]:
        """Get all neighbors for debugging."""
        import logging
        logger = logging.getLogger("neighbor-bot")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT id, user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance FROM neighbors;"
            ) as cursor:
                rows = await cursor.fetchall()
                # Log all users for debugging
                for i, row in enumerate(rows):
                    logger.info(f"DEBUG_USER id={row['id']} user_id={row['user_id']} fio='{row['fio']}' fio_normalized='{row['fio_normalized']}'")
                return [dict(r) for r in rows]

    async def get_neighbor_by_user_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get neighbor by user_id."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT id, user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance FROM neighbors WHERE user_id = ?;",
                (user_id,),
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def update_neighbor_by_user_id(self, user_id: int, **kwargs) -> bool:
        """Update neighbor by user_id."""
        self.logger.info(f"NeighborDB: Выполнение SQL запроса для user_id {user_id}: {kwargs}")
        
        # Build dynamic update query
        fields = []
        values = []
        
        if 'fio' in kwargs:
            fields.append("fio = ?")
            values.append(kwargs['fio'])
            if 'fio_normalized' not in kwargs:
                fields.append("fio_normalized = ?")
                values.append(kwargs['fio'].strip().lower())
        
        if 'fio_normalized' in kwargs:
            fields.append("fio_normalized = ?")
            values.append(kwargs['fio_normalized'])
            
        if 'phone' in kwargs:
            fields.append("phone = ?")
            values.append(kwargs['phone'])
            
        if 'car_number' in kwargs:
            fields.append("car_number = ?")
            values.append(kwargs['car_number'])
            
        if 'apartment' in kwargs:
            fields.append("apartment = ?")
            values.append(kwargs['apartment'])
            
        if 'floor' in kwargs:
            fields.append("floor = ?")
            values.append(kwargs['floor'])
            
        if 'entrance' in kwargs:
            fields.append("entrance = ?")
            values.append(kwargs['entrance'])
        
        if not fields:
            self.logger.warning(f"NeighborDB: Нет полей для обновления для user_id {user_id}")
            return False
            
        values.append(user_id)  # Add user_id for WHERE clause
        
        query = f"UPDATE neighbors SET {', '.join(fields)} WHERE user_id = ?"
        
        self.logger.info(f"NeighborDB: SQL запрос: {query}")
        self.logger.info(f"NeighborDB: Параметры: {values}")
        
        async with aiosqlite.connect(self.db_path) as db:
            try:
                self.logger.info(f"NeighborDB: Начинаем выполнение SQL запроса для user_id {user_id}")
                cursor = await db.execute(query, values)
                self.logger.info(f"NeighborDB: SQL запрос выполнен, ожидаем commit для user_id {user_id}")
                await db.commit()
                self.logger.info(f"NeighborDB: Commit выполнен для user_id {user_id}")
                result = (cursor.rowcount or 0) > 0
                self.logger.info(f"NeighborDB: SQL запрос выполнен успешно для user_id {user_id}, affected rows: {cursor.rowcount}")
                if not result:
                    self.logger.warning(f"NeighborDB: SQL запрос выполнен, но ни одна строка не была обновлена для user_id {user_id}. Возможно, user_id не существует в таблице neighbors.")
                return result
            except Exception as e:
                self.logger.error(f"NeighborDB: Ошибка при выполнении SQL запроса для user_id {user_id}: {e}", exc_info=True)
                self.logger.error(f"NeighborDB: SQL запрос, который вызвал ошибку: {query}")
                self.logger.error(f"NeighborDB: Параметры, которые вызвали ошибку: {values}")
                return False
