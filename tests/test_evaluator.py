"""Тесты таблицы констант."""

import unittest

from src.errors import TranslationError
from src.evaluator import evaluate
from src.syntax import parse


class ConstantTest(unittest.TestCase):
    """Проверяет объявления и порядок результатов."""

    def test_entries_in_order(self) -> None:
        """Константы и значения без имени идут в порядке текста."""
        result = evaluate(parse("let a = 1 '( 2 ) let b = '( 3 '( ) )"))
        self.assertEqual(
            result.entries,
            [("constant", "a", 1), ("value", "", [2]),
             ("constant", "b", [3, []])],
        )

    def test_errors(self) -> None:
        """Повторное объявление и зарезервированное имя."""
        cases = {
            "let a = 1 let a = 2": "line 1, column 15: constant 'a' is "
                                   "already declared",
            "let let = 1": "reserved word",
        }
        for text, message in cases.items():
            with self.assertRaises(TranslationError) as caught:
                evaluate(parse(text))
            self.assertIn(message, str(caught.exception))
