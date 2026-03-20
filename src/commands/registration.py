"""Registration command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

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
    from ..services.user_service import UserService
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
    from ..services.user_service import UserService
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
