"""Admin command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from ..services.admin_service import AdminService

router = Router()


@router.message(Command("pending"))
async def cmd_pending(message: Message) -> None:
    """Показывает первую по очереди заявку на регистрацию (только админ)."""
    admin_service = AdminService()
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    
    await admin_service.send_next_pending(message)


@router.message(Command("approve"))
async def cmd_approve(message: Message) -> None:
    """Одобряет заявку: добавляет user в `allowed_users` и удаляет заявку (только админ)."""
    admin_service = AdminService()
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else ""
    if not arg or not arg.isdigit():
        await message.answer("Использование: /approve <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await admin_service.approve_pending_registration(telegram_id)

    if ok:
        await message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")


@router.message(Command("reject"))
async def cmd_reject(message: Message) -> None:
    """Отклоняет заявку: удаляет запись из `pending_registrations` (только админ)."""
    admin_service = AdminService()
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else ""
    if not arg or not arg.isdigit():
        await message.answer("Использование: /reject <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await admin_service.delete_pending_registration(telegram_id)

    if ok:
        await message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена.")


@router.callback_query(F.data.startswith("reg_approve:"))
async def cb_reg_approve(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Принять' на заявке."""
    admin_service = AdminService()
    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await admin_service.approve_pending_registration(telegram_id)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")

    await admin_service.send_next_pending(callback.message)


@router.callback_query(F.data.startswith("reg_reject:"))
async def cb_reg_reject(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Отклонить' на заявке."""
    admin_service = AdminService()
    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await admin_service.delete_pending_registration(telegram_id)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена.")

    await admin_service.send_next_pending(callback.message)


@router.callback_query(F.data.startswith("delete_user:"))
async def cb_delete_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Удалить' на пользователе."""
    admin_service = AdminService()
    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    user_id_raw = (callback.data or "").split(":", 1)[1]
    user_id_to_delete = int(user_id_raw)

    ok = await admin_service.delete_neighbor_by_id(user_id_to_delete)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь с ID {user_id_to_delete} удален.")
    else:
        await callback.message.answer(f"Пользователь с ID {user_id_to_delete} не найден.")


@router.callback_query(F.data.startswith("block_user:"))
async def cb_block_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Заблокировать' на пользователе."""
    admin_service = AdminService()
    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    user_id_raw = (callback.data or "").split(":", 1)[1]
    user_id_to_block = int(user_id_raw)

    ok = await admin_service.block_user_by_id(user_id_to_block)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь с ID {user_id_to_block} заблокирован.")
    else:
        await callback.message.answer(f"Пользователь с ID {user_id_to_block} не найден.")
