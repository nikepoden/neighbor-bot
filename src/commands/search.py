"""Search command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from ..common.utils import parse_command_arg, format_neighbors_list
from ..services.search_service import SearchService
from ..services.permissions_service import PermissionsService
from ..common.constants import DB_PATH
from ..common.logger import logger

router = Router()

@router.message(Command("car"))
async def cmd_car(message: Message) -> None:
    """Обрабатывает команду `/car` и выполняет поиск по номеру авто."""
    search_service = SearchService(DB_PATH)
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        return

    car_arg = parse_command_arg(message.text or "")
    if not car_arg:
        await message.answer("Укажите номер авто: /car <номер>")
        return

    neighbors = await search_service.find_neighbors_by_car_number(car_arg)
    await message.answer(format_neighbors_list(neighbors))


@router.message(Command("apt"))
async def cmd_apt(message: Message) -> None:
    """Обрабатывает команду `/apt` и выполняет поиск по номеру квартиры."""
    search_service = SearchService(DB_PATH)
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        return

    apt_arg = parse_command_arg(message.text or "")
    if not apt_arg:
        await message.answer("Укажите номер квартиры: /apt <номер>")
        return

    neighbors = await search_service.find_neighbors_by_apartment(apt_arg)
    await message.answer(format_neighbors_list(neighbors))


@router.message(Command("find"))
async def cmd_find(message: Message) -> None:
    """Ищет пользователя по ФИО (только админ)."""
    search_service = SearchService(DB_PATH)
    permissions_service = PermissionsService(DB_PATH)
    if not await permissions_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    fio_arg = parse_command_arg(message.text or "")
    if not fio_arg:
        await message.answer("Использование: /find <ФИО>")
        return

    neighbors = await search_service.find_neighbors_by_fio(fio_arg)
    
    if not neighbors:
        await message.answer("Пользователь не найден.")
        return

    # Форматируем результат и добавляем кнопки управления
    result_text = format_neighbors_list(neighbors)
    
    # Создаем кнопки для управления пользователем
    keyboard = search_service.create_user_management_keyboard(neighbors[0]['id'])
    
    await message.answer(result_text, reply_markup=keyboard)
