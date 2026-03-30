"""Registration service for handling registration operations."""
from typing import Optional, Dict, Any, List
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from .registration_db import RegistrationDB
from .neighbor_service import NeighborService
from ..common.utils import normalize_fio_input, format_search_result
from ..common.logger import logger
from ..services.yandex_disk_service import DatabaseSyncService, yandex_sync_required

class RegistrationService:
    """Service for registration operations."""
    
    def __init__(self, db_path: str, ya_token: Optional[str] = None):
        self.db = RegistrationDB(db_path)
        self.sync_service = DatabaseSyncService(db_path, ya_token)
        self.neighbor_service = NeighborService(db=db_path, ya_token=ya_token, logger=logger)
    
    async def check_can_register(self, telegram_id: int) -> str:
        """Проверяет, можно ли зарегистрировать пользователя.
        
        Returns:
            Пустая строка если OK, текст ошибки если нет.
        """
        return await self.db.check_can_register(telegram_id)
    
    async def add_user_to_allowed(self, telegram_id: int) -> bool:
        """Добавляет пользователя в таблицу allowed_users.
        
        Returns:
            True если успешно, False если ошибка.
        """
        return await self.db.add_user_to_allowed(telegram_id)
    
