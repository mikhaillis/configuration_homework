"""
Тесты для парсера и генератора TOML.

Покрывают все конструкции учебного конфигурационного
языка: комментарии, числа, массивы, константы,
выражения, вложенность.
"""

import subprocess
import sys
from pathlib import Path

import pytest
from lark.exceptions import UnexpectedInput

from src import parse
from src.toml_gen import to_toml


class TestNumbers:
    """Тесты двоичных чисел."""

    def test_binary_zero(self):
        """Число 0b0 → 0."""
        result = parse("0b0")
        assert result == [0]

    def test_binary_simple(self):
        """Число 0b1010 → 10."""
        result = parse("0b1010")
        assert result == [10]

    def test_binary_uppercase(self):
        """Число 0B1111 → 15."""
        result = parse("0B1111")
        assert result == [15]

    def test_binary_long(self):
        """Число 0b11111111 → 255."""
        result = parse("0b11111111")
        assert result == [255]

    def test_binary_one(self):
        """Число 0b1 → 1."""
        result = parse("0b1")
        assert result == [1]


class TestArrays:
    """Тесты массивов."""

    def test_single_element(self):
        """Массив из одного элемента."""
        result = parse("(0b1)")
        assert result == [[1]]

    def test_multiple_elements(self):
        """Массив из нескольких элементов."""
        result = parse("(0b1, 0b10, 0b11)")
        assert result == [[1, 2, 3]]

    def test_trailing_comma(self):
        """Массив с завершающей запятой."""
        result = parse("(0b1, 0b10,)")
        assert result == [[1, 2]]

    def test_nested_arrays(self):
        """Вложенные массивы."""
        result = parse("((0b1, 0b10), (0b11,))")
        assert result == [[[1, 2], [3]]]

    def test_deeply_nested(self):
        """Глубоко вложенные массивы."""
        result = parse("((( 0b1 ),),)")
        assert result == [[[[1]]]]


class TestComments:
    """Тесты комментариев."""

    def test_line_comment(self):
        """Однострочный комментарий игнорируется."""
        result = parse("# Это комментарий\n0b1")
        assert result == [1]

    def test_block_comment(self):
        """Многострочный комментарий игнорируется."""
        text = "{{!-- Это\nмногострочный\nкомментарий --}}\n0b1"
        result = parse(text)
        assert result == [1]

    def test_comment_between_values(self):
        """Комментарий между значениями."""
        text = "0b1\n# комментарий\n0b10"
        result = parse(text)
        assert result == [1, 2]

    def test_block_comment_inline(self):
        """Блочный комментарий в одну строку."""
        text = "{{!-- x --}} 0b11"
        result = parse(text)
        assert result == [3]


class TestConstants:
    """Тесты объявления и использования констант."""

    def test_declare_and_use(self):
        """Объявление и вычисление константы."""
        text = "var X 0b1010; @{X}"
        result = parse(text)
        assert result == [10]

    def test_multiple_constants(self):
        """Несколько констант."""
        text = "var A 0b1; var B 0b10; @{A + B}"
        result = parse(text)
        assert result == [3]

    def test_constant_in_array(self):
        """Константа внутри массива."""
        text = "var V 0b100; (@{V}, 0b1)"
        result = parse(text)
        assert result == [[4, 1]]

    def test_unknown_constant(self):
        """Неизвестная константа вызывает ошибку."""
        with pytest.raises(ValueError, match="Неизвестная константа"):
            parse("@{UNKNOWN}")

    def test_array_constant(self):
        """Константа может хранить массив."""
        text = "var ITEMS (0b1, 0b10); @{ITEMS}"
        result = parse(text)
        assert result == [[1, 2]]

    def test_constant_with_underscore(self):
        """Имя константы с подчёркиванием."""
        text = "var _VAL 0b111; @{_VAL}"
        result = parse(text)
        assert result == [7]


class TestExpressions:
    """Тесты арифметических выражений."""

    def test_addition(self):
        """Сложение."""
        text = "var A 0b10; @{A + 3}"
        result = parse(text)
        assert result == [5]

    def test_subtraction(self):
        """Вычитание."""
        text = "var A 0b1010; @{A - 2}"
        result = parse(text)
        assert result == [8]

    def test_multiplication(self):
        """Умножение."""
        text = "var A 0b11; @{A * 4}"
        result = parse(text)
        assert result == [12]

    def test_division(self):
        """Деление."""
        text = "var A 0b1010; @{A / 2}"
        result = parse(text)
        assert result == [5.0]

    def test_sqrt(self):
        """Функция sqrt."""
        text = "@{sqrt(16)}"
        result = parse(text)
        assert result == [4.0]

    def test_complex_expression(self):
        """Составное выражение."""
        text = "var X 0b100; @{X * 2 + 1}"
        result = parse(text)
        assert result == [9]

    def test_parenthesized_expression(self):
        """Выражение в скобках."""
        text = "var X 0b10; @{(X + 3) * 2}"
        result = parse(text)
        assert result == [10]

    def test_binary_in_expression(self):
        """Двоичное число внутри выражения."""
        result = parse("@{0b1010 + 0b1}")
        assert result == [11]

    def test_nested_sqrt(self):
        """Вложенный вызов sqrt."""
        result = parse("@{sqrt(sqrt(0b10000))}")
        assert result == [2.0]

    def test_division_by_zero(self):
        """Деление на ноль вызывает ошибку."""
        with pytest.raises(ValueError, match="Деление на ноль"):
            parse("@{1 / 0}")

    def test_sqrt_negative(self):
        """Корень из отрицательного — ошибка."""
        with pytest.raises(ValueError, match="отрицательного"):
            parse("@{sqrt(-1)}")

    def test_array_in_arithmetic(self):
        """Арифметика над массивом — ошибка."""
        text = "var ITEMS (0b1,); @{ITEMS + 1}"
        with pytest.raises(ValueError, match="Ожидалось число"):
            parse(text)


