"""Search service for handling search-related business logic."""
from typing import List, Dict, Any, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from ..db import Database
from ..common.utils import normalize_car_input, normalize_apartment_input, normalize_fio_input
from ..common.constants import ADMIN_TELEGRAM_ID


class SearchService:
    """Service for search operations."""
    
    def __init__(self, db: Optional[Database] = None):
        from ..common.constants import DB_PATH
        self.db = db or Database(DB_PATH)
    
    async def ensure_user_allowed(self, telegram_id: int) -> bool:
        """Check if user is allowed and handle denial."""
        allowed = await self.db.is_user_allowed(telegram_id)
        if not allowed:
            # This would need to be handled differently in the actual implementation
            # as we can't send messages from here
            return False
        return True
    
    async def is_admin(self, message) -> bool:
        """Check if message is from admin."""
        return bool(ADMIN_TELEGRAM_ID) and message.from_user.id == ADMIN_TELEGRAM_ID
    
    async def find_neighbors_by_car_number(self, car_number_input: str) -> List[Dict[str, Any]]:
        """Search neighbors by car number."""
        normalized = normalize_car_input(car_number_input)
        if not normalized:
            return []
        return await self.db.find_neighbors_by_car_number(car_number_input)
    
    async def find_neighbors_by_apartment(self, apartment_input: str) -> List[Dict[str, Any]]:
        """Search neighbors by apartment number."""
        normalized = normalize_apartment_input(apartment_input)
        if not normalized:
            return []
        return await self.db.find_neighbors_by_apartment(apartment_input)
    
    async def find_neighbors_by_fio(self, fio_input: str) -> List[Dict[str, Any]]:
        """Search neighbors by FIO."""
        if not fio_input:
            return []
        normalized_fio = normalize_fio_input(fio_input)
        return await self.db.find_neighbors_by_fio(fio_input)
    
    def create_user_management_keyboard(self, user_id: int) -> InlineKeyboardMarkup:
        """Create keyboard for user management."""
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="Удалить",
                        callback_data=f"delete_user:{user_id}",
                    ),
                    InlineKeyboardButton(
                        text="Заблокировать",
                        callback_data=f"block_user:{user_id}",
                    ),
                ]
            ]
        )