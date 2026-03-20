"""Database layer for user operations."""
import aiosqlite
from typing import Optional


class UserDB:
    """Database operations for user management."""
    
    def __init__(self, db_path: str) -> None:
        """Initialize the user database."""
        self.db_path = db_path

    async def add_allowed_user(self, telegram_id: int) -> None:
        """Add user to allowed list."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO allowed_users (telegram_id) VALUES (?);",
                (telegram_id,),
            )
            await db.commit()

    async def block_user_by_id(self, neighbor_id: int) -> bool:
        """Block user by adding to blocked_users table. Returns True if user found."""
        async with aiosqlite.connect(self.db_path) as db:
            # First get telegram_id by neighbor_id from pending_registrations
            async with db.execute(
                "SELECT telegram_id FROM pending_registrations WHERE id = ?;",
                (neighbor_id,),
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    return False
                telegram_id = row[0]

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
