# Local deployment (Docker Desktop)

1. Создайте файл `.env` в корне репозитория по аналогии с `deploy/local/.env.example`.
2. (Важно) В корне есть файлы `init_db.py` и `bot.py`, но это тонкие обёртки: реальная логика находится в `src/`.
2. Выполните:
   - PowerShell: `.\deploy\local\deploy.ps1`
   - Bash/Git Bash: `sh ./deploy/local/deploy.sh`

