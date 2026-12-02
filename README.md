# Транслятор учебного конфигурационного языка в XML

Инструмент командной строки. Читает текст на учебном конфигурационном
языке из стандартного ввода, проверяет синтаксис, вычисляет константы
и записывает результат в файл XML. Путь к файлу задаётся ключом `-o`.

Текущее состояние: **этап 5** — примеры конфигураций из трёх предметных
областей.

## 1. Общее описание

Обработка идёт в три шага:

1. **Синтаксический разбор** (`src/syntax.py`). Грамматика языка записана
   в файле `src/config.lark`. По ней специализированный инструмент
   синтаксического разбора — библиотека [Lark](https://github.com/lark-parser/lark)
   (парсер LALR) — строит дерево разбора. Класс `ToSyntax` превращает
   дерево в простые объекты: число — `int`, массив — `list`,
   объявление — `Declaration`, выражение — `Expression`.
2. **Вычисления на этапе трансляции** (`src/evaluator.py`). Константы
   объявляются по порядку, выражения `$[...]` вычисляются по стеку.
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
| Значение | число, массив или выражение | |
| Объявление константы | `let имя = значение` | `let port = 8080` |
| Константное выражение | `$[ ... ]`, постфиксная форма | `$[port 1 +]` |

Значения могут вкладываться друг в друга: массив в массиве, выражение
в массиве, константа-массив в выражении.

### Константные выражения

Выражение записывается в постфиксной (обратной польской) форме: сначала
операнды, потом операция. `$[2 3 + 4 *]` — это `(2 + 3) * 4 = 20`.
Операнд — число или имя объявленной константы. Вычисление идёт по стеку:
операнд кладётся на стек, операция снимает аргументы и кладёт результат.
В конце на стеке должно остаться ровно одно значение.

| Операция | Аргументов | Пример | Результат |
|---|---|---|---|
| `+` | 2 | `$[2 3 +]` | 5 |
| `-` | 2 | `$[2 3 -]` | -1 |
| `*` | 2 | `$[4 3 *]` | 12 |
| `/` | 2 | `$[7 2 /]` | 3 (деление нацело с округлением вниз, `-7 2 /` даёт -4) |
| `mod()` | 2 | `$[17 5 mod()]` | 2 (остаток как `%` в Python, `-17 5 mod()` даёт 3) |
| `abs()` | 1 | `$[-9 abs()]` | 9 |

`$[имя]` без операций — просто значение константы, в том числе массива:
так массив можно вставить в другой массив.

Операции разделяются пробелами: `-1` — число, `1 -` — вычитание.
Слова `let`, `mod`, `abs` зарезервированы и не могут быть именами констант.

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
- `<constant name="...">` — объявленная константа с уже вычисленным значением;
- `<value>` — значение, записанное в тексте без имени;
- `<number>` — число, `<array>` — массив; вложенные массивы вложены друг в друга.

## 2. Функции и настройки

Единственный ключ командной строки:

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
| `src/evaluator.py` | `evaluate` | вычисляет все объявления и значения по порядку |
| | `Evaluator.declare` | объявляет константу, проверяет повтор и зарезервированные слова |
| | `Evaluator.expression` | вычисляет постфиксное выражение по стеку |
| | `Evaluator.apply` | выполняет операцию или функцию |
| `src/xml_writer.py` | `to_xml` | текст документа XML |
| | `value_element` | элемент XML для числа или массива |
| `src/main.py` | `run` | трансляция и запись файла, код завершения |
| | `read_input`, `decode` | читают стандартный ввод (UTF-8 или кодировка системы) |
| `src/errors.py` | `TranslationError` | ошибка, которую видит пользователь |

Сообщения об ошибках:

| Ошибка | Пример сообщения |
|---|---|
| Незакрытый массив | `syntax error at line 2, column 21: unexpected end of input, expected $[, '(, ), number` |
| Недопустимый символ | `syntax error at line 1, column 16: unexpected character '$'` |
| Имя внутри массива | `unexpected 'a', expected $[, '(, ), number` |
| Нет `=` в объявлении | `unexpected '10', expected =` |
| Константа не объявлена | `line 1, column 15: constant 'price' is not declared` |
| Повторное объявление | `line 2, column 5: constant 'port' is already declared` |
| Деление на ноль | `line 1, column 16: division by zero in '/'` |
| Не хватает операндов | `line 1, column 13: not enough operands for '+'` |
| Лишние операнды, пустое `$[]` | `expression must give one value, got 2` |
| Массив в арифметике | `'+' needs numbers, got an array` |
| Зарезервированное слово | `'abs' is a reserved word` |
| Функция без скобок | `write abs() with parentheses` |

Для каждой ошибки есть пример в `examples/errors/`.

## 3. Установка, запуск и тесты

Нужен Python 3.9 или новее и библиотека Lark (`requirements.txt`).

| Действие | Windows | Linux, macOS |
|---|---|---|
| Установить Lark | `install.bat` | `./install.sh` |
| Тесты | `test.bat` | `./test.sh` |
| Перевести файл | `run.bat -o out.xml < examples\web_server.conf` | `./run.sh -o out.xml < examples/web_server.conf` |
| Примеры | `examples\demo.bat` | `sh examples/demo.sh` |
| Все ошибки | `examples\errors.bat` | `sh examples/errors.sh` |

Без перенаправления `<` программа ждёт текст с клавиатуры; ввод
заканчивается `Ctrl+Z` и `Enter` (Windows) или `Ctrl+D` (Linux, macOS).

Тесты (`tests/`) покрывают каждую конструкцию языка, их вложенность,
все операции и функции, все сообщения об ошибках, формат XML и примеры.

## 4. Примеры использования

### Все конструкции (`examples/basics.conf`)

```text
let size = 10
let half = $[size 2 /]
let list = '( 1 -2 '( +3 '( ) ) $[size half -] )
let rest = $[size 3 mod() -20 abs() +]
'( $[list] 7 )
42
```

`half` = 5, `list` = `'( 1 -2 '( 3 '( ) ) 5 )`, `rest` = 10 mod 3 + 20 = 21.
Последние две строки — значения без имени, в XML это `<value>`.

### Веб-сервер (`examples/web_server.conf`)

```text
; Веб-сервер: порты, процессы, тайм-ауты
let cores = 8
let base_port = 8000
let workers = $[cores 2 +]
let max_connections = $[workers 1024 *]
let ports = '( $[base_port] $[base_port 80 +] $[base_port 443 +] )
let rate_limit = $[max_connections workers / 10 /]
```

Фрагмент результата:

```xml
  <constant name="ports">
    <array>
      <number>8000</number>
      <number>8080</number>
      <number>8443</number>
    </array>
  </constant>
  <constant name="rate_limit">
    <number>102</number>
  </constant>
```

### Уровень игры (`examples/game_level.conf`)

Поле 64 × 48, волны врагов, точка появления игрока в центре,
`mod()` для сдвига узора препятствий, `abs()` для штрафа:

```text
let cells = $[width height *]
let waves = '( $[first_wave] $[first_wave 5 +] $[first_wave 10 +] $[first_wave 15 +] )
let spawn = '( $[width 2 /] $[height 2 /] )
let obstacle_shift = $[cells obstacle_step mod()]
let penalty_points = $[fall_penalty abs()]
let rewards = '( 500 $[cells 10 /] '( 1 3 ) )
```

### Умная теплица (`examples/greenhouse.conf`)

Диапазоны температуры днём и ночью, массив из массивов-констант, полив
и освещение:

```text
let day_range = '( $[target_temp 2 -] $[target_temp 2 +] )
let night_range = '( $[target_temp night_drop - 2 -] $[target_temp night_drop -] )
let ranges = '( $[day_range] $[night_range] )
let daily_water = $[litres_per_bed beds * 3 *]
```

```xml
  <constant name="ranges">
    <array>
      <array>
        <number>22</number>
        <number>26</number>
      </array>
      <array>
        <number>16</number>
        <number>18</number>
      </array>
    </array>
  </constant>
```

### Ошибка

```text
> run.bat -o out.xml < examples\errors\unclosed_array.conf
error: syntax error at line 2, column 21: unexpected end of input, expected $[, '(, ), number
let sizes = '( 1 2 3
                    ^
```
