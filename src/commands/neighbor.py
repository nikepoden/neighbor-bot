"""Neighbor command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from ..services.neighbor_service import NeighborService
from ..services.user_service import UserService
from ..services.registration_service import RegistrationService
from ..services.permissions_service import PermissionsService
from ..common.constants import DB_PATH, YA_TOKEN


router = Router()


class EditNeighborStates(StatesGroup):
    """Состояния диалога редактирования данных соседа."""
    fio = State()
    phone = State()
    car_number = State()
    apartment = State()
    floor = State()
    entrance = State()


def _format_neighbor_data(neighbor: dict) -> str:
    """Форматирует данные соседа для отображения."""
    if not neighbor:
        return "Данные не найдены"
    
    return (
        f"👤 <b>ФИО:</b> {neighbor.get('fio', 'Не указано')}\n"
        f"📞 <b>Телефон:</b> {neighbor.get('phone', 'Не указано')}\n"
        f"🚗 <b>Номер авто:</b> {neighbor.get('car_number', 'Не указано')}\n"
        f"🏢 <b>Квартира:</b> {neighbor.get('apartment', 'Не указано')}\n"
        f"этаж <b>Этаж:</b> {neighbor.get('floor', 'Не указано')}\n"
        f"🚪 <b>Подъезд:</b> {neighbor.get('entrance', 'Не указано')}"
    )


def _create_edit_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру для редактирования данных."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Изменить ФИО", callback_data="edit_fio"),
                InlineKeyboardButton(text="Изменить телефон", callback_data="edit_phone"),
            ],
            [
                InlineKeyboardButton(text="Изменить авто", callback_data="edit_car"),
                InlineKeyboardButton(text="Изменить квартиру", callback_data="edit_apartment"),
            ],
            [
                InlineKeyboardButton(text="Изменить этаж", callback_data="edit_floor"),
                InlineKeyboardButton(text="Изменить подъезд", callback_data="edit_entrance"),
            ],
            [
                InlineKeyboardButton(text="Завершить редактирование", callback_data="edit_done"),
            ]
        ]
    )

@router.message(Command("mydata"))
async def cmd_mydata(message: Message) -> None:
    """Показывает данные пользователя о себе."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    neighbor_service = NeighborService(ya_token=YA_TOKEN)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN)
    
    # Сначала получаем user_id по telegram_id
    user_id = await user_service.add_allowed_user(message.from_user.id)
    if not user_id:
        await message.answer("Вы не зарегистрированы в системе.")
        return
    
    # Получаем данные о соседе по user_id
    neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
    
    if not neighbor:
        await message.answer("Ваши данные не найдены. Обратитесь к администратору для регистрации.")
        return
    
    # Отправляем данные с клавиатурой редактирования
    await message.answer(
        f"Ваши данные:\n\n{_format_neighbor_data(neighbor)}",
        reply_markup=_create_edit_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("editdata"))
async def cmd_editdata(message: Message, state: FSMContext) -> None:
    """Начинает процесс редактирования данных."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    await state.clear()
    await message.answer(
        "Выберите, что хотите изменить:",
        reply_markup=_create_edit_keyboard()
    )


@router.callback_query(F.data == "edit_fio")
async def cb_edit_fio(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование ФИО."""
    await state.set_state(EditNeighborStates.fio)
    await callback.message.answer("Введите новое ФИО:")
    await callback.answer()


@router.callback_query(F.data == "edit_phone")
async def cb_edit_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование телефона."""
    await state.set_state(EditNeighborStates.phone)
    await callback.message.answer("Введите новый телефон:")
    await callback.answer()


@router.callback_query(F.data == "edit_car")
async def cb_edit_car(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование номера авто."""
    await state.set_state(EditNeighborStates.car_number)
    await callback.message.answer("Введите новый номер авто:")
    await callback.answer()


@router.callback_query(F.data == "edit_apartment")
async def cb_edit_apartment(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование квартиры."""
    await state.set_state(EditNeighborStates.apartment)
    await callback.message.answer("Введите новый номер квартиры:")
    await callback.answer()


@router.callback_query(F.data == "edit_floor")
async def cb_edit_floor(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование этажа."""
    await state.set_state(EditNeighborStates.floor)
    await callback.message.answer("Введите новый этаж (или отправьте 'пропустить'):")
    await callback.answer()


@router.callback_query(F.data == "edit_entrance")
async def cb_edit_entrance(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование подъезда."""
    await state.set_state(EditNeighborStates.entrance)
    await callback.message.answer("Введите новый подъезд (или отправьте 'пропустить'):")
    await callback.answer()


@router.callback_query(F.data == "edit_done")
async def cb_edit_done(callback: CallbackQuery, state: FSMContext) -> None:
    """Завершает редактирование."""
    await state.clear()
    await callback.message.answer("Редактирование завершено.")
    await callback.answer()


@router.message(EditNeighborStates.fio)
async def edit_fio(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового ФИО."""
    fio = message.text.strip()
    if not fio:
        await message.answer("ФИО не может быть пустым. Введите ФИО:")
        return
    
    await _update_user_data(message, state, fio=fio)


@router.message(EditNeighborStates.phone)
async def edit_phone(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового телефона."""
    phone = message.text.strip()
    if not phone:
        await message.answer("Телефон не может быть пустым. Введите телефон:")
        return
    
    await _update_user_data(message, state, phone=phone)


@router.message(EditNeighborStates.car_number)
async def edit_car_number(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового номера авто."""
    car_number = message.text.strip()
    if not car_number:
        await message.answer("Номер авто не может быть пустым. Введите номер автомобиля:")
        return
    
    await _update_user_data(message, state, car_number=car_number)


@router.message(EditNeighborStates.apartment)
async def edit_apartment(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового номера квартиры."""
    apartment = message.text.strip()
    if not apartment:
        await message.answer("Номер квартиры не может быть пустым. Введите номер квартиры:")
        return
    
    await _update_user_data(message, state, apartment=apartment)


@router.message(EditNeighborStates.floor)
async def edit_floor(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового этажа."""
    text = message.text.strip()
    floor = None if text.lower() in {"пропустить", "skip"} else text
    
    await _update_user_data(message, state, floor=floor)


@router.message(EditNeighborStates.entrance)
async def edit_entrance(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового подъезда."""
    text = message.text.strip()
    entrance = None if text.lower() in {"пропустить", "skip"} else text
    
    await _update_user_data(message, state, entrance=entrance)


async def _update_user_data(message: Message, state: FSMContext, **kwargs) -> None:
    """Обновляет данные пользователя в базе данных."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    neighbor_service = NeighborService(ya_token=YA_TOKEN)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN)
    
    # Получаем user_id по telegram_id
    user_id = await user_service.add_allowed_user(message.from_user.id)
    if not user_id:
        await message.answer("Вы не зарегистрированы в системе.")
        return
    
    # Обновляем данные
    success = await neighbor_service.update_neighbor_by_user_id(user_id, **kwargs)
    
    if success:
        # Получаем обновленные данные
        updated_neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
        await message.answer(
            f"Данные успешно обновлены!\n\n{_format_neighbor_data(updated_neighbor)}",
            reply_markup=_create_edit_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer("Произошла ошибка при обновлении данных.")
    
    # Возвращаемся к выбору поля для редактирования
    await state.set_state(None)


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
