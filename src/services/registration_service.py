"""Registration service for handling registration-related business logic."""
from typing import Optional, Dict, Any, List
from aiogram.fsm.context import FSMContext

from ..db import Database
from ..common.utils import normalize_car_input, normalize_apartment_input, format_neighbors_list


class RegistrationService:
    """Service for registration operations."""
    
    def __init__(self, db: Optional[Database] = None):
        from ..common.constants import DB_PATH
        self.db = db or Database(DB_PATH)
    
    async def is_user_allowed(self, telegram_id: int) -> bool:
        """Check if user is allowed."""
        return await self.db.is_user_allowed(telegram_id)
    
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
        await self.db.upsert_pending_registration(
            telegram_id=telegram_id,
            fio=fio,
            phone=phone,
            car_number=car_number,
            apartment=apartment,
            floor=floor,
            entrance=entrance,
        )
    
    async def find_neighbors_by_car_number(self, car_number_input: str) -> List[Dict[str, Any]]:
        """Search neighbors by car number."""
        return await self.db.find_neighbors_by_car_number(car_number_input)
    
    async def find_neighbors_by_apartment(self, apartment_input: str) -> List[Dict[str, Any]]:
        """Search neighbors by apartment number."""
        return await self.db.find_neighbors_by_apartment(apartment_input)
    
    def format_neighbors_list(self, neighbors: List[Dict[str, Any]]) -> str:
        """Format neighbors list for display."""
        return format_neighbors_list(neighbors)