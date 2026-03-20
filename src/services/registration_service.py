"""Registration service for handling registration operations."""
from typing import Optional, Dict, Any, List
from aiogram.fsm.context import FSMContext

from .registration_db import RegistrationDB
from ..common.utils import normalize_fio_input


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
