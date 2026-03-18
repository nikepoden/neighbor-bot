import logging
import os
from typing import List

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

from db import Database, normalize_car_input, normalize_apartment_input


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "neighbors.db")

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения или .env файле.")


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("neighbor-bot")

router = Router()
db = Database(DB_PATH)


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
    if not await ensure_user_allowed(message):
        return

    await message.answer(
        "Привет! Я могу найти жильцов по номеру автомобиля или номеру квартиры.\n\n"
        "Используйте команды:\n"
        "/car <номер авто>\n"
        "/apt <номер квартиры>\n\n"
        "Также можно отправить просто текстом номер (бот попробует угадать)."
    )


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
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

