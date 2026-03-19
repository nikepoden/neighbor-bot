import logging
import os
from typing import List

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

from .db import Database, normalize_apartment_input, normalize_car_input


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "neighbors.db")
ADMIN_TELEGRAM_ID_RAW = os.getenv("ADMIN_TELEGRAM_ID")
ADMIN_TELEGRAM_ID = int(ADMIN_TELEGRAM_ID_RAW) if ADMIN_TELEGRAM_ID_RAW else 0

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения или .env файле.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("neighbor-bot")

router = Router()
db = Database(DB_PATH)


class RegisterStates(StatesGroup):
    """Состояния диалога регистрации нового пользователя."""

    fio = State()
    phone = State()
    car_number = State()
    apartment = State()
    floor = State()
    entrance = State()


def format_neighbors_list(neighbors: List[dict]) -> str:
    """Форматирует список найденных жильцов для ответа пользователю."""
    if not neighbors:
        return "Ничего не найдено."

    lines = []
    for n in neighbors:
        lines.append(
            "\n".join(
                [
                    f"ФИО: {n.get('fio','')}",
                    f"Телефон: {n.get('phone','')}",
                    f"Авто: {n.get('car_number','')}",
                    f"Квартира: {n.get('apartment','')}",
                    f"Этаж: {n.get('floor','')}",
                    f"Подъезд: {n.get('entrance','')}",
                ]
            )
        )
    return "Найдено:\n\n" + "\n\n".join(lines)


async def ensure_user_allowed(message: Message) -> bool:
    """Проверяет белый список и при необходимости отвечает пользователю."""
    allowed = await db.is_user_allowed(message.from_user.id)
    if not allowed:
        logger.warning(
            "DENIED user_id=%s username=%s chat_id=%s text=%r",
            message.from_user.id,
            message.from_user.username,
            message.chat.id,
            (message.text or ""),
        )
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return False
    return True


def is_admin(message: Message) -> bool:
    """Проверяет, что команда пришла от администратора."""
    return bool(ADMIN_TELEGRAM_ID) and message.from_user.id == ADMIN_TELEGRAM_ID


def is_admin_user_id(user_id: int) -> bool:
    """Проверяет Telegram ID на принадлежность к администратору."""
    return bool(ADMIN_TELEGRAM_ID) and user_id == ADMIN_TELEGRAM_ID


def format_pending_item(it: dict) -> str:
    """Форматирует заявку для показа администратору."""
    return (
        "Заявка на доступ:\n"
        f"telegram_id: {it.get('telegram_id')}\n"
        f"ФИО: {it.get('fio')}\n"
        f"Телефон: {it.get('phone')}\n"
        f"Авто: {it.get('car_number')}\n"
        f"Квартира: {it.get('apartment')}, этаж: {it.get('floor')}\n"
        f"Подъезд: {it.get('entrance')}\n"
        f"создано: {it.get('created_at')}"
    )


async def send_next_pending(message: Message) -> None:
    """Показывает первую по очереди заявку с кнопками администратору."""
    item = await db.get_next_pending_registration()
    if not item:
        await message.answer("Заявок на регистрацию нет.")
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Принять",
                    callback_data=f"reg_approve:{item['telegram_id']}",
                ),
                InlineKeyboardButton(
                    text="Отклонить",
                    callback_data=f"reg_reject:{item['telegram_id']}",
                ),
            ]
        ]
    )
    await message.answer(format_pending_item(item), reply_markup=keyboard)


def parse_command_arg(text: str) -> str:
    """Извлекает аргумент из текста команды вида `/cmd arg`."""
    if not text:
        return ""
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        return ""
    # /cmd@BotName arg -> arg
    return parts[1].strip()


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Отвечает на команду `/start` с инструкцией по использованию."""
    allowed = await db.is_user_allowed(message.from_user.id)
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


@router.message(Command("register"))
async def cmd_register(message: Message, state: FSMContext) -> None:
    """Запускает регистрацию нового пользователя (если его нет в allowed_users)."""
    allowed = await db.is_user_allowed(message.from_user.id)
    if allowed:
        await message.answer("Вы уже зарегистрированы и имеете доступ.")
        return

    await state.clear()
    await state.set_state(RegisterStates.fio)
    logger.info(
        "REG_REQUEST user_id=%s username=%s chat_id=%s",
        message.from_user.id,
        message.from_user.username,
        message.chat.id,
    )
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


def _is_skip_value(text: str) -> bool:
    """Определяет, является ли значение командой пропуска."""
    v = (text or "").strip().lower()
    return v in {"пропустить", "skip", "/skip"}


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
    text = message.text or ""
    entrance = None if _is_skip_value(text) else text.strip()

    data = await state.get_data()
    telegram_id = message.from_user.id

    await db.upsert_pending_registration(
        telegram_id=telegram_id,
        fio=data.get("fio"),
        phone=data.get("phone"),
        car_number=data.get("car_number"),
        apartment=data.get("apartment"),
        floor=data.get("floor"),
        entrance=entrance,
    )

    await state.clear()

    logger.info(
        "REG_SUBMIT user_id=%s car=%s apt=%s",
        telegram_id,
        normalize_car_input(data.get("car_number", "")),
        normalize_apartment_input(data.get("apartment", "")),
    )

    await message.answer(
        "Спасибо! Ваша заявка принята. Администратор добавит вас в белый список."
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отменяет регистрацию, если пользователь был в диалоге."""
    await state.clear()
    await message.answer("Диалог регистрации отменён.")


