"""Database layer for neighbor operations."""
import re
from typing import Any, Dict, List, Optional
import aiosqlite


class NeighborDB:
    """Database operations for neighbor management."""
    
    def __init__(self, db_path: str) -> None:
        """Initialize the neighbor database."""
        self.db_path = db_path

    async def add_neighbor_if_empty_test_data(
        self,
        *,
        fio: str,
        phone: str,
        car_number: str,
        apartment: str,
        floor: str,
        entrance: str,
    ) -> bool:
        """Add test data if neighbors table is empty."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(1) FROM neighbors;") as cursor:
                row = await cursor.fetchone()
                count = int(row[0]) if row else 0

            if count > 0:
                return False

            # Normalize FIO for search
            fio_normalized = fio.strip().lower()
            
            await db.execute(
                """
                INSERT INTO neighbors (fio, fio_normalized, phone, car_number, apartment, floor, entrance)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (fio, fio_normalized, phone, car_number, apartment, floor, entrance),
            )
            await db.commit()
            return True

    async def delete_neighbor_by_id(self, neighbor_id: int) -> bool:
        """Delete neighbor by ID. Returns True if something was deleted."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM neighbors WHERE id = ?;",
                (neighbor_id,),
            )
            await db.commit()
            return (cursor.rowcount or 0) > 0

    async def get_all_neighbors(self) -> List[Dict[str, Any]]:
        """Get all neighbors for debugging."""
        import logging
        logger = logging.getLogger("neighbor-bot")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT id, fio, fio_normalized, phone, car_number, apartment, floor, entrance FROM neighbors;"
            ) as cursor:
                rows = await cursor.fetchall()
                # Log all users for debugging
                for i, row in enumerate(rows):
                    logger.info(f"DEBUG_USER id={row['id']} fio='{row['fio']}' fio_normalized='{row['fio_normalized']}'")
                return [dict(r) for r in rows]