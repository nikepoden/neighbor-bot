import logging
import os
import sys

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True # <--- ОБЯЗАТЕЛЬНО
)
logger = logging.getLogger("neighbor-bot")

from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv
import signal
import time

from .commands import start, search, neighbor, registration, super_search, maintenance
from .db import Database
from .common.constants import DB_PATH, YA_TOKEN
from . import init_db
from .services.scheduled_sync_service import ScheduledSyncService

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения или .env файле.")

# Create main router and include all command routers
router = Router()
router.include_router(start.router)
router.include_router(search.router)
router.include_router(neighbor.router)
router.include_router(registration.router)
router.include_router(super_search.router)
router.include_router(maintenance.router)
# Initialize database
db = Database(DB_PATH)


async def graceful_shutdown(sync_service: ScheduledSyncService):
    """Синхронизация при graceful shutdown."""
    logger.info("Получен сигнал завершения, выполняем синхронизацию...")
    
    if sync_service.change_tracker.has_changes():
        success = await sync_service.force_sync()
        if success:
            logger.info("Синхронизация при завершении завершена успешно")
        else:
            logger.error("Синхронизация при завершении не удалась")
    else:
        logger.info("Изменений не обнаружено, синхронизация не требуется")


async def main() -> None:
    """Точка входа: подготавливает схему БД и запускает polling."""
    # Сначала инициализируем БД
    await init_db.main()
    
    # Потом запускаем бота
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    
    
    # Запуск фоновой синхронизации
    sync_service = ScheduledSyncService()
    await sync_service.start()
    
    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Получен сигнал KeyboardInterrupt, завершаем работу...")
    finally:
        # Останавливаем фоновую синхронизацию
        await sync_service.stop()
        
        # Выполняем финальную синхронизацию
        await graceful_shutdown(sync_service)
        
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

