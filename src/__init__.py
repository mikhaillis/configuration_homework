"""
Парсер учебного конфигурационного языка (Вариант №9).

Преобразует текст из учебного конфигурационного языка в TOML.
Используется библиотека lark для синтаксического разбора.
"""

import math

from lark import Lark, Transformer, exceptions


GRAMMAR = r"""
    start: statement*

    ?statement: const_decl
              | value

    const_decl: "var" NAME value ";"

    ?value: number
          | array
          | const_expr

    number: BINARY_NUMBER
    array: "(" value ("," value)* ","? ")"

    const_expr: "@{" expr "}"

    ?expr: expr "+" term       -> add
         | expr "-" term       -> sub
         | term

    ?term: term "*" factor     -> mul
         | term "/" factor     -> div
         | factor

    ?factor: "sqrt" "(" expr ")"  -> sqrt_func
           | "(" expr ")"
           | number
           | signed_number
           | NAME                 -> var_ref

    signed_number: SIGNED_NUMBER

    NAME: /[_A-Z][_a-zA-Z0-9]*/
    BINARY_NUMBER: /0[bB][01]+/
    SIGNED_NUMBER: /[+-]?\d+(\.\d*)?/

    LINE_COMMENT: /#[^\n]*/
    BLOCK_COMMENT: /\{\{!--[\s\S]*?--\}\}/

    %import common.WS
    %ignore WS
    %ignore LINE_COMMENT
    %ignore BLOCK_COMMENT
"""

_ZERO = 0


def _as_number(value):
    """Проверяет, что операнд выражения является числом."""
    if isinstance(value, bool) or not isinstance(
        value, (int, float)
    ):
        raise ValueError("Ожидалось число")
    return value


class ConfigTransformer(Transformer):
    """Преобразует дерево разбора в Python-объекты."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, items):
        """Возвращает список значений верхнего уровня."""
        results = []
        for item in items:
            if item is not None:
                results.append(item)
        return results

    def const_decl(self, items):
        """Объявление константы: var ИМЯ значение;"""
        name = str(items[0])
        val = items[1]
        self.constants[name] = val
        return None

    def number(self, items):
        """Двоичное число 0b... → целое."""
        return int(str(items[0]), 2)

    def array(self, items):
        """Массив значений."""
        return list(items)

    def const_expr(self, items):
        """Вычисление константного выражения @{...}."""
        return items[0]

    def add(self, items):
        """Сложение."""
        return _as_number(items[0]) + _as_number(items[1])

    def sub(self, items):
        """Вычитание."""
        return _as_number(items[0]) - _as_number(items[1])

    def mul(self, items):
        """Умножение."""
        return _as_number(items[0]) * _as_number(items[1])

    def div(self, items):
        """Деление."""
        left = _as_number(items[0])
        right = _as_number(items[1])
        if right == _ZERO:
            raise ValueError("Деление на ноль")
        return left / right

    def sqrt_func(self, items):
        """Функция sqrt()."""
        value = _as_number(items[0])
        if value < _ZERO:
            raise ValueError(
                "Корень из отрицательного числа"
            )
        return math.sqrt(value)

    def var_ref(self, items):
        """Ссылка на константу."""
        name = str(items[0])
        if name not in self.constants:
            raise ValueError(
                f"Неизвестная константа: {name}"
            )
        return self.constants[name]

    def signed_number(self, items):
        """Числовой литерал в выражении."""
        val = float(str(items[0]))
        if val == int(val):
            return int(val)
        return val


def parse(text):
    """Разбирает текст на учебном конфигурационном языке.

    Args:
        text: Входной текст на учебном конфигурационном
              языке.

    Returns:
        Список разобранных значений верхнего уровня.

    Raises:
        lark.exceptions.UnexpectedInput: При синтаксической
            ошибке.
        ValueError: При ошибке вычисления константы.
    """
    parser = Lark(GRAMMAR, parser="earley")
    transformer = ConfigTransformer()
    try:
        tree = parser.parse(text)
        return transformer.transform(tree)
    except exceptions.VisitError as error:
        raise error.orig_exc from error
