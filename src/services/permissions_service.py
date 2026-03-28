"""Permissions service for handling permission-related business logic."""
from typing import Optional

from ..services.permissions_db import PermissionsDB
from ..common.constants import ADMIN_TELEGRAM_ID
from ..common.logger import logger


class PermissionsService:
    """Service for permission operations."""
    
    def __init__(self, db_path: str):
        self.db = PermissionsDB(db_path)
    
    async def is_user_allowed(self, telegram_id: int) -> bool:
        """Check if user is allowed."""
        return await self.db.is_user_allowed(telegram_id)
    
    async def is_admin(self, message) -> bool:
        """Check if message is from admin."""
        return bool(ADMIN_TELEGRAM_ID) and message.from_user.id == ADMIN_TELEGRAM_ID
    
    async def is_admin_user_id(self, user_id: int) -> bool:
        """Check if user ID is admin."""
        return bool(ADMIN_TELEGRAM_ID) and user_id == ADMIN_TELEGRAM_ID