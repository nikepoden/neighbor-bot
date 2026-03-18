"""
Небольшой wrapper для локального запуска бота.

Весь код находится в `src/bot.py`, чтобы проект был модульным.
"""

import asyncio

from src.bot import main


if __name__ == "__main__":
    asyncio.run(main())

