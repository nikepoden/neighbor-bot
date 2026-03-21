"""Service for Yandex.Disk synchronization."""
import logging
import os
import tempfile
from typing import Optional

import aiohttp
from aiosqlite import Connection

logger = logging.getLogger("neighbor-bot")


class YandexDiskService:
    """Service for Yandex.Disk operations."""
    
    def __init__(self, token: str):
        """Initialize Yandex.Disk service."""
        self.token = token
        self.base_url = "https://cloud-api.yandex.net/v1/disk"
        self.headers = {
            "Authorization": f"OAuth {token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
    
    async def check_file_exists(self, path: str) -> bool:
        """Check if file exists on Yandex.Disk."""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/resources"
                params = {"path": path}
                
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status == 200:
                        logger.info(f"File exists on Yandex.Disk: {path}")
                        return True
                    elif response.status == 404:
                        logger.info(f"File not found on Yandex.Disk: {path}")
                        return False
                    else:
                        logger.error(f"Error checking file on Yandex.Disk: {response.status}")
                        return False
        except Exception as e:
            logger.error(f"Exception while checking file on Yandex.Disk: {e}")
            return False
    
    async def download_file(self, disk_path: str, local_path: str) -> bool:
        """Download file from Yandex.Disk to local path."""
        try:
            # Get download link
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/resources/download"
                params = {"path": disk_path}
                
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status != 200:
                        logger.error(f"Failed to get download link: {response.status}")
                        return False
                    
                    data = await response.json()
                    download_url = data.get("href")
                    if not download_url:
                        logger.error("No download URL in response")
                        return False
            
            # Download file
            async with aiohttp.ClientSession() as session:
                async with session.get(download_url) as response:
                    if response.status != 200:
                        logger.error(f"Failed to download file: {response.status}")
                        return False
                    
                    # Create directory if it doesn't exist
                    os.makedirs(os.path.dirname(local_path), exist_ok=True)
                    
                    # Write file
                    with open(local_path, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
                    
                    logger.info(f"Successfully downloaded file from Yandex.Disk: {disk_path} -> {local_path}")
                    return True
                    
        except Exception as e:
            logger.error(f"Exception while downloading file from Yandex.Disk: {e}")
            return False
    
    async def upload_file(self, local_path: str, disk_path: str) -> bool:
        """Upload file from local path to Yandex.Disk."""
        try:
            # Get upload link
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/resources/upload"
                params = {"path": disk_path, "overwrite": "true"}
                
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status != 200:
                        logger.error(f"Failed to get upload link: {response.status}")
                        logger.error(f"Response text: {await response.text()}")
                        return False
                    
                    data = await response.json()
                    upload_url = data.get("href")
                    if not upload_url:
                        logger.error("No upload URL in response")
                        logger.error(f"Response data: {data}")
                        return False
            
            # Upload file
            async with aiohttp.ClientSession() as session:
                with open(local_path, 'rb') as f:
                    async with session.put(upload_url, data=f) as response:
                        if response.status != 201:
                            logger.error(f"Failed to upload file: {response.status}")
                            return False
                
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
        self.disk_path = "/neighbors.db"
    
    async def sync_from_disk(self) -> bool:
        """Sync database from Yandex.Disk on startup."""
        if not self.ya_service:
            logger.info("Yandex.Disk token not provided, skipping sync from disk")
            return True
        
        try:
            # Check if file exists on disk
            if await self.ya_service.check_file_exists(self.disk_path):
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
                logger.warning(f"Database file not found: {self.db_path}")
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