"""Regression coverage for verification scope, translated controls and history."""

from pathlib import Path

import pytest

from clovey import Quantity, calculate, constant, list_formulas
from clovey.desktop_data import History, history_summary, passport_markdown, result_status
from clovey.desktop_locale import display_unit


def circle():
    return calculate("circular_speed", mu=constant("earth_gm"), radius=Quantity(6878, "km"))


def test_circular_balance_is_not_the_independent_reference():
    result = circle()
    assert result.verification.kind == "consistency"
    assert result.verification.status == "passed"
    assert result.status == "cross-checked"
    assert result.formula_status == "verified"
    assert result.evidence is not None
    export = passport_markdown(result.to_dict())
    assert "Consistency check: passed" in export
    assert "## Independent numerical check" not in export
    assert "reuses the speed equation" in export
    assert result.evidence.numerical_test in export
    assert result.evidence.published_test in export
    for entry in list_formulas():
        assert entry.evidence is not None
        for location in (entry.evidence.numerical_test, entry.evidence.published_test):
            filename, test = location.split("::")
            source = Path(__file__).resolve().parents[1] / filename
            assert f"def {test}(" in source.read_text(encoding="utf-8")


def test_legacy_circular_passport_can_be_opened_with_honest_status():
    old = circle().to_dict()
    old["status"] = "verified"
    del old["verification"]["kind"]
    del old["evidence"]
    assert result_status(old) == "cross-checked"
    assert "r = 6878 km → 7612.68 m/s" == history_summary(old, "en")
    ru = passport_markdown(old, "ru")
    assert "Проверка согласованности" in ru
    assert "Отношение ускорений: расчёт 1, эталон 1" in ru
    assert "Источники" in ru
    assert "test_circular_speed_curtis_worked_examples" in ru


def test_units_are_localized_without_migrating_saved_records(tmp_path):
    examples = {
        "m/s": "м/с",
        "km": "км",
        "kg": "кг",
        "s": "с",
        "m/s**2": "м/с²",
        "m³/s²": "м³/с²",
        "J": "Дж",
        "N": "Н",
        "Hz": "Гц",
        "rad": "рад",
    }
    for saved_unit, shown_unit in examples.items():
        assert display_unit(saved_unit, "ru") == shown_unit
        assert display_unit(saved_unit, "en") == saved_unit

    old = circle().to_dict()
    del old["verification"]["kind"]
    del old["evidence"]
    history = History(tmp_path / "history.sqlite3")
    history.add(old)
    saved_row = history.snapshots()[0]
    opened = History(history.path).read(saved_row[0])
    assert "6878 км" in passport_markdown(opened, "ru")
    assert "м/с" in passport_markdown(opened, "ru")
    assert "6878 km" in passport_markdown(opened, "en")
    assert opened["inputs"]["radius"]["unit"] == "km"
    assert opened["outputs"]["speed"]["unit"] == "m/s"
    assert history.snapshots()[0] == saved_row


def test_language_change_preserves_inputs_and_passport_and_navigation_fits(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QSettings
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionButton

    from clovey.desktop import MainWindow

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    history = History(tmp_path / "history.sqlite3")
    window = MainWindow(app, history, settings)
    window.show()
    app.processEvents()
    try:
        window.show_page(1)
        page = window.calculator
        assert "Choose a calculation" in page.passport.hint.text()
        page.formula_choice.setCurrentIndex(page.formula_choice.findData("circular_speed"))
        page.fields["radius"].entry.setText("6878")
        page.calculate_button.click()
        assert page.passport.status.text().endswith("≈"), page.message.text()
        assert not page.passport.check_block.body.isVisible()
        page.passport.check_block.button.click()
        assert page.passport.body.isVisible()
        window.language_choice.setCurrentIndex(window.language_choice.findData("ru"))
        assert page.fields["radius"].entry.text() == "6878"
        assert "Проверка согласованности" in page.passport.check_block.button.text()
        assert page.passport.body.isVisible()
        assert "Допущения" in page.passport.assumption_block.button.text()
        assert "Источники" in page.passport.source_block.button.text()
        assert len(history.entries()) == 1
        window.show_page(2)
        assert "6878 км → 7612,68 м/с" in window.history_page.entries.item(0).text()

        window.resize(800, 600)
        for language in ("en", "ru"):
            window.language_choice.setCurrentIndex(window.language_choice.findData(language))
            for theme in ("light", "dark"):
                window.theme_choice.setCurrentIndex(window.theme_choice.findData(theme))
                for scale in (100, 125, 150, 200):
                    window.text_scale.setCurrentIndex(window.text_scale.findData(scale))
                    app.processEvents()
                    for button in window.nav_buttons:
                        option = QStyleOptionButton()
                        option.initFrom(button)
                        option.text = button.text()
                        contents = button.style().subElementRect(
                            QStyle.SubElement.SE_PushButtonContents, option, button
                        )
                        required = QFontMetrics(button.font()).horizontalAdvance(
                            button.text().replace("&", "")
                        )
                        assert contents.width() >= required, (language, theme, scale, button.text())
                        assert button.geometry().right() < window.navigation.width()
        assert settings.value("language") == "ru"
    finally:
        window.close()
