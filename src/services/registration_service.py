"""Registration service for handling registration operations."""
from typing import Optional, Dict, Any, List
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from .registration_db import RegistrationDB
from ..common.utils import normalize_fio_input, format_pending_item

class RegistrationService:
    """Service for registration operations."""
    
    def __init__(self, db_path: str):
        self.db = RegistrationDB(db_path)
    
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
        fio_normalized = normalize_fio_input(fio) if fio else None
        
        await self.db.upsert_pending_registration(
            telegram_id=telegram_id,
            fio=fio,
            fio_normalized=fio_normalized,
            phone=phone,
            car_number=car_number,
            apartment=apartment,
            floor=floor,
            entrance=entrance,
        )
    async def approve_pending_registration(self, telegram_id: int) -> bool:
        """Approve pending registration and add user to system."""
        return await self.db.approve_pending_registration(telegram_id)
    
    async def delete_pending_registration(self, telegram_id: int) -> bool:
        """Delete pending registration."""
        return await self.db.delete_pending_registration(telegram_id)
    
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
        await message.answer(format_pending_item(item), reply_markup=keyboard)
