"""
Генератор TOML из разобранных значений.

Преобразует Python-объекты (числа, массивы)
в корректный TOML-формат.
"""


def _format_value(value, indent=0):
    """Форматирует значение в TOML-формат.

    Args:
        value: Значение для форматирования (int, float
               или list).
        indent: Уровень вложенности для отступов.

    Returns:
        Строковое представление значения в TOML.
    """
    if isinstance(value, list):
        if not value:
            return "[]"
        parts = [_format_value(v, indent + 1) for v in value]
        return "[" + ", ".join(parts) + "]"
    if isinstance(value, float):
        if value == int(value):
            return str(int(value))
        return str(value)
    return str(value)


def to_toml(values):
    """Преобразует список значений в TOML-текст.

    Значения верхнего уровня записываются как
    ключи value_0, value_1, ...

    Args:
        values: Список значений (результат parse()).

    Returns:
        Строка с TOML-представлением.
    """
    lines = []
    for i, val in enumerate(values):
        key = f"value_{i}"
        formatted = _format_value(val)
        lines.append(f"{key} = {formatted}")
    return "\n".join(lines) + "\n" if lines else ""
