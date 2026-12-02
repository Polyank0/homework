"""Тесты синтаксического разбора."""

import unittest

from src.errors import TranslationError
from src.syntax import parse


class SyntaxTest(unittest.TestCase):
    """Проверяет разбор каждой конструкции языка."""

    def test_numbers(self) -> None:
        """Числа со знаком и без."""
        self.assertEqual(parse("0 42 -7 +3"), [0, 42, -7, 3])

    def test_comments_and_spaces(self) -> None:
        """Комментарии до конца строки и пробелы пропускаются."""
        text = "; header\n  5 ; tail\n\n; last"
        self.assertEqual(parse(text), [5])
        self.assertEqual(parse(""), [])

    def test_arrays(self) -> None:
        """Массивы, пустые и вложенные."""
        self.assertEqual(parse("'( )"), [[]])
        self.assertEqual(parse("'( 1 '( 2 '( ) ) 3 )"), [[1, [2, []], 3]])

    def assert_syntax_error(self, text: str, message: str) -> None:
        """Проверяет, что текст отклонён с данным сообщением."""
        with self.assertRaises(TranslationError) as caught:
            parse(text)
        self.assertIn(message, str(caught.exception))

    def test_errors(self) -> None:
        """Синтаксические ошибки с номером строки и столбца."""
        self.assert_syntax_error("'( 1 2", "line 1, column 7: unexpected end")
        self.assert_syntax_error("1\n$", "line 2, column 1: unexpected char")
        self.assert_syntax_error("'( a )", "unexpected character 'a'")
        self.assert_syntax_error("1.5", "unexpected character '.'")
