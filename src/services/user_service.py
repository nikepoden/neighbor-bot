"""User service for handling user-related business logic."""
from typing import Optional

from ..db import Database


class UserService:
    """Service for user management operations."""
    
    def __init__(self, db_path: str):
        self.db = Database(db_path)
    
    async def add_allowed_user(self, telegram_id: int) -> None:
        """Add user to allowed list."""
        await self.db.add_allowed_user(telegram_id)

    