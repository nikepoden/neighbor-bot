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
from ..common.logger import logger
from ..common.utils import format_search_result
from ..common.validation import validate_fio, validate_phone, validate_car_number, validate_apartment, validate_floor, validate_entrance

router = Router()


class EditNeighborStates(StatesGroup):
    """Состояния диалога редактирования данных соседа."""
    fio = State()
    phone = State()
    car_number = State()
    apartment = State()
    floor = State()
    entrance = State()


class AddNeighborStates(StatesGroup):
    """Состояния диалога добавления данных соседа."""
    fio = State()
    phone = State()
    car_number = State()
    apartment = State()
    floor = State()
    entrance = State()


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
                InlineKeyboardButton(text="Удалить данные", callback_data="delete_my_data"),
            ]#,
            #[
            #    InlineKeyboardButton(text="Завершить редактирование", callback_data="edit_done"),
            #]
        ]
    )


def _create_add_data_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру для выбора действия при отсутствии данных."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Добавить данные", callback_data="add_data_yes"),
                InlineKeyboardButton(text="Не сейчас", callback_data="add_data_no"),
            ]
        ]
    )


def _create_input_keyboard(field: str, mode: str = "add") -> InlineKeyboardMarkup:
    """Создает клавиатуру для ввода поля с кнопками пропуска/отмены."""
    if mode == "edit":
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Пустое значение", callback_data=f"skip_{field}"),
                    InlineKeyboardButton(text="Отмена", callback_data="cancel_edit"),
                ]
            ]
        )
    else:  # add mode
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Пропустить", callback_data=f"skip_{field}"),
                ]
            ]
        )

@router.message(Command("mydata"))
async def cmd_mydata(message: Message, state: FSMContext) -> None:
    """Показывает данные пользователя о себе или предлагает добавить новые данные."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    
    neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
    
    # Сначала получаем user_id по telegram_id
    user_id = await user_service.add_allowed_user(message.from_user.id)
    if not user_id:
        await message.answer("Вы не зарегистрированы в системе.")
        return
    
    # Получаем данные о соседе по user_id
    neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
    
    if not neighbor:
        # Предлагаем добавить данные с помощью кнопок
        await state.clear()
        await message.answer(
            "Ваши данные не найдены. Хотите добавить свою информацию?",
            reply_markup=_create_add_data_keyboard()
        )
        return
    
    # Отправляем данные с клавиатурой редактирования
    await message.answer(
        f"Ваши данные:\n\n{format_search_result(neighbor)}",
        reply_markup=_create_edit_keyboard(),
        parse_mode="HTML"
    )




@router.callback_query(F.data == "edit_fio")
async def cb_edit_fio(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование ФИО."""
    await state.set_state(EditNeighborStates.fio)
    await callback.message.answer("Введите новое ФИО (можно не полностью):")
    await callback.answer()


@router.callback_query(F.data == "edit_phone")
async def cb_edit_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование телефона."""
    await state.set_state(EditNeighborStates.phone)
    await callback.message.answer(
        "Введите новый телефон:",
        reply_markup=_create_input_keyboard("phone", mode="edit")
    )
    await callback.answer()


@router.callback_query(F.data == "edit_car")
async def cb_edit_car(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование номера авто."""
    await state.set_state(EditNeighborStates.car_number)
    await callback.message.answer(
        "Введите новый номер авто (английские буквы и цифры, например: А123ВС777). Можно вводить несколько номеров через запятую:",
        reply_markup=_create_input_keyboard("car_number", mode="edit")
    )
    await callback.answer()


