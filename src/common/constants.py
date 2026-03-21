"""Application constants and configuration."""
import os

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "neighbors.db")
ADMIN_TELEGRAM_ID_RAW = os.getenv("ADMIN_TELEGRAM_ID")
ADMIN_TELEGRAM_ID = int(ADMIN_TELEGRAM_ID_RAW) if ADMIN_TELEGRAM_ID_RAW else 0

# Validation constants
MIN_PARTIAL_SEARCH_LENGTH = 3

# Yandex.Disk token
YA_TOKEN = os.getenv("YA_TOKEN")
