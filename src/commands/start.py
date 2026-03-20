"""Start command handler."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from ..services.user_service import UserService
from ..common.constants import DB_PATH

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Отвечает на команду `/start` с инструкцией по использованию."""
    user_service = UserService(DB_PATH)
    allowed = await user_service.is_user_allowed(message.from_user.id)
    if not allowed:
        # Требование: строго выводим указанную фразу.
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        await message.answer("Хотите зарегистрироваться? Введите /register")
        return

    await message.answer(
        "Привет! Я могу найти жильцов по номеру автомобиля или номеру квартиры.\n\n"
        "Используйте команды:\n"
        "/car <номер авто>\n"
        "/apt <номер квартиры>\n\n"
        "Также можно отправить просто текстом номер (бот попробует угадать)."
    )
