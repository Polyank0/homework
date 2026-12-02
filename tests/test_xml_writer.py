"""Тесты записи результата в XML."""

import unittest
from xml.etree.ElementTree import Element, fromstring

from src.evaluator import evaluate
from src.syntax import parse
from src.xml_writer import to_xml


def document(text: str) -> Element:
    """Корень XML, полученного из текста."""
    return fromstring(to_xml(evaluate(parse(text))).encode("utf-8"))


class XmlTest(unittest.TestCase):
    """Проверяет структуру XML."""

    def test_header_and_root(self) -> None:
        """Заголовок XML и пустой корень для пустого текста."""
        text = to_xml(evaluate(parse("")))
        self.assertTrue(text.startswith('<?xml version="1.0"'))
        self.assertEqual(document("").tag, "config")

    def test_constant_and_value(self) -> None:
        """Константа с атрибутом name и значение без имени."""
        root = document("let port = 80 7")
        constant, value = list(root)
        self.assertEqual(constant.tag, "constant")
        self.assertEqual(constant.get("name"), "port")
        self.assertEqual(constant[0].tag, "number")
        self.assertEqual(constant[0].text, "80")
        self.assertEqual(value.tag, "value")
        self.assertIsNone(value.get("name"))

    def test_nested_arrays(self) -> None:
        """Вложенные массивы становятся вложенными <array>."""
        array = document("'( 1 '( 2 '( ) ) )")[0][0]
        self.assertEqual(array.tag, "array")
        self.assertEqual([child.tag for child in array], ["number", "array"])
        inner = array[1]
        self.assertEqual(inner[0].text, "2")
        self.assertEqual(len(inner[1]), 0)

    def test_computed_values(self) -> None:
        """В XML попадают уже вычисленные значения."""
        root = document("let a = 5 let b = '( $[a 2 *] )")
        self.assertEqual(root[1][0][0].text, "10")
