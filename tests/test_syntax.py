"""Тесты синтаксического разбора."""

import unittest

from src.errors import TranslationError
from src.syntax import Declaration, Expression, parse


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

    def test_declaration(self) -> None:
        """Объявление константы."""
        statement = parse("let max_size2 = '( 1 )")[0]
        self.assertIsInstance(statement, Declaration)
        self.assertEqual(str(statement.name), "max_size2")
        self.assertEqual(statement.value, [1])

    def test_expression(self) -> None:
        """Выражение: токены по порядку и место в тексте."""
        expression = parse("\n  $[a 1 + mod() abs()]")[0]
        self.assertIsInstance(expression, Expression)
        self.assertEqual(
            [str(token) for token in expression.tokens],
            ["a", "1", "+", "mod()", "abs()"],
        )
        self.assertEqual((expression.line, expression.column), (2, 3))

    def test_expression_inside_array(self) -> None:
        """Выражение внутри массива."""
        array = parse("'( 1 $[x] )")[0]
        self.assertEqual(array[0], 1)
        self.assertIsInstance(array[1], Expression)

    def test_names(self) -> None:
        """Имя с большими буквами, цифрами и _; слово let внутри имени."""
        names = [str(item.name) for item in parse(
            "let Alpha_1 = 1 let letter = 2 let model = 3"
        )]
        self.assertEqual(names, ["Alpha_1", "letter", "model"])

    def assert_syntax_error(self, text: str, message: str) -> None:
        """Проверяет, что текст отклонён с данным сообщением."""
        with self.assertRaises(TranslationError) as caught:
            parse(text)
        self.assertIn(message, str(caught.exception))

    def test_errors(self) -> None:
        """Синтаксические ошибки с номером строки и столбца."""
        self.assert_syntax_error("'( 1 2", "line 1, column 7: unexpected end")
        self.assert_syntax_error("1\n$", "line 2, column 1: unexpected char")
        self.assert_syntax_error("let = 5", "expected name")
        self.assert_syntax_error("let x 5", "expected =")
        self.assert_syntax_error("'( a )", "unexpected 'a'")
        self.assert_syntax_error("let 1x = 2", "unexpected '1'")
        self.assert_syntax_error("$[ '( 1 ) ]", "unexpected ''('")
        self.assert_syntax_error("let x = let", "unexpected 'let'")
        self.assert_syntax_error("1.5", "unexpected character '.'")
