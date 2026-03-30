"""Database layer for neighbor operations."""
import re
from typing import Any, Dict, List, Optional
import aiosqlite

from ..common.logger import logger


class NeighborDB:
    """Database operations for neighbor management."""
    
    def __init__(self, db_path: str, logger=None) -> None:
        """Initialize the neighbor database."""
        self.db_path = db_path
        self.logger = logger or logger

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
        self.logger.info(f"NeighborDB: Проверка необходимости добавления тестовых данных для user_id {user_id}")
        
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(1) FROM neighbors;") as cursor:
                row = await cursor.fetchone()
                count = int(row[0]) if row else 0

            self.logger.info(f"NeighborDB: Количество записей в таблице neighbors: {count}")
            
            if count > 0:
                self.logger.info(f"NeighborDB: Таблица neighbors уже содержит данные, добавление тестовых данных не требуется")
                return False

            # Normalize FIO for search
            fio_normalized = fio.strip().lower()
            self.logger.info(f"NeighborDB: Нормализованное ФИО для поиска: '{fio_normalized}'")
            
            await db.execute(
                """
                INSERT INTO neighbors (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )
            await db.commit()
            self.logger.info(f"NeighborDB: Тестовые данные успешно добавлены для user_id {user_id}")
            return True

    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Delete neighbor by ID. Returns True if something was deleted."""
        self.logger.info(f"NeighborDB: Попытка удаления соседа с ID {neighbor_id}")
        
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM neighbors WHERE id = ?;",
                (neighbor_id,),
            )
            await db.commit()
            result = (cursor.rowcount or 0) > 0
            
            if result:
                self.logger.info(f"NeighborDB: Сосед с ID {neighbor_id} успешно удален из базы данных")
            else:
                self.logger.warning(f"NeighborDB: Сосед с ID {neighbor_id} не найден в базе данных")
                
            return result

    async def get_all_neighbors(self) -> List[Dict[str, Any]]:
        """Get all neighbors with telegram_id from allowed_users."""
        self.logger.info("NeighborDB: Запрос всех записей о соседях из базы данных")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT n.id, n.user_id, n.fio, n.fio_normalized, n.phone,
                       n.car_number, n.apartment, n.floor, n.entrance,
                       au.telegram_id
                FROM neighbors n
                LEFT JOIN allowed_users au ON n.user_id = au.id;
                """
            ) as cursor:
                rows = await cursor.fetchall()
                self.logger.info(f"NeighborDB: Получено {len(rows)} записей о соседях")
                
                # Log all users for debugging
                for i, row in enumerate(rows):
                    self.logger.info(f"DEBUG_USER id={row['id']} user_id={row['user_id']} fio='{row['fio']}' fio_normalized='{row['fio_normalized']}'")
                    
                result = [dict(r) for r in rows]
                self.logger.info(f"NeighborDB: Подготовлено {len(result)} записей для возврата")
                return result

    async def get_neighbor_by_user_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get neighbor by user_id with telegram_id from allowed_users."""
        self.logger.info(f"NeighborDB: Поиск данных о соседе для user_id {user_id}")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT n.id, n.user_id, n.fio, n.fio_normalized, n.phone, 
                       n.car_number, n.apartment, n.floor, n.entrance,
                       au.telegram_id
                FROM neighbors n
                LEFT JOIN allowed_users au ON n.user_id = au.id
                WHERE n.user_id = ?;
                """,
                (user_id,),
            ) as cursor:
                row = await cursor.fetchone()
                
                if row:
                    result = dict(row)
                    self.logger.info(f"NeighborDB: Найдены данные о соседе для user_id {user_id}")
                    self.logger.info(f"NeighborDB: ID записи: {result.get('id')}, ФИО: '{result.get('fio')}'")
                else:
                    self.logger.info(f"NeighborDB: Данные о соседе для user_id {user_id} не найдены")
                    result = None
                    
                return result

    async def update_neighbor_by_user_id(self, neighbor: dict) -> bool:
        """Update neighbor by user_id."""
        user_id = neighbor.get('user_id')
        self.logger.info(f"NeighborDB: Выполнение SQL запроса для user_id {user_id}: {neighbor}")
        
        # Build dynamic update query
        fields = []
        values = []
        
        if 'fio' in neighbor:
            fields.append("fio = ?")
            values.append(neighbor['fio'])
        
        if 'fio_normalized' in neighbor:
            fields.append("fio_normalized = ?")
            values.append(neighbor['fio_normalized'])
            
        if 'phone' in neighbor:
            fields.append("phone = ?")
            values.append(neighbor['phone'])
            
        if 'car_number' in neighbor:
            fields.append("car_number = ?")
            values.append(neighbor['car_number'])
            
        if 'apartment' in neighbor:
            fields.append("apartment = ?")
            values.append(neighbor['apartment'])
            
        if 'floor' in neighbor:
            fields.append("floor = ?")
            values.append(neighbor['floor'])
            
        if 'entrance' in neighbor:
            fields.append("entrance = ?")
            values.append(neighbor['entrance'])
        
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

    async def add_neighbor(self, user_id: int, fio: str, fio_normalized: str, phone: str, car_number: str, apartment: str, floor: str, entrance: str) -> bool:
        """Add new neighbor to the database."""
        self.logger.info(f"NeighborDB: Попытка добавления нового соседа для user_id {user_id}: {fio}, {fio_normalized}, {phone}, {car_number}, {apartment}, {floor}, {entrance}")
        async with aiosqlite.connect(self.db_path) as db:
            try:
                # Проверяем, существует ли уже запись с таким user_id
                async with db.execute("SELECT user_id FROM neighbors WHERE user_id = ?", (user_id,)) as cursor:
                    existing = await cursor.fetchone()
                    if existing:
                        self.logger.warning(f"NeighborDB: Запись для user_id {user_id} уже существует, добавление невозможно")
                        return False
                
                # Добавляем новую запись
                await db.execute(
                    """
                    INSERT INTO neighbors (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, fio, fio_normalized, phone, car_number, apartment, floor, entrance),
                )
                await db.commit()
                self.logger.info(f"NeighborDB: Новый сосед успешно добавлен для user_id {user_id}")
                return True
            except Exception as e:
                self.logger.error(f"NeighborDB: Ошибка при добавлении нового соседа для user_id {user_id}: {e}", exc_info=True)
                return False
