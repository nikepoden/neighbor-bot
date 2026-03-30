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


def normalize_floor_input(value: str) -> str:
    """Нормализует этаж для поиска: trim и приведение к нижнему регистру."""
    return (value or "").strip().lower()


def normalize_entrance_input(value: str) -> str:
    """Нормализует подъезд для поиска: trim и приведение к нижнему регистру."""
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


def format_search_results(neighbors: list) -> str:
    """Форматирует результаты поиска для отображения (несколько соседей)."""
    if not neighbors:
        return "По вашему запросу ничего не найдено."
    
    result = f"Найдено {len(neighbors)} результатов:\n\n"
    for i, neighbor in enumerate(neighbors, 1):
        formatted = format_search_result(neighbor)
        # Добавляем номер перед каждым результатом, отступы для остальных строк
        lines = formatted.split('\n')
        result += f"{i}. {lines[0]}\n"
        for line in lines[1:]:
            result += f"   {line}\n"
        result += "\n"
    return result


def format_search_result(neighbor: dict) -> str:
    """Форматирует результат поиска для отображения (один сосед)."""
    fio = neighbor.get('fio', '-')
    telegram_id = neighbor.get('telegram_id')
    
    # Если есть telegram_id, делаем имя кликабельной ссылкой
    if telegram_id:
        fio_display = f'<a href="tg://user?id={telegram_id}">{fio}</a>'
    else:
        fio_display = fio
    
    return (
        f"👤 <b>{fio_display}</b>\n"
        f"📞 {neighbor.get('phone', '-')}\n"
        f"🏢 кв.{neighbor.get('apartment', '-')} (п.{neighbor.get('entrance', '-')}, эт.{neighbor.get('floor', '-')})\n"
        f"🚗 {neighbor.get('car_number', '-')}"
    )