@router.callback_query(F.data.startswith("skip_"))
async def cb_skip_field(callback: CallbackQuery, state: FSMContext) -> None:
    """Пропускает ввод поля (универсальный обработчик)."""
    # Извлекаем имя поля из callback_data
    field = callback.data.replace("skip_", "")
    current_state = await state.get_state()
    
    # Определяем состояние для редактирования и добавления
    edit_state_map = {
        "phone": EditNeighborStates.phone,
        "car_number": EditNeighborStates.car_number,
    }
    add_state_map = {
        "phone": AddNeighborStates.phone,
        "car_number": AddNeighborStates.car_number,
    }
    
    if current_state == edit_state_map.get(field):
        # Режим редактирования - обновляем данные с пустым значением
        permissions_service = PermissionsService(DB_PATH)
        allowed = await permissions_service.is_user_allowed(callback.from_user.id)
        if not allowed:
            await callback.answer("Доступ ограничен.", show_alert=True)
            return

        neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
        user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
        
        # Получаем user_id по telegram_id
        user_id = await user_service.add_allowed_user(callback.from_user.id)
        if not user_id:
            await callback.answer("Вы не зарегистрированы в системе.", show_alert=True)
            return
        
        # Обновляем данные с пустым значением
        success = await neighbor_service.update_neighbor_by_user_id(user_id, **{field: ""})
        
        if success:
            # Получаем обновленные данные
            updated_neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
            await callback.message.answer(
                f"Данные успешно обновлены!\n\n{format_search_result(updated_neighbor)}",
                reply_markup=_create_edit_keyboard(),
                parse_mode="HTML"
            )
        else:
            await callback.message.answer("Произошла ошибка при обновлении данных.")
        
        await state.set_state(None)
    elif current_state == add_state_map.get(field):
        # Режим добавления - сохраняем пустое значение и переходим к следующему полю
        await state.update_data(**{field: ""})
        
        # Определяем следующее состояние и клавиатуру
        next_state_map = {
            "phone": (AddNeighborStates.car_number, "car_number"),
            "car_number": (AddNeighborStates.apartment, "apartment"),
        }
        next_message_map = {
            "phone": "Введите номер автомобиля:",
            "car_number": "Введите номер квартиры:",
        }
        
        next_state, next_field = next_state_map.get(field, (None, None))
        next_message = next_message_map.get(field)
        
        if next_state and next_message:
            await state.set_state(next_state)
            # Всегда показываем клавиатуру с кнопкой "Пропустить" для полей, которые можно пропустить
            if next_field in ["phone", "car_number"]:
                await callback.message.answer(
                    next_message,
                    reply_markup=_create_input_keyboard(next_field, mode="add")
                )
            else:
                await callback.message.answer(next_message)
    
    await callback.answer()


@router.callback_query(F.data == "cancel_edit")
async def cb_cancel_edit(callback: CallbackQuery, state: FSMContext) -> None:
    """Отменяет редактирование."""
    await state.clear()
    await callback.message.answer("Редактирование отменено.")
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
    await callback.message.answer("Введите новый этаж:")
    await callback.answer()


