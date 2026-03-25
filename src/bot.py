import logging
import os

from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from .commands import start, search, neighbor, registration, super_search
from .db import Database
from .common.constants import DB_PATH
from . import init_db

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения или .env файле.")

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger("neighbor-bot")

# Create main router and include all command routers
router = Router()
router.include_router(start.router)
router.include_router(search.router)
router.include_router(neighbor.router)
router.include_router(registration.router)
router.include_router(super_search.router)
# Initialize database
db = Database(DB_PATH)


async def main() -> None:
    """Точка входа: подготавливает схему БД и запускает polling."""
    # Сначала инициализируем БД
    await init_db.main()
    
    # Потом запускаем бота
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