@router.message(Command("pending"))
async def cmd_pending(message: Message) -> None:
    """Показывает первую по очереди заявку на регистрацию (только админ)."""
    if not is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return
    await send_next_pending(message)


@router.callback_query(F.data.startswith("reg_approve:"))
async def cb_reg_approve(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Принять' на заявке."""
    user_id = callback.from_user.id
    if not is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await db.approve_pending_registration(telegram_id)
    logger.info("ADMIN_APPROVE admin_id=%s target_id=%s ok=%s", user_id, telegram_id, ok)

    await callback.answer("Готово")
    if ok:
        await callback.message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")

    await send_next_pending(callback.message)


@router.callback_query(F.data.startswith("reg_reject:"))
async def cb_reg_reject(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Отклонить' на заявке."""
    user_id = callback.from_user.id
    if not is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    telegram_id_raw = (callback.data or "").split(":", 1)[1]
    telegram_id = int(telegram_id_raw)

    ok = await db.delete_pending_registration(telegram_id)
    logger.info("ADMIN_REJECT admin_id=%s target_id=%s ok=%s", user_id, telegram_id, ok)

    await callback.answer("Готово")
    if ok:
        await callback.message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await callback.message.answer(f"Заявка {telegram_id} не найдена.")

    await send_next_pending(callback.message)


@router.message(Command("approve"))
async def cmd_approve(message: Message) -> None:
    """Одобряет заявку: добавляет user в `allowed_users` и удаляет заявку (только админ)."""
    if not is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = parse_command_arg(message.text or "")
    if not arg or not arg.isdigit():
        await message.answer("Использование: /approve <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await db.approve_pending_registration(telegram_id)
    logger.info("ADMIN_APPROVE admin_id=%s target_id=%s ok=%s", message.from_user.id, telegram_id, ok)

    if ok:
        await message.answer(f"Пользователь {telegram_id} одобрен. Доступ предоставлен.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена (или уже одобрена).")


@router.message(Command("reject"))
async def cmd_reject(message: Message) -> None:
    """Отклоняет заявку: удаляет запись из `pending_registrations` (только админ)."""
    if not is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    arg = parse_command_arg(message.text or "")
    if not arg or not arg.isdigit():
        await message.answer("Использование: /reject <telegram_id>")
        return

    telegram_id = int(arg)
    ok = await db.delete_pending_registration(telegram_id)
    logger.info("ADMIN_REJECT admin_id=%s target_id=%s ok=%s", message.from_user.id, telegram_id, ok)

    if ok:
        await message.answer(f"Заявка {telegram_id} удалена.")
    else:
        await message.answer(f"Заявка {telegram_id} не найдена.")


@router.message(Command("car"))
async def cmd_car(message: Message) -> None:
    """Обрабатывает команду `/car` и выполняет поиск по номеру авто."""
    if not await ensure_user_allowed(message):
        return

    car_arg = parse_command_arg(message.text or "")
    if not car_arg:
        await message.answer("Укажите номер авто: /car <номер>")
        return

    normalized = normalize_car_input(car_arg)
    logger.info(
        "SEARCH car user_id=%s username=%s chat_id=%s raw=%r normalized=%r",
        message.from_user.id,
        message.from_user.username,
        message.chat.id,
        car_arg,
        normalized,
    )

    neighbors = await db.find_neighbors_by_car_number(car_arg)
    await message.answer(format_neighbors_list(neighbors))


@router.message(Command("apt"))
async def cmd_apt(message: Message) -> None:
    """Обрабатывает команду `/apt` и выполняет поиск по номеру квартиры."""
    if not await ensure_user_allowed(message):
        return

    apt_arg = parse_command_arg(message.text or "")
    if not apt_arg:
        await message.answer("Укажите номер квартиры: /apt <номер>")
        return

    normalized = normalize_apartment_input(apt_arg)
    logger.info(
        "SEARCH apt user_id=%s username=%s chat_id=%s raw=%r normalized=%r",
        message.from_user.id,
        message.from_user.username,
        message.chat.id,
        apt_arg,
        normalized,
    )

    neighbors = await db.find_neighbors_by_apartment(apt_arg)
    await message.answer(format_neighbors_list(neighbors))


@router.message(Command("find"))
async def cmd_find(message: Message) -> None:
    """Ищет пользователя по ФИО (только админ)."""
    if not is_admin(message):
        await message.answer("Доступ ограничен. Обратитесь к администратору")
        return

    fio_arg = parse_command_arg(message.text or "")
    if not fio_arg:
        await message.answer("Использование: /find <ФИО>")
        return

    logger.info("FIND_USER admin_id=%s fio_arg=%r", message.from_user.id, fio_arg)

    # Поиск по ФИО
    neighbors = await db.find_neighbors_by_fio(fio_arg)
    logger.info("FIND_USER_RESULT admin_id=%s fio_arg=%r found=%d", message.from_user.id, fio_arg, len(neighbors))
    
    if not neighbors:
        # Для отладки: покажем всех пользователей
        all_users = await db.get_all_neighbors()
        logger.info("DEBUG_ALL_USERS count=%d", len(all_users))
        for user in all_users:
            logger.info("DEBUG_USER id=%s fio=%r", user.get('id'), user.get('fio'))
        
        await message.answer("Пользователь не найден.")
        return

    # Форматируем результат и добавляем кнопки управления
    result_text = format_neighbors_list(neighbors)
    
    # Создаем кнопки для управления пользователем
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Удалить",
                    callback_data=f"delete_user:{neighbors[0]['id']}",
                ),
                InlineKeyboardButton(
                    text="Заблокировать",
                    callback_data=f"block_user:{neighbors[0]['id']}",
                ),
            ]
        ]
    )
    
    await message.answer(result_text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("delete_user:"))
