"""Neighbor service for handling neighbor-related business logic."""
from typing import List, Optional

from ..common.utils import normalize_car_input
from ..common.constants import YA_TOKEN, DB_PATH
from ..common.logger import logger
from ..services.neighbor_db import NeighborDB
from ..services.yandex_disk_service import yandex_sync_required, DatabaseSyncService
from ..common.constants import ADMIN_TELEGRAM_ID


class NeighborService:
    """Service for neighbor operations."""
    
    def __init__(self, db: Optional[NeighborDB] = None, ya_token: Optional[str] = None, logger=None):
        self.db = db or NeighborDB(DB_PATH, logger=logger)
        self.sync_service = DatabaseSyncService(DB_PATH, ya_token or YA_TOKEN)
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
        self.logger.info(f"NeighborService: Проверка необходимости добавления тестовых данных для user_id {user_id}")
        result = await self.db.add_neighbor_if_empty_test_data(
            user_id=user_id,
            fio=fio,
            phone=phone,
            car_number=car_number,
            apartment=apartment,
            floor=floor,
            entrance=entrance,
        )
        if result:
            self.logger.info(f"NeighborService: Тестовые данные успешно добавлены для user_id {user_id}")
        else:
            self.logger.info(f"NeighborService: Тестовые данные не добавлены - таблица neighbors уже содержит данные")
        return result
    
    @yandex_sync_required()
    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Delete neighbor by ID."""
        self.logger.info(f"NeighborService: Попытка удаления соседа с ID {neighbor_id}")
        result = await self.db.delete_neighbor_by_id(neighbor_id)
        if result:
            self.logger.info(f"NeighborService: Сосед с ID {neighbor_id} успешно удален")
        else:
            self.logger.warning(f"NeighborService: Сосед с ID {neighbor_id} не найден для удаления")
        return result

    async def get_all_neighbors(self) -> list:
        """Get all neighbors for debugging."""
        self.logger.info("NeighborService: Запрос всех соседей для отладки")
        neighbors = await self.db.get_all_neighbors()
        self.logger.info(f"NeighborService: Получено {len(neighbors)} записей о соседях")
        return neighbors

    async def get_neighbor_by_user_id(self, user_id: int) -> Optional[dict]:
        """Get neighbor by user_id."""
        self.logger.info(f"NeighborService: Поиск данных о соседе для user_id {user_id}")
        neighbor = await self.db.get_neighbor_by_user_id(user_id)
        if neighbor:
            self.logger.info(f"NeighborService: Найдены данные о соседе для user_id {user_id}")
        else:
            self.logger.info(f"NeighborService: Данные о соседе для user_id {user_id} не найдены")
        return neighbor

    @yandex_sync_required()
    async def update_neighbor_by_user_id(self, user_id: int, **kwargs) -> bool:
        """Update neighbor by user_id. If neighbor doesn't exist, add new neighbor."""
        self.logger.info(f"NeighborService: Попытка обновления данных для user_id {user_id}: {kwargs}")
        
        try:
            # Проверяем, существует ли уже запись с таким user_id
            existing_neighbor = await self.get_neighbor_by_user_id(user_id)
            
            if existing_neighbor:
                # Если запись существует, обновляем ее
                self.logger.info(f"NeighborService: Запись для user_id {user_id} найдена, выполняем обновление")
                
                # Подготавливаем все данные для нормализации
                neighbor_data = self.prepare_neighbor_data(
                    kwargs.get('fio', ''),
                    kwargs.get('phone', ''),
                    kwargs.get('car_number', ''),
                    kwargs.get('apartment', ''),
                    kwargs.get('floor', ''),
                    kwargs.get('entrance', '')
                )
                
                # Создаем объект для обновления только с теми полями, которые были переданы в kwargs
                update_data = {'user_id': user_id}
                for field in kwargs.keys():
                    if field in neighbor_data:
                        update_data[field] = neighbor_data[field]
                    if field == 'fio':
                        update_data['fio_normalized'] = neighbor_data['fio_normalized']
                
                self.logger.info(f"NeighborService: Вызываем db.update_neighbor_by_user_id для user_id {user_id} с нормализованными данными: {update_data}")
                result = await self.db.update_neighbor_by_user_id(update_data)
                self.logger.info(f"NeighborService: Результат обновления данных для user_id {user_id}: {result}")
                return result
            else:
                # Если запись не существует, добавляем новую
                self.logger.info(f"NeighborService: Запись для user_id {user_id} не найдена, выполняем добавление")
                
                # Подготавливаем данные для добавления
                neighbor_data = self.prepare_neighbor_data(
                    kwargs.get('fio', ''),
                    kwargs.get('phone', ''),
                    kwargs.get('car_number', ''),
                    kwargs.get('apartment', ''),
                    kwargs.get('floor', ''),
                    kwargs.get('entrance', '')
                )
                
                self.logger.info(f"NeighborService: Вызываем db.add_neighbor для user_id {user_id} с нормализованными данными: {neighbor_data}")
                result = await self.db.add_neighbor(
                    user_id, 
                    neighbor_data['fio'], 
                    neighbor_data['fio_normalized'],
                    neighbor_data['phone'], 
                    neighbor_data['car_number'], 
                    neighbor_data['apartment'], 
                    neighbor_data['floor'], 
                    neighbor_data['entrance']
                )
                self.logger.info(f"NeighborService: Результат добавления данных для user_id {user_id}: {result}")
                return result
                
        except Exception as e:
            self.logger.error(f"NeighborService: Ошибка при обновлении/добавлении данных для user_id {user_id}: {e}", exc_info=True)
            self.logger.error(f"NeighborService: Параметры, которые вызвали ошибку: user_id={user_id}, kwargs={kwargs}")
            return False

    def prepare_neighbor_data(self, fio: str, phone: str, car_number: str, apartment: str, floor: str, entrance: str) -> dict:
        """Prepare neighbor data for database insertion - normalize all fields."""
        self.logger.info(f"NeighborService: Подготовка данных о соседе для вставки в базу данных - нормализация всех полей")
        
        # Нормализация ФИО
        normalized_fio = fio.strip().lower()
        self.logger.info(f"NeighborService: Нормализованное ФИО: {normalized_fio}")
        
        # Подготовка всех данных для вставки в базу данных
        neighbor_data = {
            'fio': fio.strip().title(),  # Оригинальное ФИО для отображения
            'fio_normalized': normalized_fio,  # Нормализованное ФИО для поиска
            'phone': phone,
            'car_number': car_number,
            'apartment': apartment,
            'floor': floor,
            'entrance': entrance
        }
        
        self.logger.info(f"NeighborService: Подготовленные данные для вставки в базу данных: {neighbor_data}")
        return neighbor_data

    @yandex_sync_required()
    async def add_neighbor(self, user_id: int, fio: str, phone: str, car_number: str, apartment: str, floor: str, entrance: str) -> bool:
        """Add new neighbor to the database."""
        self.logger.info(f"NeighborService: Попытка добавления нового соседа для user_id {user_id}: {fio}, {phone}, {car_number}, {apartment}, {floor}, {entrance}")
        
        try:
            # Подготавливаем данные для вставки в базу данных
            neighbor_data = self.prepare_neighbor_data(fio, phone, car_number, apartment, floor, entrance)
            
            # Вызываем метод добавления в базу данных
            self.logger.info(f"NeighborService: Вызываем db.add_neighbor для user_id {user_id}")
            result = await self.db.add_neighbor(
                user_id, 
                neighbor_data['fio'], 
                neighbor_data['fio_normalized'],
                neighbor_data['phone'], 
                neighbor_data['car_number'], 
                neighbor_data['apartment'], 
                neighbor_data['floor'], 
                neighbor_data['entrance']
            )
            self.logger.info(f"NeighborService: Результат добавления нового соседа для user_id {user_id}: {result}")
            return result
            
        except Exception as e:
            self.logger.error(f"NeighborService: Ошибка при добавлении нового соседа для user_id {user_id}: {e}", exc_info=True)
            self.logger.error(f"NeighborService: Параметры, которые вызвали ошибку: user_id={user_id}, fio={fio}, phone={phone}, car_number={car_number}, apartment={apartment}, floor={floor}, entrance={entrance}")
            return False
    
    
