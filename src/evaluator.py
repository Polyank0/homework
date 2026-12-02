"""Вычисления на этапе трансляции: константы и выражения $[...].

Выражение записано в постфиксной форме: сначала операнды, потом
операция. Вычисление идёт по стеку: число или имя константы кладётся
на стек, операция снимает со стека аргументы и кладёт результат.
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple

from lark import Token

from src.errors import TranslationError
from src.syntax import Declaration, Expression, Statement, Value

RESERVED = ("let", "mod", "abs")


def divide(left: int, right: int) -> int:
    """Целочисленное деление с округлением вниз, как // в Python."""
    if right == 0:
        raise ZeroDivisionError
    return left // right


def remainder(left: int, right: int) -> int:
    """Остаток от деления, как % в Python."""
    if right == 0:
        raise ZeroDivisionError
    return left % right


BINARY: Dict[str, Callable[[int, int], int]] = {
    "+": lambda left, right: left + right,
    "-": lambda left, right: left - right,
    "*": lambda left, right: left * right,
    "/": divide,
    "mod()": remainder,
}
UNARY: Dict[str, Callable[[int], int]] = {"abs()": abs}


@dataclass
class Result:
    """Итог трансляции: константы и значения в порядке объявления."""

    entries: List[Tuple[str, str, object]] = field(default_factory=list)


def where(token: Token) -> str:
    """Место в тексте: строка и столбец."""
    return f"line {token.line}, column {token.column}"


class Evaluator:
    """Хранит таблицу констант и вычисляет значения."""

    def __init__(self) -> None:
        """Создаёт пустую таблицу констант."""
        self.constants: Dict[str, object] = {}

    def value(self, item: Value) -> object:
        """Вычисляет значение: число, массив или выражение."""
        if isinstance(item, Expression):
            return self.expression(item)
        if isinstance(item, list):
            return [self.value(element) for element in item]
        return item

    def constant(self, token: Token) -> object:
        """Значение константы по имени."""
        name = str(token)
        if name in ("mod", "abs"):
            raise TranslationError(
                f"{where(token)}: write {name}() with parentheses"
            )
        if name not in self.constants:
            raise TranslationError(
                f"{where(token)}: constant '{name}' is not declared"
            )
        return self.constants[name]

    def pop_number(self, stack: list, token: Token) -> int:
        """Снимает со стека число для операции token."""
        if not stack:
            raise TranslationError(
                f"{where(token)}: not enough operands for '{token}'"
            )
        operand = stack.pop()
        if not isinstance(operand, int):
            raise TranslationError(
                f"{where(token)}: '{token}' needs numbers, got an array"
            )
        return operand

    def apply(self, stack: list, token: Token) -> None:
        """Выполняет операцию или функцию над вершиной стека."""
        name = str(token)
        if name in UNARY:
            stack.append(UNARY[name](self.pop_number(stack, token)))
            return
        right = self.pop_number(stack, token)
        left = self.pop_number(stack, token)
        try:
            stack.append(BINARY[name](left, right))
        except ZeroDivisionError:
            raise TranslationError(
                f"{where(token)}: division by zero in '{token}'"
            ) from None

    def step(self, stack: list, token: Token) -> None:
        """Обрабатывает один токен выражения."""
        if token.type == "NUMBER":
            stack.append(int(token))
        elif token.type == "NAME":
            stack.append(self.constant(token))
        else:
            self.apply(stack, token)

    def expression(self, item: Expression) -> object:
        """Вычисляет постфиксное выражение по стеку."""
        stack: list = []
        for token in item.tokens:
            self.step(stack, token)
        if len(stack) != 1:
            raise TranslationError(
                f"line {item.line}, column {item.column}: expression must "
                f"give one value, got {len(stack)}"
            )
        return stack[0]

    def declare(self, declaration: Declaration) -> None:
        """Объявляет константу; повторное объявление - ошибка."""
        name = str(declaration.name)
        if name in RESERVED:
            raise TranslationError(
                f"{where(declaration.name)}: '{name}' is a reserved word"
            )
        if name in self.constants:
            raise TranslationError(
                f"{where(declaration.name)}: constant '{name}' "
                "is already declared"
            )
        self.constants[name] = self.value(declaration.value)


def evaluate(statements: List[Statement]) -> Result:
    """Вычисляет все объявления и значения по порядку."""
    evaluator = Evaluator()
    result = Result()
    for statement in statements:
        if isinstance(statement, Declaration):
            evaluator.declare(statement)
            name = str(statement.name)
            result.entries.append(
                ("constant", name, evaluator.constants[name])
            )
        else:
            result.entries.append(("value", "", evaluator.value(statement)))
    return result