class TestSyntaxErrors:
    """Тесты на обнаружение синтаксических ошибок."""

    def test_unclosed_array(self):
        """Незакрытый массив."""
        with pytest.raises(UnexpectedInput):
            parse("(0b1, 0b10")

    def test_invalid_number(self):
        """Некорректное число."""
        with pytest.raises(UnexpectedInput):
            parse("0b2")

    def test_decimal_at_top_level(self):
        """На верхнем уровне число только двоичное."""
        with pytest.raises(UnexpectedInput):
            parse("42")

    def test_invalid_binary_in_expression(self):
        """Цифра 2 в двоичном литерале недопустима."""
        with pytest.raises(UnexpectedInput):
            parse("@{0b2}")

    def test_missing_semicolon(self):
        """Пропущена точка с запятой."""
        with pytest.raises(UnexpectedInput):
            parse("var X 0b1 0b10")

    def test_unclosed_block_comment(self):
        """Незакрытый блочный комментарий."""
        with pytest.raises(UnexpectedInput):
            parse("{{!-- незакрытый комментарий")


class TestTomlGeneration:
    """Тесты генерации TOML."""

    def test_single_number(self):
        """Одно число → TOML."""
        toml = to_toml([42])
        assert toml == "value_0 = 42\n"

    def test_array_toml(self):
        """Массив → TOML."""
        toml = to_toml([[1, 2, 3]])
        assert toml == "value_0 = [1, 2, 3]\n"

    def test_nested_array_toml(self):
        """Вложенный массив → TOML."""
        toml = to_toml([[[1, 2], [3]]])
        assert toml == "value_0 = [[1, 2], [3]]\n"

    def test_multiple_values(self):
        """Несколько значений → TOML."""
        toml = to_toml([1, [2, 3]])
        lines = toml.strip().split("\n")
        assert lines[0] == "value_0 = 1"
        assert lines[1] == "value_1 = [2, 3]"

    def test_empty(self):
        """Пустой вход → пустой TOML."""
        toml = to_toml([])
        assert toml == ""

    def test_float_value(self):
        """Дробное значение → TOML."""
        toml = to_toml([3.14])
        assert toml == "value_0 = 3.14\n"


class TestExamples:
    """Примеры конфигураций из разных предметных областей."""

    def _check(self, name):
        """Сверяет разбор примера с эталонным TOML."""
        base = Path(__file__).resolve().parents[1] / "examples"
        source = base / f"{name}.txt"
        expected = base / f"{name}.toml"
        text = source.read_text(encoding="utf-8")
        target = expected.read_text(encoding="utf-8")
        assert to_toml(parse(text)) == target

    def test_network(self):
        """Сетевые настройки маршрутизатора."""
        self._check("network_config")

    def test_image(self):
        """Параметры обработки изображений."""
        self._check("image_processing")

    def test_schedule(self):
        """Параметры учебного расписания."""
        self._check("schedule_config")


class TestEndToEnd:
    """Сквозные тесты: парсинг → TOML."""

    def test_full_pipeline(self):
        """Полный цикл: вход → разбор → TOML."""
        text = (
            "# Настройки\n"
            "var BASE 0b1000;\n"
            "(0b1, 0b10, @{BASE})\n"
        )
        values = parse(text)
        toml = to_toml(values)
        assert "value_0 = [1, 2, 8]" in toml

    def test_pipeline_with_expression(self):
        """Цикл с вычислением выражения."""
        text = "var N 0b100; @{N * 2 + 1}"
        values = parse(text)
        toml = to_toml(values)
        assert "value_0 = 9" in toml


class TestCliErrors:
    """Сообщения об ошибках в командной строке."""

    def test_unknown_constant_message(self, tmp_path):
        """Неизвестная константа печатается без traceback."""
        source = tmp_path / "bad.txt"
        output = tmp_path / "out.toml"
        source.write_text("@{NO_SUCH}\n", encoding="utf-8")
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [
                sys.executable, "-m", "src.cli",
                "-i", str(source),
                "-o", str(output),
            ],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert result.returncode == 1
        assert "Неизвестная константа" in result.stderr
        assert "Traceback" not in result.stderr
