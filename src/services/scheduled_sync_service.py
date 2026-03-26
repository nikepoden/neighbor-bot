import asyncio
import logging
import time
from datetime import datetime
from typing import Optional

from .yandex_disk_service import DatabaseSyncService
from .change_tracker import ChangeTracker
from ..common.constants import DB_PATH, YA_TOKEN, SET_SYNC_DB_SCHEDULE

logger = logging.getLogger("neighbor-bot")

class ScheduledSyncService:
    """Сервис для управления синхронизацией по расписанию."""
    
    def __init__(self):
        self.sync_service = DatabaseSyncService(DB_PATH, YA_TOKEN)
        self.change_tracker = ChangeTracker()
        self._running = False
        self._task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Запускает фоновую синхронизацию."""
        if self._running:
            return
        
        self._running = True
        self._task = asyncio.create_task(self._scheduled_sync_loop())
        logger.info(f"Фоновая синхронизация запущена (интервал: {SET_SYNC_DB_SCHEDULE} сек)")
    
    async def stop(self):
        """Останавливает фоновую синхронизацию."""
        if not self._running:
            return
        
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Фоновая синхронизация остановлена")
    
    async def _scheduled_sync_loop(self):
        """Цикл фоновой синхронизации."""
        while self._running:
            try:
                await asyncio.sleep(SET_SYNC_DB_SCHEDULE)
                
                if self.change_tracker.has_changes():
                    logger.info("Обнаружены изменения, запускаем синхронизацию...")
                    success = await self.sync_service.sync_to_disk()
                    
                    if success:
                        self.change_tracker.mark_sync_time()  # Отмечаем время синхронизации
                        self.change_tracker.get_and_reset_count()  # Сбрасываем счетчик
                        logger.info("Синхронизация завершена успешно")
                    else:
                        logger.error("Синхронизация не удалась")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ошибка в цикле фоновой синхронизации: {e}")
    
    async def force_sync(self) -> bool:
        """Принудительная синхронизация с проверкой cooldown."""
        if not self.change_tracker.can_sync_now():
            return False
        
        success = await self.sync_service.sync_to_disk()
        if success:
            self.change_tracker.mark_sync_time()
            self.change_tracker.get_and_reset_count()  # Сбрасываем счетчик при успехе
        
        return success
    
    def get_status(self) -> dict:
        """Возвращает статус синхронизации."""
        changes_count = self.change_tracker._changes_count  # Не сбрасываем счетчик при получении статуса
        last_sync_time = self.change_tracker.get_last_sync_time()
        
        if last_sync_time:
            last_sync_str = datetime.fromtimestamp(last_sync_time).strftime('%Y-%m-%d %H:%M:%S')
        else:
            last_sync_str = "Нет данных"
        
        interval_minutes = SET_SYNC_DB_SCHEDULE // 60
        interval_seconds = SET_SYNC_DB_SCHEDULE % 60
        
        # Рассчитываем время до следующей синхронизации
        time_until_next_sync = self._calculate_time_until_next_sync()
        
        return {
            "changes_count": changes_count,
            "last_sync_time": last_sync_str,
            "interval": f"{interval_minutes} мин {interval_seconds} сек",
            "can_sync_now": self.change_tracker.can_sync_now(),
            "time_until_next_sync": time_until_next_sync
        }
    
    def _calculate_time_until_next_sync(self) -> str:
        """Рассчитывает время до следующей синхронизации."""
        current_time = time.time()
        last_sync_time = self.change_tracker.get_last_sync_time()
        
        if not last_sync_time:
            return "Синхронизация не проводилась"
        
        time_since_last_sync = current_time - last_sync_time
        time_until_next = max(0, SET_SYNC_DB_SCHEDULE - time_since_last_sync)
        
        if time_until_next <= 0:
            return "Готово к синхронизации"
        
        minutes = int(time_until_next) // 60
        seconds = int(time_until_next) % 60
        
        return f"{minutes} мин {seconds} сек"
