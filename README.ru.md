# cloveY

> [!WARNING]
> **Только для обучения. Не используйте cloveY для лётных и иных решений, критичных для безопасности.**
>
> Программа предоставляется без гарантий в соответствии с разделом 7
> [лицензии Apache 2.0](LICENSE).

**Статус проекта — ранняя альфа-версия.** У формул есть тесты и документированные
источники. Проверку профессиональным физиком ещё предстоит провести.
[Реестр проверки](docs/VERIFICATION.md).

[English README](README.md)

cloveY выполняет орбитальные расчёты локально. Паспорт показывает формулу,
источники, допущения, границы применимости и вид проверки результата.
В приложении есть шесть расчётов, история на устройстве и экспорт в Markdown.

Проект cloveY разработан с помощью ИИ-ассистентов Codex и Claude.

## Запуск на Windows из исходников

Откройте PowerShell в папке проекта. Требуется Python версии 3.11 или новее.
Рекомендуется виртуальное окружение. Первая команда устанавливает зависимости.
Приложение после установки работает офлайн.

```powershell
python -m pip install -e ".[desktop]"
python -m clovey
```

В верхней панели выберите **Русский**, тему и размер текста. В небольшом окне
форма находится сверху, паспорт под ней. Минимальный размер окна — 760 × 550.
История и настройки хранятся в
`%LOCALAPPDATA%\clovey`.

Установщик Windows пока не публикуется. Его можно собрать самостоятельно
по [инструкции для Windows](README.md#build-the-windows-installer).
Полученный файл `.exe` будет без цифровой подписи.

## Проверка проекта

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,desktop]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe design/build_assets.py --check
```

В Linux и macOS используйте `python3 -m venv .venv`, затем `.venv/bin/python`
и зависимости `.[dev]` для проверок ядра.

## Документы

- [Формулы и эталоны](docs/VERIFICATION.md)
- [Лицензии зависимостей](docs/DEPENDENCIES.md) и [уведомления](NOTICE)
- [Как внести вклад](CONTRIBUTING.md) и [как сообщить о проблеме безопасности](SECURITY.md)
- [Как подготовить и опубликовать свою копию на GitHub](docs/PUBLISHING.ru.md)
