# Транслятор учебного конфигурационного языка в XML

Инструмент командной строки. Читает текст на учебном конфигурационном
языке из стандартного ввода, проверяет синтаксис и записывает результат
в файл XML. Путь к файлу задаётся ключом `-o`.

Текущее состояние: **этап 2** — объявление констант `let`.

## 1. Общее описание

Обработка идёт в три шага:

1. **Синтаксический разбор** (`src/syntax.py`). Грамматика языка записана
   в файле `src/config.lark`. По ней специализированный инструмент
   синтаксического разбора — библиотека [Lark](https://github.com/lark-parser/lark)
   (парсер LALR) — строит дерево разбора. Класс `ToSyntax` превращает
   дерево в простые объекты: число — `int`, массив — `list`,
   объявление — `Declaration`.
2. **Таблица констант** (`src/evaluator.py`). Константы объявляются
   по порядку; повторное объявление — ошибка.
3. **Запись XML** (`src/xml_writer.py`) стандартным модулем
   `xml.etree.ElementTree`.

При синтаксической ошибке программа печатает номер строки и столбца,
что ожидалось, и строку текста со стрелкой `^` под местом ошибки.
Код завершения при ошибке — 1, файл XML при этом не создаётся.

### Синтаксис языка

| Конструкция | Запись | Пример |
|---|---|---|
| Однострочный комментарий | `; текст` до конца строки | `; настройки сервера` |
| Число | `[+-]?\d+` | `42`, `-7`, `+3` |
| Массив | `'( значение значение ... )` | `'( 1 2 '( 3 4 ) )` |
| Имя | `[a-zA-Z][_a-zA-Z0-9]*` | `max_size2` |
| Значение | число или массив | |
| Объявление константы | `let имя = значение` | `let port = 8080` |

Массивы могут вкладываться друг в друга. Слово `let` зарезервировано
и не может быть именем константы.

### Формат XML

```xml
<?xml version="1.0" encoding="utf-8"?>
<config>
  <constant name="port">
    <number>8080</number>
  </constant>
  <value>
    <array>
      <number>1</number>
      <array />
    </array>
  </value>
</config>
```

- `<config>` — корень документа;
- `<constant name="...">` — объявленная константа;
- `<value>` — значение, записанное в тексте без имени;
- `<number>` — число, `<array>` — массив; вложенные массивы вложены друг в друга.

## 2. Функции и настройки

| Ключ | Значение |
|---|---|
| `-o ФАЙЛ`, `--output ФАЙЛ` | путь к выходному файлу XML (обязательный); папки создаются сами |
| `-h`, `--help` | справка |

| Модуль | Функция | Назначение |
|---|---|---|
| `src/config.lark` | — | грамматика языка для Lark |
| `src/syntax.py` | `parse` | разбирает текст, возвращает список объявлений и значений |
| | `ToSyntax` | превращает дерево Lark в объекты Python |
| | `syntax_error`, `describe` | сообщение о синтаксической ошибке с местом в тексте |
| `src/evaluator.py` | `evaluate` | обрабатывает объявления и значения по порядку |
| | `Evaluator.declare` | объявляет константу, проверяет повтор и зарезервированное слово |
| `src/xml_writer.py` | `to_xml` | текст документа XML |
| | `value_element` | элемент XML для числа или массива |
| `src/main.py` | `run` | трансляция и запись файла, код завершения |
| | `read_input`, `decode` | читают стандартный ввод (UTF-8 или кодировка системы) |
| `src/errors.py` | `TranslationError` | ошибка, которую видит пользователь |

Сообщения об ошибках (примеры в `examples/errors/`):

| Ошибка | Пример сообщения |
|---|---|
| Незакрытый массив | `syntax error at line 2, column 21: unexpected end of input, expected '(, ), number` |
| Недопустимый символ | `syntax error at line 1, column 16: unexpected character '$'` |
| Имя внутри массива | `unexpected 'a', expected '(, ), number` |
| Нет `=` в объявлении | `unexpected '10', expected =` |
| Повторное объявление | `line 2, column 5: constant 'port' is already declared` |
| Зарезервированное слово | `'let' is a reserved word` |

## 3. Установка, запуск и тесты

Нужен Python 3.9 или новее и библиотека Lark (`requirements.txt`).

| Действие | Windows | Linux, macOS |
|---|---|---|
| Установить Lark | `install.bat` | `./install.sh` |
| Тесты | `test.bat` | `./test.sh` |
| Перевести файл | `run.bat -o out.xml < examples\basics.conf` | `./run.sh -o out.xml < examples/basics.conf` |
| Примеры | `examples\demo.bat` | `sh examples/demo.sh` |
| Все ошибки | `examples\errors.bat` | `sh examples/errors.sh` |

Без перенаправления `<` программа ждёт текст с клавиатуры; ввод
заканчивается `Ctrl+Z` и `Enter` (Windows) или `Ctrl+D` (Linux, macOS).

## 4. Примеры использования

```text
> run.bat -o out.xml < examples\basics.conf
saved: out.xml
```

`examples/basics.conf`:

```text
; Числа, массивы и константы
let size = 10
let limits = '( 0 +100 -5 )
let matrix = '( '( 1 2 ) '( 3 4 ) '( ) )
'( 1 '( 2 '( 3 ) ) )
42
```

Фрагмент `out.xml`:

```xml
  <constant name="limits">
    <array>
      <number>0</number>
      <number>100</number>
      <number>-5</number>
    </array>
  </constant>
```

```text
> run.bat -o out.xml < examples\errors\redeclared.conf
error: line 2, column 5: constant 'port' is already declared
```
