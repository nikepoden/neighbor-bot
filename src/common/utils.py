"""Common utility functions."""
import re
from typing import Optional


def normalize_car_input(value: str) -> str:
    """Нормализует номер машины для поиска: убирает пробелы/все пробельные символы и приводит к нижнему регистру."""
    # Удаляем все пробельные символы (пробелы, табы, переносы строк) и приводим к lower.
    compact = re.sub(r"\s+", "", value or "")
    return compact.strip().lower()


def normalize_apartment_input(value: str) -> str:
    """Нормализует номер квартиры для поиска: trim и приведение к нижнему регистру."""
    return (value or "").strip().lower()


def normalize_fio_input(value: str) -> str:
    """Нормализует ФИО для поиска: trim и приведение к нижнему регистру."""
    return (value or "").strip().lower()


def _car_number_sql_normalized_expr(column_name: str = "car_number") -> str:
    """Формирует SQL-выражение для нормализации stored-номера авто (lower + удаление пробелов/переводов)."""
    # SQLite позволяет вкладывать REPLACE.
    # Нормализация в Python: lower + удаление любых whitespace символов.
    # Здесь убираем минимум самые частые разделители: пробел, таб, LF, CR.
    return (
        "lower("
        f"replace(replace(replace(replace({column_name}, ' ', ''), char(9), ''), "
        "char(10), ''), char(13), '')"
        ")"
    )


def parse_command_arg(text: str) -> str:
    """Извлекает аргумент из текста команды вида `/cmd arg`."""
    if not text:
        return ""
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        return ""
    # /cmd@BotName arg -> arg
    return parts[1].strip()


def _is_skip_value(text: str) -> bool:
    """Определяет, является ли значение командой пропуска."""
    v = (text or "").strip().lower()
    return v in {"пропустить", "skip", "/skip"}


def format_neighbors_list(neighbors: list[dict]) -> str:
    """Форматирует список найденных жильцов для ответа пользователю."""
    if not neighbors:
        return "Ничего не найдено."

    lines = []
    for n in neighbors:
        lines.append(
            "\n".join(
                [
                    f"ФИО: {n.get('fio','')}",
                    f"Телефон: {n.get('phone','')}",
                    f"Авто: {n.get('car_number','')}",
                    f"Квартира: {n.get('apartment','')}",
                    f"Этаж: {n.get('floor','')}",
                    f"Подъезд: {n.get('entrance','')}",
                ]
            )
        )
    return "Найдено:\n\n" + "\n\n".join(lines)


def format_pending_item(item: dict) -> str:
    """Форматирует заявку для показа администратору."""
    return (
        "Заявка на доступ:\n"
        f"telegram_id: {item.get('telegram_id')}\n"
        f"ФИО: {item.get('fio')}\n"
        f"Телефон: {item.get('phone')}\n"
        f"Авто: {item.get('car_number')}\n"
        f"Квартира: {item.get('apartment')}, этаж: {item.get('floor')}\n"
        f"Подъезд: {item.get('entrance')}\n"
        f"создано: {item.get('created_at')}"
    )