async def cb_delete_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Удалить' на пользователе."""
    user_id = callback.from_user.id
    if not is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    user_id_raw = (callback.data or "").split(":", 1)[1]
    user_id_to_delete = int(user_id_raw)

    ok = await db.delete_neighbor_by_id(user_id_to_delete)
    logger.info("ADMIN_DELETE_USER admin_id=%s target_id=%s ok=%s", user_id, user_id_to_delete, ok)

    await callback.answer("Готово")
    if ok:
        await callback.message.answer(f"Пользователь с ID {user_id_to_delete} удален.")
    else:
        await callback.message.answer(f"Пользователь с ID {user_id_to_delete} не найден.")


@router.callback_query(F.data.startswith("block_user:"))
async def cb_block_user(callback: CallbackQuery) -> None:
    """Обрабатывает нажатие админа 'Заблокировать' на пользователе."""
    user_id = callback.from_user.id
    if not is_admin_user_id(user_id):
        await callback.answer("Доступ ограничен.", show_alert=True)
        return

    user_id_raw = (callback.data or "").split(":", 1)[1]
    user_id_to_block = int(user_id_raw)

    ok = await db.block_user_by_id(user_id_to_block)
    logger.info("ADMIN_BLOCK_USER admin_id=%s target_id=%s ok=%s", user_id, user_id_to_block, ok)

    await callback.answer("Готово")
    if ok:
        await callback.message.answer(f"Пользователь с ID {user_id_to_block} заблокирован.")
    else:
        await callback.message.answer(f"Пользователь с ID {user_id_to_block} не найден.")


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message) -> None:
    """Обрабатывает обычный текст: пытается интерпретировать как квартиру или номер авто."""
    if not await ensure_user_allowed(message):
        return

    text = (message.text or "").strip()
    if not text:
        return

    # Heuristics: если есть буквы -> скорее всего авто, иначе -> квартира.
    if any(ch.isalpha() for ch in text):
        logger.info(
            "SEARCH car (auto) user_id=%s chat_id=%s raw=%r normalized=%r",
            message.from_user.id,
            message.chat.id,
            text,
            normalize_car_input(text),
        )
        neighbors = await db.find_neighbors_by_car_number(text)
        await message.answer(format_neighbors_list(neighbors))
        return

    logger.info(
        "SEARCH apt (auto) user_id=%s chat_id=%s raw=%r normalized=%r",
        message.from_user.id,
        message.chat.id,
        text,
        normalize_apartment_input(text),
    )
    neighbors = await db.find_neighbors_by_apartment(text)
    await message.answer(format_neighbors_list(neighbors))


async def main() -> None:
    """Точка входа: подготавливает схему БД и запускает polling."""
    await db.ensure_schema()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

