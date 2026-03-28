"""Service for Yandex.Disk synchronization."""
import os
import logging
from functools import wraps
from typing import Optional

from yadisk import AsyncYaDisk as YaDisk

from ..common.constants import BOT_ID, YA_DB_FILE, SET_SYNC_DB_ON_EVENT, SET_SYNC_DB_ON_SCHEDULE
from ..common.logger import logger
from .change_tracker import ChangeTracker

# Настройка логирования для yadisk библиотеки
yadisk_logger = logging.getLogger('yadisk')
yadisk_logger.setLevel(logging.DEBUG)  # Увеличиваем уровень до DEBUG для максимальной детализации

# Добавляем handler для yadisk логов, чтобы они использовали наш loguru logger
class LoguruHandler(logging.Handler):
    def emit(self, record):
        try:
            msg = self.format(record)
            # Всегда логируем сообщения от yadisk, независимо от уровня
            logger.info(f"YADISK: {msg}")
        except Exception:
            self.handleError(record)

yadisk_logger.addHandler(LoguruHandler())
yadisk_logger.propagate = False

# Также настраиваем логирование для aiohttp (который использует yadisk)
aiohttp_logger = logging.getLogger('aiohttp')
aiohttp_logger.setLevel(logging.DEBUG)
aiohttp_logger.addHandler(LoguruHandler())
aiohttp_logger.propagate = False

# И для httpx (если используется)
httpx_logger = logging.getLogger('httpx')
httpx_logger.setLevel(logging.DEBUG)
httpx_logger.addHandler(LoguruHandler())
httpx_logger.propagate = False

# И для urllib3 (если используется)
urllib3_logger = logging.getLogger('urllib3')
urllib3_logger.setLevel(logging.DEBUG)
urllib3_logger.addHandler(LoguruHandler())
urllib3_logger.propagate = False


def yandex_sync_required(sync_service_attr: str = "sync_service"):
    """Декоратор для автоматической синхронизации с Yandex.Disk после изменения данных."""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            try:
                result = await func(self, *args, **kwargs)
            finally:
                # Если включен режим синхронизации при каждом изменении
                if SET_SYNC_DB_ON_EVENT:
                    sync_service = getattr(self, sync_service_attr, None)
                    if sync_service:
                        await sync_service.sync_to_disk()
                
                # Если включен режим синхронизации по расписанию - увеличиваем счетчик
                if SET_SYNC_DB_ON_SCHEDULE:
                    change_tracker = ChangeTracker()
                    change_tracker.increment()
            
            return result
        return wrapper
    return decorator


class YandexDiskService:
    """Service for Yandex.Disk operations using yadisk library."""
    
    def __init__(self, token: str):
        """Initialize Yandex.Disk service."""
        self.token = token
        self.y = YaDisk(token=token)
    
    async def check_file_exists(self, path: str) -> bool:
        """Check if file exists on Yandex.Disk."""
        try:
            # Use async method
            path = f"app:/{path.lstrip('/')}"
            return await self.y.exists(path)
        except Exception as e:
            logger.error(f"Exception while checking file on Yandex.Disk: {e}")
            return False
    
    async def download_file(self, disk_path: str, local_path: str) -> bool:
        """Download file from Yandex.Disk to local path."""
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            disk_path = f"app:/{disk_path.lstrip('/')}"
            # Download file
            await self.y.download(disk_path, local_path)
            logger.info(f"Successfully downloaded file from Yandex.Disk: {disk_path} -> {local_path}")
            return True
            
        except Exception as e:
            logger.error(f"Exception while downloading file from Yandex.Disk: {e}")
            return False
    
    async def upload_file(self, local_path: str, disk_path: str) -> bool:
        """Upload file from local path to Yandex.Disk."""
        try:
            # Prepare disk path
            disk_path = f"app:/{disk_path.lstrip('/')}"
            
            # Create directory if it doesn't exist
            dir_path = os.path.dirname(disk_path)
            if dir_path and dir_path != "app:":
                try:
                    await self.y.mkdir(dir_path)
                    logger.info(f"Created directory on Yandex.Disk: {dir_path}")
                except Exception as e:
                    # Directory might already exist, which is fine
                    logger.debug(f"Directory creation failed (might already exist): {e}")
            
            # Upload file
            await self.y.upload(local_path, disk_path, overwrite=True)
            logger.info(f"Successfully uploaded file to Yandex.Disk: {local_path} -> {disk_path}")
            return True
            
        except Exception as e:
            logger.error(f"Exception while uploading file to Yandex.Disk: {e}")
            return False


class DatabaseSyncService:
    """Service for database synchronization with Yandex.Disk."""
    
    def __init__(self, db_path: str, ya_token: Optional[str] = None):
        """Initialize database sync service."""
        self.db_path = db_path
        self.ya_token = ya_token
        self.ya_service = YandexDiskService(ya_token) if ya_token else None
        # Use BOT_ID folder and YA_DB_FILE for file name
        self.disk_path = f"/{BOT_ID}/{YA_DB_FILE}" if BOT_ID else f"/{YA_DB_FILE}"
    
    async def sync_from_disk(self) -> bool:
        """Sync database from Yandex.Disk on startup."""
        logger.info(f"DatabaseSyncService.sync_from_disk called with token: {'provided' if self.ya_token else 'NOT provided'}")
        
        if not self.ya_service:
            logger.info("Yandex.Disk token not provided, skipping sync from disk")
            return True
        
        try:
            logger.info(f"Checking for database file on Yandex.Disk at: {self.disk_path}")
            # Check if file exists on disk
            file_exists = await self.ya_service.check_file_exists(self.disk_path)
            logger.info(f"File exists check result: {file_exists}")
            
            if file_exists:
                logger.info("Downloading database from Yandex.Disk...")
                success = await self.ya_service.download_file(self.disk_path, self.db_path)
                if success:
                    logger.info("Database successfully synced from Yandex.Disk")
                else:
                    logger.error("Failed to download database from Yandex.Disk")
                return success
            else:
                logger.info("No database file found on Yandex.Disk, using local database")
                return True
        except Exception as e:
            logger.error(f"Exception during sync from Yandex.Disk: {e}")
            return False
    
    async def sync_to_disk(self) -> bool:
        """Sync database to Yandex.Disk after changes."""
        if not self.ya_service:
            logger.info("Yandex.Disk token not provided, skipping sync to disk")
            return True
        
        try:
            if not os.path.exists(self.db_path):
                logger.error(f"Database file not found: {self.db_path}")
                return False
            
            logger.info("Uploading database to Yandex.Disk...")
            success = await self.ya_service.upload_file(self.db_path, self.disk_path)
            if success:
                logger.info("Database successfully synced to Yandex.Disk")
            else:
                logger.error("Failed to upload database to Yandex.Disk")
            return success
        except Exception as e:
            logger.error(f"Exception during sync to Yandex.Disk: {e}")
            return False
