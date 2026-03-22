import asyncio
import os

from dotenv import load_dotenv

from .db import Database
from .common.utils import normalize_car_input
from .services.user_service import UserService
from .services.neighbor_service import NeighborService
from .services.yandex_disk_service import DatabaseSyncService


load_dotenv()

DB_PATH = os.getenv("DB_PATH", "neighbors.db")


async def main() -> None:
    """Инициализирует SQLite: создаёт таблицы и добавляет тестовую запись."""
    # Initialize sync service
    ya_token = os.getenv("YA_TOKEN")
    sync_service = DatabaseSyncService(DB_PATH, ya_token)
    
    # Sync from Yandex.Disk on startup
    print("Попытка синхронизации с Yandex.Disk...")
    success = await sync_service.sync_from_disk()
    if success:
        print("Синхронизация с Yandex.Disk прошла успешно")
    else:
        print("Синхронизация с Yandex.Disk не удалась")
    
    db = Database(DB_PATH)
    await db.ensure_schema()

    # Добавляем тестовые данные, если таблица пустая.
    test_car_raw = "A123BC 77"
    neighbor_service = NeighborService()
    inserted = await neighbor_service.add_neighbor_if_empty_test_data(
        fio="Иванов Иван Иванович",
        phone="+79990001122",
        car_number=test_car_raw,
        apartment="12",
        floor="3",
        entrance="1",
    )

    # Добавляем админа в white-list, если задан его Telegram ID.
    admin_tg_id = os.getenv("ADMIN_TELEGRAM_ID")
    if admin_tg_id:
        user_service = UserService(DB_PATH)
        await user_service.add_allowed_user(int(admin_tg_id))
        print(f"Таблица allowed_users: добавлен admin_id={admin_tg_id}")
    else:
        print("ADMIN_TELEGRAM_ID не задан в .env (будет создана таблица, но без тестового admin).")

    if inserted:
        print(
            f"Тестовая запись neighbors добавлена. normalized_car={normalize_car_input(test_car_raw)}"
        )
    else:
        print("Тестовая запись neighbors не добавлялась: в таблице уже есть данные.")


if __name__ == "__main__":
    asyncio.run(main())

