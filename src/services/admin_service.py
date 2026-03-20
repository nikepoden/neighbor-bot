"""Admin service for handling admin-related business logic."""
from typing import Optional, Dict, Any
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from ..db import Database
from ..common.utils import format_pending_item
from ..common.constants import ADMIN_TELEGRAM_ID


class AdminService:
    """Service for admin operations."""
    
    def __init__(self, db: Optional[Database] = None):
        from ..common.constants import DB_PATH
        self.db = db or Database(DB_PATH)
    
    async def is_admin(self, message) -> bool:
        """Check if message is from admin."""
        return bool(ADMIN_TELEGRAM_ID) and message.from_user.id == ADMIN_TELEGRAM_ID
    
    async def is_admin_user_id(self, user_id: int) -> bool:
        """Check if user ID belongs to admin."""
        return bool(ADMIN_TELEGRAM_ID) and user_id == ADMIN_TELEGRAM_ID
    
     
    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Delete neighbor by ID."""
        return await self.db.delete_neighbor_by_id(neighbor_id)
    
    async def block_user_by_id(self, neighbor_id: int) -> bool:
        """Block user by ID."""
        return await self.db.block_user_by_id(neighbor_id)
    
    