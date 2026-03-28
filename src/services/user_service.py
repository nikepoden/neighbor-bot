"""User service for handling user-related business logic."""
from typing import Optional

from ..common.constants import YA_TOKEN
from ..common.logger import logger
from ..services.user_db import UserDB
from ..services.yandex_disk_service import yandex_sync_required, DatabaseSyncService


class UserService:
    """Service for user management operations."""
    
    def __init__(self, db_path: str, ya_token: Optional[str] = None, logger=None):
        self.db = UserDB(db_path, logger=logger)
        self.sync_service = DatabaseSyncService(db_path, ya_token or YA_TOKEN)
        self.logger = logger or logger
    
    @yandex_sync_required()
    async def add_allowed_user(self, telegram_id: int) -> int:
        """Add user to allowed list and return user_id."""
        return await self.db.add_allowed_user(telegram_id)

    async def block_user_by_telegram_id(self, telegram_id: int) -> bool:
        """Block user by telegram_id."""
        return await self.db.block_user_by_telegram_id(telegram_id)
