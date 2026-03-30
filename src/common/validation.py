"""Validation functions for neighbor data fields."""
import re
from typing import Optional


def validate_fio(value: str) -> str:
    """Validate FIO field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        return "ФИО не может быть пустым"
    
    value = value.strip()
    
    if len(value) < 2:
        return "ФИО должно содержать минимум 2 символа"
    
    if len(value) > 100:
        return "ФИО не может быть длиннее 100 символов"
    
    # Check for valid characters (letters, spaces, hyphens)
    if not re.match(r'^[a-zA-Zа-яА-ЯёЁ\s\-]+$', value):
        return "ФИО может содержать только буквы, пробелы и дефисы"
    
    return ""


def validate_phone(value: str) -> str:
    """Validate phone field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        #return "Телефон не может быть пустым"
        return ""

    value = value.strip()
    
    # Remove common separators for validation
    cleaned = re.sub(r'[\s\-\(\)\+]', '', value)
    
    if not cleaned.isdigit():
        return "Телефон может содержать только цифры, пробелы, дефисы, скобки и знак +"
    
    if len(cleaned) < 6:
        return "Телефон должен содержать минимум 6 цифр"
    
    if len(cleaned) > 15:
        return "Телефон не может быть длиннее 15 цифр"
    
    return ""


def validate_car_number(value: str) -> str:
    """Validate car number field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        #return "Номер автомобиля не может быть пустым"
        return ""
    
    value = value.strip()
    
    if len(value) < 4:
        return "Номер автомобиля должен содержать минимум 4 символа"
    
    if len(value) > 80:
        return "Номер автомобиля не может быть длиннее 80 символов"
    
    # Check for valid characters (letters, digits, spaces, hyphens, commas)
    if not re.match(r'^[a-zA-Z0-9\s\-\,]+$', value):
        return "Номер автомобиля может содержать только английские буквы, цифры, пробелы, дефисы и запятые"
    
    return ""


def validate_apartment(value: str) -> str:
    """Validate apartment field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        return "Номер квартиры не может быть пустым"
    
    value = value.strip()
    
    if len(value) > 10:
        return "Номер квартиры не может быть длиннее 10 символов"
    
    # Check for valid characters (letters, digits, spaces, hyphens)
    if not re.match(r'^[a-zA-Zа-яА-ЯёЁ0-9\s\-]+$', value):
        return "Номер квартиры может содержать только буквы, цифры, пробелы и дефисы"
    
    return ""


def validate_floor(value: str) -> str:
    """Validate floor field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        return "Этаж обязателен для заполнения"
    
    value = value.strip()
    
    if len(value) > 10:
        return "Этаж не может быть длиннее 10 символов"
    
    # Check for valid characters (letters, digits, spaces, hyphens)
    if not re.match(r'^[a-zA-Zа-яА-ЯёЁ0-9\s\-]+$', value):
        return "Этаж может содержать только буквы, цифры, пробелы и дефисы"
    
    return ""


def validate_entrance(value: str) -> str:
    """Validate entrance field.
    
    Returns:
        Empty string if valid, error message otherwise.
    """
    if not value or not value.strip():
        return "Подъезд обязателен для заполнения"
    
    value = value.strip()
    
    if len(value) > 10:
        return "Подъезд не может быть длиннее 10 символов"
    
    # Check for valid characters (letters, digits, spaces, hyphens)
    if not re.match(r'^[a-zA-Zа-яА-ЯёЁ0-9\s\-]+$', value):
        return "Подъезд может содержать только буквы, цифры, пробелы и дефисы"
    
    return ""


def validate_neighbor_data(
    fio: Optional[str] = None,
    phone: Optional[str] = None,
    car_number: Optional[str] = None,
    apartment: Optional[str] = None,
    floor: Optional[str] = None,
    entrance: Optional[str] = None,
) -> dict:
    """Validate all neighbor data fields.
    
    Returns:
        Dictionary with field names as keys and error messages as values.
        Empty dictionary if all fields are valid.
    """
    errors = {}
    
    if fio is not None:
        error = validate_fio(fio)
        if error:
            errors['fio'] = error
    
    if phone is not None:
        error = validate_phone(phone)
        if error:
            errors['phone'] = error
    
    if car_number is not None:
        error = validate_car_number(car_number)
        if error:
            errors['car_number'] = error
    
    if apartment is not None:
        error = validate_apartment(apartment)
        if error:
            errors['apartment'] = error
    
    if floor is not None:
        error = validate_floor(floor)
        if error:
            errors['floor'] = error
    
    if entrance is not None:
        error = validate_entrance(entrance)
        if error:
            errors['entrance'] = error
    
    return errors