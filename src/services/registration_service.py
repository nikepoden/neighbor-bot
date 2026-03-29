"""Registration service for handling registration operations."""
from typing import Optional, Dict, Any, List
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from .registration_db import RegistrationDB
from .neighbor_service import NeighborService
from ..common.utils import normalize_fio_input, format_search_result
from ..common.logger import logger
from ..services.yandex_disk_service import DatabaseSyncService, yandex_sync_required

class RegistrationService:
    """Service for registration operations."""
    
    def __init__(self, db_path: str, ya_token: Optional[str] = None):
        self.db = RegistrationDB(db_path)
        self.sync_service = DatabaseSyncService(db_path, ya_token)
        self.neighbor_service = NeighborService(db=db_path, ya_token=ya_token, logger=logger)
    
    @yandex_sync_required()
    async def upsert_pending_registration(
        self,
        telegram_id: int,
        fio: Optional[str] = None,
        phone: Optional[str] = None,
        car_number: Optional[str] = None,
        apartment: Optional[str] = None,
        floor: Optional[str] = None,
        entrance: Optional[str] = None,
    ) -> None:
        """Save/update pending registration."""
        # Подготавливаем данные для вставки в базу данных через neighbor_service
        neighbor_data = self.neighbor_service.prepare_neighbor_data(
            fio or '',
            phone or '',
            car_number or '',
            apartment or '',
            floor or '',
            entrance or ''
        )
        
        await self.db.upsert_pending_registration(
            telegram_id=telegram_id,
            fio=neighbor_data['fio'],
            fio_normalized=neighbor_data['fio_normalized'],
            phone=neighbor_data['phone'],
            car_number=neighbor_data['car_number'],
            apartment=neighbor_data['apartment'],
            floor=neighbor_data['floor'],
            entrance=neighbor_data['entrance'],
        )
    @yandex_sync_required()
    async def approve_pending_registration(self, telegram_id: int) -> bool:
        """Approve pending registration and add user to system."""
        result = await self.db.approve_pending_registration(telegram_id)
        return result
    
    @yandex_sync_required()
    async def delete_pending_registration(self, telegram_id: int) -> bool:
        """Delete pending registration."""
        result = await self.db.delete_pending_registration(telegram_id)
        return result
    
    async def get_next_pending_registration(self) -> Optional[Dict[str, Any]]:
        """Get next pending registration."""
        return await self.db.get_next_pending_registration()
    
    async def send_next_pending(self, message: Message) -> None:
        """Send next pending registration to admin."""
        item = await self.get_next_pending_registration()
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
        await message.answer(format_search_result(item), reply_markup=keyboard, parse_mode="HTML")
