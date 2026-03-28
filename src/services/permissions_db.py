"""Database layer for permissions operations."""
import aiosqlite
from typing import Optional

from ..common.logger import logger


class PermissionsDB:
    """Database operations for permissions."""
    
    def __init__(self, db_path: str) -> None:
        """Initialize the permissions database."""
        self.db_path = db_path

    async def is_user_allowed(self, telegram_id: int) -> bool:
        """Check if user is allowed."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT 1 FROM allowed_users WHERE telegram_id = ? LIMIT 1;",
                (telegram_id,),
            ) as cursor:
                row = await cursor.fetchone()
                return row is not None