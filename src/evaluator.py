"""Вычисления на этапе трансляции: таблица констант.

Константы объявляются по порядку. Повторное объявление и
зарезервированное слово в качестве имени - ошибки.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from lark import Token

from src.errors import TranslationError
from src.syntax import Declaration, Statement, Value

RESERVED = ("let",)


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
        """Значение: число или массив (с вложенными массивами)."""
        if isinstance(item, list):
            return [self.value(element) for element in item]
        return item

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
