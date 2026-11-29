# cloveY — исправления первого запуска CI

## Что изменилось

- Проверка схемы отклоняет непредусмотренную вложенность до попытки `jsonschema` сформировать сообщение. `RecursionError` внутри проверки даёт `schema_error` с короткой диагностикой. Оркестратор использует тот же код при превышении глубины декодирования и оставляет поле `model` пустым для такого отклонённого черновика. Это позволяет сериализовать отчёт без печати глубокого объекта.
- Ruff 0.15.4 воспроизводит I001 с корневым `conftest.py`. Без него обнаружение по умолчанию относит `conftest` к сторонним импортам, хотя `tests/conftest.py` по-прежнему есть. В `pyproject.toml` оба модуля явно отнесены к коду проекта, и блок импортов приведён к этому порядку. Точную причину отличия на другой машине нельзя установить без состояния той копии.
- Версии Ruff, mypy, pytest, Hypothesis и SciPy уже были закреплены в `dev`. Там же закреплён `jsonschema` 4.26.0 для локальных и CI-проверок. Ruff сверяет свою версию с настроенной. Причины записаны в `docs/DECISIONS.md`.
- `QT_QPA_PLATFORM: offscreen` действует только на шаг pytest. Проверка дизайн-ресурсов прошла с LF и CRLF, и `--write` дал 18 побайтно одинаковых файлов в обоих случаях. `.gitattributes` для этого не требовался.

## Папка для загрузки

Загрузите содержимое `changes-for-upload` в корень репозитория. Сохраните пути `docs/` и `tests/`.

- `docs/DECISIONS.md`
- `model_schema.py`
- `orchestrator.py`
- `pyproject.toml`
- `tests/test_math_engine.py`
- `tests/test_orchestrator.py`

Прежняя папка загрузки сохранена отдельно. Уже существующее незакоммиченное удаление `design/exports/avatar-1024.png` в этот набор не входит.

## Скрытый файл

На GitHub откройте `.github/workflows/ci.yml`, нажмите **Edit this file**, замените содержимое полным блоком ниже и сохраните через **Commit changes**.

SHA-256 локального файла по `Get-FileHash`:

```text
866f6fbf6669ef5a24bceeb6d321494ea2b0e800fe7bfb5d174a227157961940
```

```yaml
name: cloveY CI

on:
  push:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  cpu-checks:
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: windows-latest
            python: "3.13"
          - os: ubuntu-latest
            python: "3.11"
          - os: macos-latest
            python: "3.13"
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@df4cb1c069e1874edd31b4311f1884172cec0e10 # v6.0.3
        with:
          persist-credentials: false
      - uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1 # v6.3.0
        with:
          python-version: ${{ matrix.python }}
      - if: runner.os == 'Windows'
        run: python -m pip install -e ".[dev,desktop]"
      - if: runner.os != 'Windows'
        run: python -m pip install -e ".[dev]"
      - run: python -m pytest
        env:
          QT_QPA_PLATFORM: offscreen
      - run: python -m ruff check .
      - run: python -m ruff format --check .
      - run: python -m mypy
      - run: python design/build_assets.py --check
```

## Локальная проверка

- Windows, Python 3.13.2, с теми же закреплёнными инструментами и PySide6. Все пять шагов CI прошли подряд. В рабочей копии `pytest` сообщил 169 прошедших, один ожидаемый пропуск необязательного llama-конвертера и предупреждение о правах на старый `.pytest_cache`.
- В чистой LF-копии с доступным необязательным llama-конвертером прошли все 170 тестов без предупреждения о кэше. Затем прошли `ruff check .`, `ruff format --check .`, `mypy` и `python design/build_assets.py --check`. YAML также прошёл `actionlint`.
- Режим с `sys.setrecursionlimit(250)` и рекурсивным представлением списка воспроизвёл `unverified` на старом коде. Новый код на том же вводе вернул `schema_error`. Исходный тест с вложенностью 2000 сохранён. Отдельный тест моделирует `RecursionError` JSON-декодера.
- Локальный Python 3.11 не найден, а WSL вернул ошибку доступа. Запуски Linux и macOS остаются для GitHub Actions.

Изменения остались в локальной рабочей копии. Подключения к GitHub и отправки изменений не выполнялись.
