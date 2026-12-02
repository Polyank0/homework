"""Точка входа: python -m src.main -o файл.xml < конфигурация.

Текст на учебном конфигурационном языке читается из стандартного
ввода, результат в формате XML записывается в файл из ключа -o.
"""

import argparse
import locale
import os
import sys
from typing import List

from src.errors import TranslationError
from src.evaluator import evaluate
from src.syntax import parse
from src.xml_writer import to_xml

FAILURE = 1
HINT = ("reading configuration from standard input; "
        "finish with Ctrl+Z and Enter (Windows) or Ctrl+D (Linux, macOS)")


def make_parser() -> argparse.ArgumentParser:
    """Описание ключей командной строки."""
    parser = argparse.ArgumentParser(
        prog="confxml",
        description="Translate the training configuration language "
                    "from standard input to an XML file.",
    )
    parser.add_argument(
        "-o", "--output", required=True, metavar="FILE",
        help="path to the output XML file",
    )
    return parser


def decode(data: bytes) -> str:
    """Текст из байтов: UTF-8, иначе кодировка системы."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode(locale.getpreferredencoding(False), "replace")


def read_input() -> str:
    """Читает весь стандартный ввод."""
    if sys.stdin.isatty():
        print(HINT, file=sys.stderr)
    return decode(sys.stdin.buffer.read())


def translate(text: str) -> str:
    """Переводит текст конфигурации в XML."""
    return to_xml(evaluate(parse(text)))


def write_output(path: str, document: str) -> None:
    """Записывает XML в файл, создавая папки."""
    folder = os.path.dirname(path)
    try:
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as target:
            target.write(document)
    except OSError as error:
        raise TranslationError(f"cannot write {path}: {error}") from None


def run(arguments: List[str], text: str) -> int:
    """Транслирует text и пишет результат в файл из arguments."""
    options = make_parser().parse_args(arguments)
    try:
        write_output(options.output, translate(text))
    except TranslationError as error:
        print(f"error: {error}", file=sys.stderr)
        return FAILURE
    print(f"saved: {options.output}")
    return 0


def main() -> None:
    """Запуск из командной строки."""
    options = make_parser().parse_args()
    sys.exit(run(["--output", options.output], read_input()))


if __name__ == "__main__":
    main()
