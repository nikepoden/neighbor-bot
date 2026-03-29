"""Search command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from ..common.utils import parse_command_arg, format_search_results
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
    await message.answer(format_search_results(neighbors), parse_mode="HTML")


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
    await message.answer(format_search_results(neighbors), parse_mode="HTML")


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
    result_text = format_search_results(neighbors)
    
    # Создаем кнопки для управления пользователем
    keyboard = search_service.create_user_management_keyboard(neighbors[0]['id'])
    
    await message.answer(result_text, reply_markup=keyboard, parse_mode="HTML")


@router.message(Command("search"))
async def cmd_search(message: Message) -> None:
    """Search for neighbors by car number or apartment."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    
    # Проверяем, есть ли аргумент команды
    command_args = message.text.split(maxsplit=1)
    if len(command_args) < 2:
        await message.answer("Пожалуйста, укажите номер машины или квартиры для поиска.\nПример: /search А123ВС777 или /search 123")
        return
    
    search_query = command_args[1].strip()
    if not search_query:
        await message.answer("Пожалуйста, укажите номер машины или квартиры для поиска.\nПример: /search А123ВС777 или /search 123")
        return
    
    search_service = SearchService(DB_PATH)
    neighbors = await search_service.find_neighbors_by_car_number(search_query)
    
    if not neighbors:
        # Если не найдено по номеру машины, пробуем поиск по квартире
        neighbors = await search_service.find_neighbors_by_apartment(search_query)
    
    if not neighbors:
        await message.answer(f"По запросу '{search_query}' ничего не найдено.")
        return
    
    # Форматируем результаты
    result_text = format_search_results(neighbors)
    await message.answer(result_text, parse_mode="HTML")


@router.message(Command("fio"))
async def cmd_fio_search(message: Message) -> None:
    """Search for neighbors by FIO."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    
    # Проверяем, есть ли аргумент команды
    command_args = message.text.split(maxsplit=1)
    if len(command_args) < 2:
        await message.answer("Пожалуйста, укажите ФИО для поиска.\nПример: /fio Иванов")
        return
    
    fio_query = command_args[1].strip()
    if not fio_query:
        await message.answer("Пожалуйста, укажите ФИО для поиска.\nПример: /fio Иванов")
        return
    
    search_service = SearchService(DB_PATH)
    neighbors = await search_service.find_neighbors_by_fio(fio_query)
    
    if not neighbors:
        await message.answer(f"По запросу '{fio_query}' ничего не найдено.")
        return
    
    # Форматируем результаты
    result_text = format_search_results(neighbors)
    await message.answer(result_text, parse_mode="HTML")
