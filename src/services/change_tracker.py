from datetime import datetime
import time

from ..common.logger import logger

class ChangeTracker:
    _instance = None
    _changes_count = 0
    _last_sync_time = 0
    _sync_cooldown = 60  # 60 секунд
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def increment(self):
        self._changes_count += 1
    
    def get_and_reset_count(self):
        count = self._changes_count
        self._changes_count = 0
        return count
    
    def has_changes(self):
        return self._changes_count > 0
    
    def can_sync_now(self):
        """Проверяет, можно ли запускать синхронизацию сейчас."""
        current_time = time.time()
        return (current_time - self._last_sync_time) >= self._sync_cooldown
    
    def mark_sync_time(self):
        """Отмечает время последней синхронизации."""
        self._last_sync_time = time.time()
    
    def get_last_sync_time(self):
        """Возвращает время последней синхронизации."""
        return self._last_sync_time if self._last_sync_time > 0 else None
