"""User service for handling user-related business logic."""
from typing import Optional

from ..db import Database


class UserService:
    """Service for user management operations."""
    
    def __init__(self, db: Optional[Database] = None):
        from ..common.constants import DB_PATH
        self.db = db or Database(DB_PATH)
    
    async def is_user_allowed(self, telegram_id: int) -> bool:
        """Check if user is in allowed list."""
        return await self.db.is_user_allowed(telegram_id)
    
    async def add_allowed_user(self, telegram_id: int) -> None:
        """Add user to allowed list."""
        await self.db.add_allowed_user(telegram_id)
    
    async def approve_pending_registration(self, telegram_id: int) -> bool:
        """Approve pending registration and add user to system."""
        return await self.db.approve_pending_registration(telegram_id)
    
    async def delete_pending_registration(self, telegram_id: int) -> bool:
        """Delete pending registration."""
        return await self.db.delete_pending_registration(telegram_id)