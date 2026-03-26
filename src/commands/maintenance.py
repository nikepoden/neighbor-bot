from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
import logging

from ..services.permissions_service import PermissionsService
from ..services.scheduled_sync_service import ScheduledSyncService
from ..common.constants import DB_PATH

logger = logging.getLogger("neighbor-bot")
router = Router()

@router.message(Command("sync"))
async def cmd_sync(message: Message):
    """Принудительная синхронизация с Yandex.Disk."""
    permissions_service = PermissionsService(DB_PATH)
    if not await permissions_service.is_admin_user_id(message.from_user.id):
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
    permissions_service = PermissionsService(DB_PATH)
    if not await permissions_service.is_admin_user_id(message.from_user.id):
        await message.answer("У вас нет прав на выполнение этой команды.")
        return
    
    sync_service = ScheduledSyncService()
    status = sync_service.get_status()
    
    await message.answer(
        f"📊 Накоплено изменений: {status['changes_count']}\n"
        f"⏰ Интервал синхронизации: {status['interval']}\n"
        f"🕒 Последняя синхронизация: {status['last_sync_time']}\n"
        f"⏳ До следующей синхронизации: {status['time_until_next_sync']}"
    )
