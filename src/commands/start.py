"""Start command handler."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..services.permissions_service import PermissionsService
from ..services.search_service import SearchService
from ..common.constants import DB_PATH, YA_TOKEN
from ..common.logger import logger
from ..common.utils import format_search_results
from .constants import ButtonNames

router = Router()


class SearchStates(StatesGroup):
    """Состояния для диалога поиска."""
    waiting_for_search_query = State()


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Создает основную клавиатуру с плитками."""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=ButtonNames.SEARCH_BY_CAR)
            ],
            [
                KeyboardButton(text=ButtonNames.SEARCH_BY_APARTMENT),
            ],
            [
                KeyboardButton(text=ButtonNames.SEARCH_BY_FIO)
            ],
            [
                KeyboardButton(text=ButtonNames.MY_DATA),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,  # Клавиатура всегда открыта
        input_field_placeholder="Выберите действие..."
    )
    return keyboard


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Отвечает на команду `/start` с инструкцией по использованию."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        # Требование: строго выводим указанную фразу.
        #await message.answer("Доступ ограничен. Обратитесь к администратору")
        await message.answer("Хотите зарегистрироваться? Введите /register")
        return

    await message.answer(
        "Привет! Я могу найти жильцов по номеру автомобиля, номеру квартиры или имени.\n\n"
        "Используйте команды:\n"
        "/car <номер авто>\n"
        "/apt <номер квартиры>\n"
        "/fio <имя>\n"
        "/mydata - показать и редактировать свои данные\n\n"
        #"Также можно отправить просто текст (бот попробует угадать).\n\n"
        "Или используйте кнопки меню ниже:",
        reply_markup=get_main_keyboard()
    )


@router.message(F.text == ButtonNames.SEARCH_BY_CAR)
async def btn_find_by_car(message: Message, state: FSMContext) -> None:
    """Обрабатывает нажатие кнопки 'Найти соседа по авто'."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="car")
    await message.answer("Введите номер автомобиля для поиска:")


@router.message(F.text == ButtonNames.SEARCH_BY_APARTMENT)
async def btn_find_by_apartment(message: Message, state: FSMContext) -> None:
    """Обрабатывает нажатие кнопки 'Найти соседа по квартире'."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="apartment")
    await message.answer("Введите номер квартиры для поиска:")


@router.message(F.text == ButtonNames.SEARCH_BY_FIO)
async def btn_find_by_fio(message: Message, state: FSMContext) -> None:
    """Обрабатывает нажатие кнопки 'Найти соседа по имени'."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="fio")
    await message.answer("Введите ФИО для поиска:")


@router.message(F.text == ButtonNames.MY_DATA)
async def btn_my_data(message: Message, state: FSMContext) -> None:
    """Обрабатывает нажатие кнопки 'Мои данные'."""
    # Импортируем здесь, чтобы избежать циклических импортов
    from .neighbor import cmd_mydata
    await cmd_mydata(message, state)


@router.message(SearchStates.waiting_for_search_query)
async def process_search_query(message: Message, state: FSMContext) -> None:
    """Обрабатывает поисковый запрос пользователя."""
    data = await state.get_data()
    search_type = data.get("search_type")
    query = message.text.strip()

    if not query:
        await message.answer("Пожалуйста, введите поисковый запрос:")
        return

    search_service = SearchService(DB_PATH)
    neighbors = []

    if search_type == "car":
        neighbors = await search_service.find_neighbors_by_car_number(query)
    elif search_type == "fio":
        neighbors = await search_service.find_neighbors_by_fio(query)
    elif search_type == "apartment":
        neighbors = await search_service.find_neighbors_by_apartment(query)

    if not neighbors:
        await message.answer(f"По запросу '{query}' ничего не найдено.")
    else:
        result_text = format_search_results(neighbors)
        await message.answer(result_text, parse_mode="HTML")

    await state.clear()
    await message.answer(
        "Выберите действие в меню...",
        reply_markup=get_main_keyboard()
    )
