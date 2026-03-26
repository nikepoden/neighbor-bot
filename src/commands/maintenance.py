from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from ..services.user_service import UserService
from ..services.scheduled_sync_service import ScheduledSyncService
from ..common.constants import DB_PATH

router = Router()

@router.message(Command("sync"))
async def cmd_sync(message: Message):
    """Принудительная синхронизация с Yandex.Disk."""
    user_service = UserService(DB_PATH)
    if not await user_service.is_allowed_user(message.from_user.id):
        await message.answer("У вас нет прав на выполнение этой команды.")
        return
    
    # Логируем вызов команды
    logger.info(f"Пользователь {message.from_user.username} ({message.from_user.id}) вызвал команду /sync")
    
    sync_service = ScheduledSyncService()
    success = await sync_service.force_sync()
    
    if success:
        await message.answer("✅ Синхронизация завершена успешно")
        logger.info("Синхронизация завершена успешно")
    else:
        if not sync_service.change_tracker.can_sync_now():
            await message.answer("❌ Синхронизация уже была выполнена недавно. Подождите 1 минуту.")
        else:
            await message.answer("❌ Синхронизация не удалась")
            logger.error("Синхронизация не удалась")

@router.message(Command("status"))
async def cmd_status(message: Message):
    """Показать статус изменений, интервал и время последней синхронизации."""
    user_service = UserService(DB_PATH)
    if not await user_service.is_allowed_user(message.from_user.id):
        await message.answer("У вас нет прав на выполнение этой команды.")
        return
    
    sync_service = ScheduledSyncService()
    status = sync_service.get_status()
    
    await message.answer(
        f"📊 Накоплено изменений: {status['changes_count']}\n"
        f"⏰ Интервал синхронизации: {status['interval']}\n"
        f"🕒 Последняя синхронизация: {status['last_sync_time']}"
    )