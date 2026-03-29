"""Search command handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from ..common.utils import parse_command_arg, format_search_results
from ..services.search_service import SearchService
from ..services.permissions_service import PermissionsService
from ..common.constants import DB_PATH
from ..common.logger import logger

router = Router()


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message) -> None:
    """Обрабатывает обычный текст: пытается интерпретировать как квартиру или номер авто."""
    
    search_service = SearchService(DB_PATH)
    permissions_service = PermissionsService(DB_PATH)
    allowed = await permissions_service.is_user_allowed(message.from_user.id)
    if not allowed:
        return

    text = (message.text or "").strip()
    if not text:
        return

    # Heuristics: если есть буквы -> скорее всего авто, иначе -> квартира.
    if any(ch.isalpha() for ch in text):
        neighbors = await search_service.find_neighbors_by_car_number(text)
        await message.answer(format_search_results(neighbors), parse_mode="HTML")
        return

    neighbors = await search_service.find_neighbors_by_apartment(text)
    await message.answer(format_search_results(neighbors), parse_mode="HTML")

