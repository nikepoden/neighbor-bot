"""Registration command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from ..services.admin_service import AdminService
from ..services.user_service import UserService
from ..services.registration_service import RegistrationService
from ..common.constants import DB_PATH

router = Router()


class RegisterStates(StatesGroup):
    """Состояния диалога регистрации нового пользователя."""
    fio = State()
    phone = State()
    car_number = State()
    apartment = State()
    floor = State()
    entrance = State()


def _is_skip_value(text: str) -> bool:
    """Определяет, является ли значение командой пропуска."""
    v = (text or "").strip().lower()
    return v in {"пропустить", "skip", "/skip"}


@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext) -> None:
    """Запускает регистрацию нового пользователя (если его нет в allowed_users)."""
    user_service = UserService(DB_PATH)
    allowed = await user_service.is_user_allowed(message.from_user.id)
    if allowed:
        await message.answer("Вы уже зарегистрированы и имеете доступ.")
        return

    await state.clear()
    await state.set_state(RegisterStates.fio)
    await message.answer("Введите ваше ФИО:")


@router.message(RegisterStates.fio)
async def reg_fio(message: Message, state: FSMContext) -> None:
    """Сохраняет ФИО в состояние регистрации."""
    fio = (message.text or "").strip()
    if not fio:
        await message.answer("ФИО не может быть пустым. Введите ФИО:")
        return
    await state.update_data(fio=fio)
    await state.set_state(RegisterStates.phone)
    await message.answer("Введите телефон:")


@router.message(RegisterStates.phone)
async def reg_phone(message: Message, state: FSMContext) -> None:
    """Сохраняет телефон в состояние регистрации."""
    phone = (message.text or "").strip()
    if not phone:
        await message.answer("Телефон не может быть пустым. Введите телефон:")
        return
    await state.update_data(phone=phone)
    await state.set_state(RegisterStates.car_number)
    await message.answer("Введите номер автомобиля:")


@router.message(RegisterStates.car_number)
async def reg_car_number(message: Message, state: FSMContext) -> None:
    """Сохраняет номер автомобиля в состояние регистрации."""
    car_number = (message.text or "").strip()
    if not car_number:
        await message.answer("Номер авто не может быть пустым. Введите номер автомобиля:")
        return
    await state.update_data(car_number=car_number)
    await state.set_state(RegisterStates.apartment)
    await message.answer("Введите номер квартиры:")


@router.message(RegisterStates.apartment)
async def reg_apartment(message: Message, state: FSMContext) -> None:
    """Сохраняет номер квартиры в состояние регистрации."""
    apartment = (message.text or "").strip()
    if not apartment:
        await message.answer("Номер квартиры не может быть пустым. Введите номер квартиры:")
        return
    await state.update_data(apartment=apartment)
    await state.set_state(RegisterStates.floor)
    await message.answer("Введите этаж (или отправьте 'пропустить'):")


@router.message(RegisterStates.floor)
async def reg_floor(message: Message, state: FSMContext) -> None:
    """Сохраняет этаж в состояние регистрации (или NULL, если пропущено)."""
    text = message.text or ""
    floor = None if _is_skip_value(text) else text.strip()
    await state.update_data(floor=floor)
    await state.set_state(RegisterStates.entrance)
    await message.answer("Введите подъезд (или отправьте 'пропустить'):")


@router.message(RegisterStates.entrance)
async def reg_entrance(message: Message, state: FSMContext) -> None:
    """Завершает регистрацию: сохраняет заявку в SQLite."""
    registration_service = RegistrationService(DB_PATH)
    text = message.text or ""
    entrance = None if _is_skip_value(text) else text.strip()

    data = await state.get_data()
    telegram_id = message.from_user.id

    await registration_service.upsert_pending_registration(
        telegram_id=telegram_id,
        fio=data.get("fio"),
        phone=data.get("phone"),
        car_number=data.get("car_number"),
        apartment=data.get("apartment"),
        floor=data.get("floor"),
        entrance=entrance,
    )

    await state.clear()

    await message.answer(
        "Спасибо! Ваша заявка принята. Администратор добавит вас в белый список."
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отменяет регистрацию, если пользователь был в диалоге."""
    await state.clear()
    await message.answer("Диалог регистрации отменён.")


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message) -> None:
    """Обрабатывает обычный текст: пытается интерпретировать как квартиру или номер авто."""
    
    user_service = UserService(DB_PATH)
    allowed = await user_service.is_user_allowed(message.from_user.id)
    if not allowed:
        return

    text = (message.text or "").strip()
    if not text:
        return

    # Heuristics: если есть буквы -> скорее всего авто, иначе -> квартира.
    if any(ch.isalpha() for ch in text):
        neighbors = await registration_service.find_neighbors_by_car_number(text)
        await message.answer(registration_service.format_neighbors_list(neighbors))
        return

    neighbors = await registration_service.find_neighbors_by_apartment(text)
    await message.answer(registration_service.format_neighbors_list(neighbors))



# approval flow
@router.message(Command("pending"))
async def cmd_pending(message: Message) -> None:
    """Показывает первую по очереди заявку на регистрацию (только админ)."""
    admin_service = AdminService()
    registration_service = RegistrationService(DB_PATH)
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    
    await registration_service.send_next_pending(message)


@router.message(Command("approve"))
async def cmd_approve(message: Message) -> None:
    """Одобряет заявку: добавляет user в `allowed_users` и удаляет заявку (только админ)."""
    admin_service = AdminService()
    registration_service = RegistrationService(DB_PATH)
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else ""
    if not arg or not arg.isdigit():
        await message.answer("Использование: /approve <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await registration_service.approve_pending_registration(telegram_id)

    if ok:
        await message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")


@router.message(Command("reject"))
async def cmd_reject(message: Message) -> None:
    """Отклоняет заявку: удаляет запись из `pending_registrations` (только админ)."""
    admin_service = AdminService()
    registration_service = RegistrationService(DB_PATH)
    if not await admin_service.is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else ""
    if not arg or not arg.isdigit():
        await message.answer("Использование: /reject <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await registration_service.delete_pending_registration(telegram_id)

    if ok:
        await message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена.")


@router.callback_query(F.data.startswith("reg_approve:"))
async def cb_reg_approve(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Принять' на заявке."""
    admin_service = AdminService()
    registration_service = RegistrationService(DB_PATH)

    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await registration_service.approve_pending_registration(telegram_id)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")

    await registration_service.send_next_pending(callback.message)


@router.callback_query(F.data.startswith("reg_reject:"))
async def cb_reg_reject(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Отклонить' на заявке."""
    admin_service = AdminService()
    registration_service = RegistrationService(DB_PATH)
    user_id = callback.from_user.id
    if not await admin_service.is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await registration_service.delete_pending_registration(telegram_id)
    await callback.answer("Готово")
    
    if ok:
        await callback.message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена.")

    await registration_service.send_next_pending(callback.message)
