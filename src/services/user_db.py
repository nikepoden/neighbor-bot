"""Database layer for user operations."""
import aiosqlite
from typing import Optional

from ..common.logger import logger


class UserDB:
    """Database operations for user management."""
    
    def __init__(self, db_path: str, logger=None) -> None:
        """Initialize the user database."""
        self.db_path = db_path
        self.logger = logger or logger

    async def add_allowed_user(self, telegram_id: int) -> int:
        """Add user to allowed list and return user_id."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO allowed_users (telegram_id) VALUES (?);",
                (telegram_id,),
            )
            await db.commit()
            # Get the user_id
            async with db.execute(
                "SELECT id FROM allowed_users WHERE telegram_id = ?;",
                (telegram_id,),
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else None

    async def block_user_by_telegram_id(self, telegram_id: int) -> bool:
        """Block user by telegram_id. Returns True if user found."""
        async with aiosqlite.connect(self.db_path) as db:
            # Create blocked_users table if it doesn't exist
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS blocked_users (
                    telegram_id INTEGER PRIMARY KEY
                );
                """
            )
            
            # Add to blocked_users
            await db.execute(
                "INSERT OR IGNORE INTO blocked_users (telegram_id) VALUES (?);",
                (telegram_id,),
            )
            await db.commit()
            return True
