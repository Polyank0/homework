"""Синтаксический разбор текста с помощью библиотеки Lark.

Грамматика лежит в файле config.lark. Lark строит дерево разбора,
класс ToSyntax превращает его в простые объекты: число - int,
массив - list, объявление - Declaration, выражение - Expression.
"""

import os
from dataclasses import dataclass
from typing import List, Union

from lark import Lark, Token, Transformer
from lark.exceptions import (
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedInput,
    UnexpectedToken,
    VisitError,
)

from src.errors import TranslationError

GRAMMAR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "config.lark")
READABLE = {
    "NUMBER": "number",
    "NAME": "name",
    "ARRAY_OPEN": "'(",
    "ARRAY_CLOSE": ")",
    "EXPR_OPEN": "$[",
    "EXPR_CLOSE": "]",
    "OPERATOR": "operator + - * /",
    "FUNCTION": "mod() or abs()",
    "EQUAL": "=",
    "LET": "let",
    "$END": "end of input",
}


@dataclass
class Expression:
    """Константное выражение $[...] в постфиксной форме."""

    tokens: List[Token]
    line: int
    column: int


@dataclass
class Declaration:
    """Объявление константы: let имя = значение."""

    name: Token
    value: "Value"


Value = Union[int, list, Expression]
Statement = Union[Declaration, int, list, Expression]


class ToSyntax(Transformer):
    """Превращает дерево Lark в объекты Declaration, Expression, list."""

    def start(self, children: list) -> List[Statement]:
        """Весь текст: список объявлений и значений."""
        return list(children)

    def number(self, children: list) -> int:
        """Число со знаком."""
        return int(children[0])

    def array(self, children: list) -> list:
        """Массив: значения между '( и )."""
        return [child for child in children if not isinstance(child, Token)]

    def expression(self, children: list) -> Expression:
        """Выражение: токены между $[ и ]."""
        opening = children[0]
        return Expression(children[1:-1], opening.line, opening.column)

    def declaration(self, children: list) -> Declaration:
        """Объявление константы."""
        return Declaration(children[0], children[1])


def make_parser() -> Lark:
    """Создаёт LALR-парсер по грамматике из файла."""
    with open(GRAMMAR, encoding="utf-8") as source:
        return Lark(source.read(), parser="lalr", propagate_positions=True)


PARSER = make_parser()


def readable(names: set) -> str:
    """Список ожидаемых токенов понятными словами."""
    return ", ".join(sorted(READABLE.get(name, name) for name in names))


def describe(error: UnexpectedInput) -> str:
    """Первая строка сообщения о синтаксической ошибке."""
    if isinstance(error, UnexpectedCharacters):
        return f"unexpected character '{error.char}'"
    if isinstance(error, UnexpectedEOF):
        return "unexpected end of input, expected " + readable(error.expected)
    token = error.token
    found = READABLE["$END"] if token.type == "$END" else f"'{token}'"
    return f"unexpected {found}, expected {readable(error.expected)}"


def at_end(error: UnexpectedInput) -> bool:
    """Ошибка случилась в конце текста."""
    if isinstance(error, UnexpectedEOF):
        return True
    return isinstance(error, UnexpectedToken) and error.token.type == "$END"


def end_context(text: str) -> tuple:
    """Строка, столбец и фрагмент для ошибки в конце текста."""
    lines = text.rstrip("\n").split("\n")
    last = lines[-1]
    return len(lines), len(last) + 1, f"{last}\n{' ' * len(last)}^"


def syntax_error(error: UnexpectedInput, text: str) -> TranslationError:
    """Сообщение с номером строки, столбцом и фрагментом текста."""
    if at_end(error):
        line, column, context = end_context(text)
    else:
        line, column = error.line, error.column
        context = error.get_context(text).rstrip("\n")
    where = f"syntax error at line {line}, column {column}"
    return TranslationError(f"{where}: {describe(error)}\n{context}")


def parse(text: str) -> List[Statement]:
    """Разбирает текст и возвращает список операторов."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as error:
        raise syntax_error(error, text) from None
    try:
        return ToSyntax().transform(tree)
    except VisitError as error:
        raise TranslationError(str(error.orig_exc)) from None
