"""Application constants and configuration."""
import os

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
BOT_ID = BOT_TOKEN.split(":")[0] if BOT_TOKEN else None
DB_PATH = os.getenv("DB_PATH", "neighbors.db")
ADMIN_TELEGRAM_ID_RAW = os.getenv("ADMIN_TELEGRAM_ID")
ADMIN_TELEGRAM_ID = int(ADMIN_TELEGRAM_ID_RAW) if ADMIN_TELEGRAM_ID_RAW else 0

# Validation constants
MIN_PARTIAL_SEARCH_LENGTH = 3

# Yandex.Disk token
YA_TOKEN = os.getenv("YA_TOKEN")
# Yandex.Disk file name
YA_DB_FILE = os.getenv("YA_DB_FILE", "backup")

# Settings
SET_SYNC_DB_ON_EVENT = os.getenv("SET_SYNC_DB_ON_EVENT", "True").lower() == "true"
SET_SYNC_DB_ON_SCHEDULE = os.getenv("SET_SYNC_DB_ON_SCHEDULE", "False").lower() == "true"
SET_SYNC_DB_SCHEDULE = int(os.getenv("SET_SYNC_DB_SCHEDULE", "900"))  # По умолчанию 15 минут

# Main chat ID for access control
MAIN_CHAT_ID_RAW = os.getenv("MAIN_CHAT_ID")
MAIN_CHAT_ID = int(MAIN_CHAT_ID_RAW) if MAIN_CHAT_ID_RAW else 0
