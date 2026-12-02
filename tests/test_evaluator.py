"""Тесты вычислений: константы и постфиксные выражения."""

import unittest

from src.errors import TranslationError
from src.evaluator import evaluate
from src.syntax import parse


def constants(text: str) -> dict:
    """Константы после вычисления текста."""
    result = evaluate(parse(text))
    return {name: value for kind, name, value in result.entries
            if kind == "constant"}


def single(expression: str) -> object:
    """Значение одного выражения."""
    return constants(f"let r = {expression}")["r"]


class ConstantTest(unittest.TestCase):
    """Проверяет объявления и порядок результатов."""

    def test_entries_in_order(self) -> None:
        """Константы и значения без имени идут в порядке текста."""
        result = evaluate(parse("let a = 1 '( 2 ) let b = $[a]"))
        self.assertEqual(
            result.entries,
            [("constant", "a", 1), ("value", "", [2]), ("constant", "b", 1)],
        )

    def test_constant_holds_array(self) -> None:
        """Константа-массив подставляется целиком, с вложенностью."""
        found = constants("let a = '( 1 '( 2 ) ) let b = '( $[a] $[a] )")
        self.assertEqual(found["b"], [[1, [2]], [1, [2]]])

    def test_errors(self) -> None:
        """Повторное объявление, неизвестное и зарезервированное имя."""
        cases = {
            "let a = 1 let a = 2": "already declared",
            "let b = $[c]": "constant 'c' is not declared",
            "let mod = 1": "reserved word",
            "let let = 1": "reserved word",
            "let x = $[b] let b = 1": "not declared",
        }
        for text, message in cases.items():
            with self.assertRaises(TranslationError) as caught:
                evaluate(parse(text))
            self.assertIn(message, str(caught.exception))


class ExpressionTest(unittest.TestCase):
    """Проверяет операции, функции и ошибки стека."""

    def test_operations(self) -> None:
        """Четыре действия, в том числе с отрицательными числами."""
        self.assertEqual(single("$[2 3 +]"), 5)
        self.assertEqual(single("$[2 3 -]"), -1)
        self.assertEqual(single("$[-4 3 *]"), -12)
        self.assertEqual(single("$[7 2 /]"), 3)
        self.assertEqual(single("$[-7 2 /]"), -4)

    def test_functions(self) -> None:
        """mod() и abs()."""
        self.assertEqual(single("$[17 5 mod()]"), 2)
        self.assertEqual(single("$[-17 5 mod()]"), 3)
        self.assertEqual(single("$[-9 abs()]"), 9)
        self.assertEqual(single("$[9 abs()]"), 9)

    def test_postfix_order(self) -> None:
        """Постфиксная запись: (2 + 3) * 4 и 2 + 3 * 4."""
        self.assertEqual(single("$[2 3 + 4 *]"), 20)
        self.assertEqual(single("$[2 3 4 * +]"), 14)

    def test_with_constants(self) -> None:
        """Выражение берёт значения объявленных констант."""
        found = constants("let n = 6 let m = $[n n * 10 mod() abs()]")
        self.assertEqual(found["m"], 6)

    def test_nested(self) -> None:
        """Выражения в массиве в массиве; массив-константа в выражении."""
        found = constants(
            "let n = 2 let a = '( $[n] '( $[n n *] '( $[n 3 -] ) ) ) "
            "let b = $[a]"
        )
        self.assertEqual(found["a"], [2, [4, [-1]]])
        self.assertEqual(found["b"], found["a"])

    def assert_fails(self, expression: str, message: str) -> None:
        """Проверяет ошибку вычисления выражения."""
        with self.assertRaises(TranslationError) as caught:
            single(expression)
        self.assertIn(message, str(caught.exception))

    def test_errors(self) -> None:
        """Ошибки вычисления называют место в тексте."""
        self.assert_fails("$[1 0 /]", "column 15: division by zero")
        self.assert_fails("$[1 0 mod()]", "division by zero in 'mod()'")
        self.assert_fails("$[1 +]", "not enough operands for '+'")
        self.assert_fails("$[abs()]", "not enough operands")
        self.assert_fails("$[1 2]", "give one value, got 2")
        self.assert_fails("$[]", "give one value, got 0")
        self.assert_fails("$[3 mod]", "write mod() with parentheses")
