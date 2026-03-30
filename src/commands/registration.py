"""Registration command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from ..services.registration_service import RegistrationService
from ..common.constants import DB_PATH, YA_TOKEN
from ..common.logger import logger
from .start import get_main_keyboard

router = Router()


@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext) -> None:
    """Запускает регистрацию нового пользователя."""
    registration_service = RegistrationService(DB_PATH, YA_TOKEN)
    
    # Проверяем, можно ли зарегистрировать пользователя
    error = await registration_service.check_can_register(message.from_user.id)
    if error:
        await message.answer(error)
        return
    
    # Добавляем пользователя в allowed_users
    success = await registration_service.add_user_to_allowed(message.from_user.id)
    if not success:
        await message.answer("Произошла ошибка при регистрации. Попробуйте позже.")
        return
    
    await state.clear()
    await message.answer(
        "✅ Регистрация завершена! Теперь давайте добавим информацию о вас.\n\n"
        "Введите ваше ФИО:",
        reply_markup=get_main_keyboard()
    )
    from .neighbor import AddNeighborStates
    await state.set_state(AddNeighborStates.fio)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отменяет регистрацию, если пользователь был в диалоге."""
    await state.clear()
    await message.answer("Диалог регистрации отменён.")
