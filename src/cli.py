"""CLI-интерфейс для инструмента конфигурационного языка.

Принимает путь к входному и выходному файлу через
ключи командной строки.
"""

import argparse
import sys

from lark.exceptions import UnexpectedInput

from src import parse
from src.toml_gen import to_toml


def build_parser():
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description=(
            "Преобразование учебного конфигурационного "
            "языка (вариант 9) в TOML."
        )
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Путь к входному файлу.",
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Путь к выходному TOML-файлу.",
    )
    return parser


def read_source(path):
    """Читает входной файл в кодировке UTF-8."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        print(
            f"Ошибка: файл '{path}' не найден.",
            file=sys.stderr,
        )
        sys.exit(1)


def report_error(error):
    """Печатает сообщение об ошибке и завершает процесс."""
    if isinstance(error, UnexpectedInput):
        print(
            f"Синтаксическая ошибка: {error}",
            file=sys.stderr,
        )
    else:
        print(f"Ошибка: {error}", file=sys.stderr)
    sys.exit(1)


def write_result(path, text):
    """Записывает TOML в выходной файл."""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"Результат записан в '{path}'.")


def main():
    """Точка входа CLI.

    Использование:
        python -m src.cli --input FILE --output FILE
    """
    args = build_parser().parse_args()
    text = read_source(args.input)
    try:
        values = parse(text)
    except (UnexpectedInput, ValueError) as error:
        report_error(error)
    write_result(args.output, to_toml(values))


if __name__ == "__main__":
    main()
