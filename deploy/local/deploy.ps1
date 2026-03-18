$ErrorActionPreference = "Stop"

param(
    [string]$ProjectDir = (Split-Path -Parent $MyInvocation.MyCommand.Path)
)

# Скрипт для локального деплоя через Docker Desktop.
# Важно: запускайте из корня репозитория или передавайте ProjectDir.

Set-Location $ProjectDir

docker compose up -d --build
docker compose ps
