#!/bin/sh
set -e

# Скрипт для локального деплоя через Docker Compose.
docker compose up -d --build
docker compose ps
