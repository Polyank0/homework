"""Запись результата трансляции в формате XML.

Число - <number>, массив - <array> с вложенными элементами,
константа - <constant name="...">, значение без имени - <value>.
"""

from xml.etree.ElementTree import Element, SubElement, indent, tostring

from src.evaluator import Result

INDENT = "  "


def value_element(value: object) -> Element:
    """Элемент XML для числа или массива (с вложенностью)."""
    if isinstance(value, list):
        element = Element("array")
        for item in value:
            element.append(value_element(item))
        return element
    element = Element("number")
    element.text = str(value)
    return element


def to_xml(result: Result) -> str:
    """Текст XML-документа с корнем <config>."""
    root = Element("config")
    for kind, name, value in result.entries:
        entry = SubElement(root, kind)
        if name:
            entry.set("name", name)
        entry.append(value_element(value))
    indent(root, space=INDENT)
    body = tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="utf-8"?>\n' + body + "\n"
