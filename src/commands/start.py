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

router = Router()


class SearchStates(StatesGroup):
    """Состояния для диалога поиска."""
    waiting_for_search_query = State()


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Создает основную клавиатуру с плитками."""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🔍 Найти соседа"),
                KeyboardButton(text="👤 Мои данные (профиль)"),
            ],
            [
                KeyboardButton(text="❌ Скрыть меню"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )
    return keyboard


def get_search_method_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру для выбора способа поиска."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚗 По номеру авто", callback_data="search_by_car"),
                InlineKeyboardButton(text="👤 По ФИО", callback_data="search_by_fio"),
            ],
            [
                InlineKeyboardButton(text="🏢 По номеру квартиры", callback_data="search_by_apartment"),
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"),
            ],
        ]
    )
    return keyboard


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Отвечает на команду `/start` с инструкцией по использованию."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        # Требование: строго выводим указанную фразу.
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        await message.answer("Хотите зарегистрироваться? Введите /register")
        return

    await message.answer(
        "Привет! Я могу найти жильцов по номеру автомобиля или номеру квартиры.\n\n"
        "Используйте команды:\n"
        "/car <номер авто>\n"
        "/apt <номер квартиры>\n"
        "/find <ФИО> (только для администраторов)\n"
        "/mydata - показать и редактировать свои данные\n\n"
        "Также можно отправить просто текстом номер (бот попробует угадать).\n\n"
        "Или используйте кнопки меню ниже:",
        reply_markup=get_main_keyboard()
    )


@router.message(F.text == "🔍 Найти соседа")
async def btn_find_neighbor(message: Message) -> None:
    """Обрабатывает нажатие кнопки 'Найти соседа'."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    await message.answer(
        "Выберите способ поиска:",
        reply_markup=get_search_method_keyboard()
    )


@router.message(F.text == "👤 Мои данные (профиль)")
async def btn_my_data(message: Message) -> None:
    """Обрабатывает нажатие кнопки 'Мои данные'."""
    # Импортируем здесь, чтобы избежать циклических импортов
    from .neighbor import cmd_mydata
    await cmd_mydata(message, state=None)


@router.message(F.text == "❌ Скрыть меню")
async def btn_hide_menu(message: Message) -> None:
    """Обрабатывает нажатие кнопки 'Скрыть меню'."""
    await message.answer(
        "Меню скрыто. Чтобы снова показать меню, введите /start",
        reply_markup=ReplyKeyboardRemove()
    )


@router.callback_query(F.data == "search_by_car")
async def cb_search_by_car(callback_query, state: FSMContext) -> None:
    """Обрабатывает выбор поиска по номеру авто."""
    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="car")
    await callback_query.message.answer("Введите номер автомобиля для поиска:")
    await callback_query.answer()


@router.callback_query(F.data == "search_by_fio")
async def cb_search_by_fio(callback_query, state: FSMContext) -> None:
    """Обрабатывает выбор поиска по ФИО."""
    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="fio")
    await callback_query.message.answer("Введите ФИО для поиска:")
    await callback_query.answer()


@router.callback_query(F.data == "search_by_apartment")
async def cb_search_by_apartment(callback_query, state: FSMContext) -> None:
    """Обрабатывает выбор поиска по номеру квартиры."""
    await state.set_state(SearchStates.waiting_for_search_query)
    await state.update_data(search_type="apartment")
    await callback_query.message.answer("Введите номер квартиры для поиска:")
    await callback_query.answer()


@router.callback_query(F.data == "back_to_main")
async def cb_back_to_main(callback_query, state: FSMContext) -> None:
    """Возвращает в главное меню."""
    await state.clear()
    await callback_query.message.answer(
        "Главное меню:",
        reply_markup=get_main_keyboard()
    )
    await callback_query.answer()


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
        "Что-нибудь еще?",
        reply_markup=get_main_keyboard()
    )
