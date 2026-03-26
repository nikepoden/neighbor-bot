"""Neighbor command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from ..services.neighbor_service import NeighborService
from ..services.user_service import UserService
from ..services.registration_service import RegistrationService
from ..services.permissions_service import PermissionsService
from ..common.constants import DB_PATH, YA_TOKEN


router = Router()

@router.callback_query(F.data.startswith("delete_user:"))
async def cb_delete_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Удалить' на пользователе."""
    neighbor_service = NeighborService(ya_token=YA_TOKEN)
    user_id = callback.from_user.id
    permissions_service = PermissionsService()
    if not await permissions_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    neighbor_id_raw = (callback.data or "").split(":", 1)[1]
    neighbor_id_to_delete = int(neighbor_id_raw)

    ok = await neighbor_service.delete_neighbor_by_id(neighbor_id_to_delete)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь с ID {neighbor_id_to_delete} удален.")
    else:
        await callback.message.answer(f"Пользователь с ID {neighbor_id_to_delete} не найден.")


@router.callback_query(F.data.startswith("block_user:"))
async def cb_block_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Заблокировать' на пользователе."""
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN)
    user_id = callback.from_user.id
    permissions_service = PermissionsService()
    if not await permissions_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id_to_block = int(telegram_id_raw)

    ok = await user_service.block_user_by_telegram_id(telegram_id_to_block)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь с telegram_id {telegram_id_to_block} заблокирован.")
    else:
        await callback.message.answer(f"Пользователь с telegram_id {telegram_id_to_block} не найден.")
