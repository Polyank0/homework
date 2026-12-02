"""Тесты запуска: файл XML, сообщения об ошибках, примеры."""

import glob
import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from src.main import decode, run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path: str) -> str:
    """Текст файла в UTF-8."""
    with open(path, encoding="utf-8") as source:
        return source.read()


class MainTest(unittest.TestCase):
    """Проверяет программу целиком."""

    def output_path(self) -> str:
        """Путь к файлу во временной папке."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        return os.path.join(folder, "out", "result.xml")

    def launch(self, text: str, path: str) -> tuple:
        """Запускает трансляцию; возвращает код, вывод и ошибки."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run(["-o", path], text)
        return code, out.getvalue(), err.getvalue()

    def test_writes_file(self) -> None:
        """XML записывается в файл, папки создаются."""
        path = self.output_path()
        code, out, _ = self.launch("let a = 1", path)
        self.assertEqual(code, 0)
        self.assertIn("saved:", out)
        self.assertIn('<constant name="a">', read(path))

    def test_error(self) -> None:
        """Ошибка: код 1, сообщение в потоке ошибок, файла нет."""
        path = self.output_path()
        code, _, err = self.launch("let a = 1\nlet a = 2", path)
        self.assertEqual(code, 1)
        self.assertIn("error: line 2", err)
        self.assertFalse(os.path.exists(path))

    def test_decode(self) -> None:
        """UTF-8 с BOM и без него."""
        self.assertEqual(decode("; привет\n1".encode("utf-8")), "; привет\n1")
        self.assertEqual(decode(b"\xef\xbb\xbf1"), "1")

    def test_examples(self) -> None:
        """Каждый пример из examples транслируется без ошибок."""
        files = glob.glob(os.path.join(ROOT, "examples", "*.conf"))
        self.assertTrue(files)
        for name in files:
            code, _, err = self.launch(read(name), self.output_path())
            self.assertEqual(code, 0, err)

    def test_error_examples(self) -> None:
        """Каждый пример из examples/errors даёт ошибку."""
        files = glob.glob(os.path.join(ROOT, "examples", "errors", "*.conf"))
        self.assertTrue(files)
        for name in files:
            code, _, err = self.launch(read(name), self.output_path())
            self.assertEqual(code, 1, name)
            self.assertIn("error:", err)
