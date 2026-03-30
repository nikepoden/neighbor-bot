import os
import sys

# Импортируем loguru logger
from .common.logger import logger

from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery, BotCommand, BotCommandScopeDefault
from aiogram.dispatcher.middlewares.base import BaseMiddleware
from dotenv import load_dotenv
import signal
import time

from .commands import start, search, neighbor, registration, super_search, maintenance
from .db import Database
from .common.constants import DB_PATH, YA_TOKEN
from . import init_db
from .services.scheduled_sync_service import ScheduledSyncService
from .middlewares.chat_member_middleware import ChatMemberMiddleware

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
#router.include_router(super_search.router)
router.include_router(maintenance.router)

# Initialize database
db = Database(DB_PATH)


# Middleware для логирования всех обращений к боту
class LoggingMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        """Middleware для логирования всех обращений к боту."""
        if hasattr(event, 'from_user'):
            user_info = f"{event.from_user.full_name} (@{event.from_user.username or 'no_username'}, ID: {event.from_user.id})"
            
            if hasattr(event, 'text'):
                message_text = event.text or event.caption or "[не текстовое сообщение]"
                logger.info(f"Пользователь {user_info} отправил сообщение: '{message_text}'")
            elif hasattr(event, 'data'):
                callback_data = event.data or "[no data]"
                logger.info(f"Пользователь {user_info} нажал кнопку с данными: '{callback_data}'")
        
        return await handler(event, data)




async def clear_main_menu(bot: Bot):
    # Эта команда отправляет в Telegram запрос на полную очистку меню
    await bot.delete_my_commands()
    print("Команды меню успешно удалены из Telegram!")

async def set_main_menu(bot: Bot):
    """Устанавливает главное меню бота (синяя кнопка Menu в Telegram).
    
    Команды обновляются у пользователей автоматически при следующем взаимодействии
    с ботом (не нужно перезаходить в бота). Обновление происходит в течение
    нескольких секунд после вызова set_my_commands.
    """
    main_menu_commands = [
        BotCommand(command="/car", description="Найти соседа по авто"),
        BotCommand(command="/fio", description="Найти соседа по имени"),
        BotCommand(command="/apt", description="Найти соседа по номеру квартиры"),
        BotCommand(command="/start", description="Запустить бота / Регистрация"),
        BotCommand(command="/mydata", description="Мои данные (профиль)"),
    ]
    
    await bot.set_my_commands(main_menu_commands, scope=BotCommandScopeDefault())
    logger.info("Главное меню бота успешно установлено")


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
    
    # Добавляем middleware для логирования
    logging_middleware = LoggingMiddleware()
    dp.message.middleware(logging_middleware)
    dp.callback_query.middleware(logging_middleware)
    
    # Добавляем middleware для проверки членства в чате
    chat_member_middleware = ChatMemberMiddleware(bot)
    dp.message.middleware(chat_member_middleware)
    dp.callback_query.middleware(chat_member_middleware)
    
    # Устанавливаем главное меню бота (синяя кнопка Menu)
    # Команды обновляются у пользователей автоматически при следующем взаимодействии с ботом
    #await set_main_menu(bot)
    await clear_main_menu(bot)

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

