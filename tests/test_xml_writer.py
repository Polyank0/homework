"""Тесты записи результата в XML."""

import unittest
from xml.etree.ElementTree import Element, fromstring

from src.syntax import parse
from src.xml_writer import to_xml


def document(text: str) -> Element:
    """Корень XML, полученного из текста."""
    return fromstring(to_xml(parse(text)).encode("utf-8"))


class XmlTest(unittest.TestCase):
    """Проверяет структуру XML."""

    def test_header_and_root(self) -> None:
        """Заголовок XML и пустой корень для пустого текста."""
        text = to_xml(parse(""))
        self.assertTrue(text.startswith('<?xml version="1.0"'))
        self.assertEqual(document("").tag, "config")

    def test_values(self) -> None:
        """Каждое значение - элемент <value>."""
        root = document("7 '( )")
        self.assertEqual([child.tag for child in root], ["value", "value"])
        self.assertEqual(root[0][0].tag, "number")
        self.assertEqual(root[0][0].text, "7")

    def test_nested_arrays(self) -> None:
        """Вложенные массивы становятся вложенными <array>."""
        array = document("'( 1 '( 2 '( ) ) )")[0][0]
        self.assertEqual(array.tag, "array")
        self.assertEqual([child.tag for child in array], ["number", "array"])
        inner = array[1]
        self.assertEqual(inner[0].text, "2")
        self.assertEqual(len(inner[1]), 0)