@router.callback_query(F.data == "edit_entrance")
async def cb_edit_entrance(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает редактирование подъезда."""
    await state.set_state(EditNeighborStates.entrance)
    await callback.message.answer("Введите новый подъезд:")
    await callback.answer()


@router.callback_query(F.data == "edit_done")
async def cb_edit_done(callback: CallbackQuery, state: FSMContext) -> None:
    """Завершает редактирование."""
    await state.clear()
    await callback.message.answer("Редактирование завершено.")
    await callback.answer()


@router.callback_query(F.data == "delete_my_data")
async def cb_delete_my_data(callback: CallbackQuery, state: FSMContext) -> None:
    """Обрабатывает запрос на удаление данных пользователя."""
    await state.clear()
    
    # Создаем клавиатуру подтверждения
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Да, удалить", callback_data="confirm_delete_my_data"),
                InlineKeyboardButton(text="Отмена", callback_data="cancel_delete_my_data"),
            ]
        ]
    )
    
    await callback.message.answer(
        "Вы уверены, что хотите удалить все свои данные? Это действие нельзя отменить.",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data == "confirm_delete_my_data")
async def cb_confirm_delete_my_data(callback: CallbackQuery, state: FSMContext) -> None:
    """Подтверждает удаление данных пользователя."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(callback.from_user.id)
    if not allowed:
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
    
    # Получаем user_id по telegram_id
    user_id = await user_service.add_allowed_user(callback.from_user.id)
    if not user_id:
        await callback.answer("Вы не зарегистрированы в системе.", show_alert=True)
        return
    
    # Получаем данные о соседе по user_id
    neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
    if not neighbor:
        await callback.answer("Данные не найдены.", show_alert=True)
        return
    
    # Удаляем данные
    success = await neighbor_service.delete_neighbor_by_id(neighbor['id'])
    
    if success:
        await callback.message.answer("Ваши данные успешно удалены.")
    else:
        await callback.message.answer("Произошла ошибка при удалении данных.")
    
    await callback.answer()


@router.callback_query(F.data == "cancel_delete_my_data")
async def cb_cancel_delete_my_data(callback: CallbackQuery, state: FSMContext) -> None:
    """Отменяет удаление данных пользователя."""
    await callback.message.answer("Удаление данных отменено.")
    await callback.answer()


@router.callback_query(F.data == "add_data_yes")
async def cb_add_data_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Начинает процесс добавления данных."""
    await state.clear()
    await state.set_state(AddNeighborStates.fio)
    await callback.message.answer("Отлично! Давайте добавим вашу информацию.\nВведите ваше ФИО (можно не полностью):")
    await callback.answer()


@router.callback_query(F.data == "add_data_no")
async def cb_add_data_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Отменяет добавление данных."""
    await state.clear()
    await callback.message.answer("Хорошо! Если захотите добавить данные позже, используйте команду /mydata.")
    await callback.answer()


@router.message(EditNeighborStates.fio)
async def edit_fio(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового ФИО."""
    fio = message.text.strip()
    
    # Валидация ФИО
    error = validate_fio(fio)
    if error:
        await message.answer(f"{error}\nВведите ФИО (можно не полностью):")
        return
    
    await _update_user_data(message, state, fio=fio)


@router.message(EditNeighborStates.phone)
async def edit_phone(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового телефона."""
    phone = message.text.strip()
    
    # Валидация телефона
    error = validate_phone(phone)
    if error:
        await message.answer(
            f"{error}\nВведите телефон:",
            reply_markup=_create_input_keyboard("phone", mode="edit")
        )
        return
    
    await _update_user_data(message, state, phone=phone)


@router.message(EditNeighborStates.car_number)
async def edit_car_number(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового номера авто."""
    car_number = message.text.strip()
    
    # Валидация номера авто
    error = validate_car_number(car_number)
    if error:
        await message.answer(
            f"{error}\nВведите номер автомобиля (английские буквы и цифры, например: А123ВС777). Можно вводить несколько номеров через запятую:",
            reply_markup=_create_input_keyboard("car_number", mode="edit")
        )
        return
    
    await _update_user_data(message, state, car_number=car_number)


@router.message(EditNeighborStates.apartment)
async def edit_apartment(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового номера квартиры."""
    apartment = message.text.strip()
    
    # Валидация номера квартиры
    error = validate_apartment(apartment)
    if error:
        await message.answer(f"{error}\nВведите номер квартиры:")
        return
    
    await _update_user_data(message, state, apartment=apartment)


@router.message(EditNeighborStates.floor)
async def edit_floor(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового этажа."""
    text = message.text.strip()
    
    # Проверка на пропуск
    if text.lower() in {"пропустить", "skip"}:
        await _update_user_data(message, state, floor=None)
        return
    
    # Валидация этажа
    error = validate_floor(text)
    if error:
        await message.answer(f"{error}\nВведите этаж (или отправьте 'пропустить'):")
        return
    
    await _update_user_data(message, state, floor=text)


@router.message(EditNeighborStates.entrance)
async def edit_entrance(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод нового подъезда."""
    text = message.text.strip()
    
    # Проверка на пропуск
    if text.lower() in {"пропустить", "skip"}:
        await _update_user_data(message, state, entrance=None)
        return
    
    # Валидация подъезда
    error = validate_entrance(text)
    if error:
        await message.answer(f"{error}\nВведите подъезд (или отправьте 'пропустить'):")
        return
    
    await _update_user_data(message, state, entrance=text)


async def _update_user_data(message: Message, state: FSMContext, **kwargs) -> None:
    """Обновляет данные пользователя в базе данных."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
    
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
            f"Данные успешно обновлены!\n\n{format_search_result(updated_neighbor)}",
            reply_markup=_create_edit_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer("Произошла ошибка при обновлении данных.")
    
    # Возвращаемся к выбору поля для редактирования
    await state.set_state(None)


async def _save_neighbor_data(message: Message, state: FSMContext, data: dict) -> None:
    """Сохраняет данные соседа в базе данных."""
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
    
    # Получаем user_id по telegram_id
    user_id = await user_service.add_allowed_user(message.from_user.id)
    if not user_id:
        await message.answer("Вы не зарегистрированы в системе.")
        return
    
    # Сохраняем данные
    success = await neighbor_service.update_neighbor_by_user_id(
        user_id,
        fio=data.get("fio"),
        phone=data.get("phone"),
        car_number=data.get("car_number"),
        apartment=data.get("apartment"),
        floor=data.get("floor"),
        entrance=data.get("entrance")
    )
    
    if success:
        # Получаем сохраненные данные
        saved_neighbor = await neighbor_service.get_neighbor_by_user_id(user_id)
        await message.answer(
            f"Данные успешно сохранены!\n\n{format_search_result(saved_neighbor)}",
            reply_markup=_create_edit_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer("Произошла ошибка при сохранении данных.")
    
    # Очищаем состояние
    await state.clear()


@router.message(AddNeighborStates.fio)
async def add_fio(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод ФИО при добавлении данных."""
    fio = message.text.strip()
    
    # Валидация ФИО
    error = validate_fio(fio)
    if error:
        await message.answer(f"{error}\nВведите ФИО (можно не полностью):")
        return
    
    await state.update_data(fio=fio)
    await state.set_state(AddNeighborStates.phone)
    await message.answer(
        "Введите телефон:",
        reply_markup=_create_input_keyboard("phone", mode="add")
    )


@router.message(AddNeighborStates.phone)
async def add_phone(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод телефона при добавлении данных."""
    phone = message.text.strip()
    
    # Валидация телефона
    error = validate_phone(phone)
    if error:
        await message.answer(
            f"{error}\nВведите телефон:",
            reply_markup=_create_input_keyboard("phone", mode="add")
        )
        return
    
    await state.update_data(phone=phone)
    await state.set_state(AddNeighborStates.car_number)
    await message.answer(
        "Введите номер автомобиля (английские буквы и цифры, например: А123ВС777). Можно вводить несколько номеров через запятую:",
        reply_markup=_create_input_keyboard("car_number", mode="add")
    )


@router.message(AddNeighborStates.car_number)
async def add_car_number(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод номера авто при добавлении данных."""
    car_number = message.text.strip()
    
    # Валидация номера авто
    error = validate_car_number(car_number)
    if error:
        await message.answer(
            f"{error}\nВведите номер автомобиля (английские буквы и цифры, например: А123ВС777). Можно вводить несколько номеров через запятую:",
            reply_markup=_create_input_keyboard("car_number", mode="add")
        )
        return
    
    await state.update_data(car_number=car_number)
    await state.set_state(AddNeighborStates.apartment)
    await message.answer("Введите номер квартиры:")


@router.message(AddNeighborStates.apartment)
async def add_apartment(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод номера квартиры при добавлении данных."""
    apartment = message.text.strip()
    
    # Валидация номера квартиры
    error = validate_apartment(apartment)
    if error:
        await message.answer(f"{error}\nВведите номер квартиры:")
        return
    
    await state.update_data(apartment=apartment)
    await state.set_state(AddNeighborStates.floor)
    await message.answer("Введите этаж:")


@router.message(AddNeighborStates.floor)
async def add_floor(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод этажа при добавлении данных."""
    text = message.text.strip()
    
    # Валидация этажа
    error = validate_floor(text)
    if error:
        await message.answer(f"{error}\nВведите этаж:")
        return
    
    await state.update_data(floor=text)
    await state.set_state(AddNeighborStates.entrance)
    await message.answer("Введите подъезд:")


@router.message(AddNeighborStates.entrance)
async def add_entrance(message: Message, state: FSMContext) -> None:
    """Обрабатывает ввод подъезда при добавлении данных и сохраняет запись."""
    text = message.text.strip()
    
    # Валидация подъезда
    error = validate_entrance(text)
    if error:
        await message.answer(f"{error}\nВведите подъезд:")
        return
    
    entrance = text
    
    # Получаем все данные из состояния
    data = await state.get_data()
    data["entrance"] = entrance
    
    # Сохраняем данные
    await _save_neighbor_data(message, state, data)


@router.callback_query(F.data.startswith("delete_user:"))
async def cb_delete_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Удалить' на пользователе."""
    neighbor_service = NeighborService(ya_token=YA_TOKEN, logger=logger)
    user_id = callback.from_user.id
    permissions_service = PermissionsService(DB_PATH)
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
    user_service = UserService(DB_PATH, ya_token=YA_TOKEN, logger=logger)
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


