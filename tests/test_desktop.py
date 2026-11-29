"""Exercise the desktop path with real widgets and isolated local storage."""

import pytest

from clovey import Quantity, calculate, constant
from clovey.desktop_data import History, passport_markdown


def reference_passport():
    return calculate(
        "orbital_period",
        mu=constant("earth_gm"),
        semi_major_axis=Quantity(40000, "km"),
        eccentricity=Quantity(0.8, "dimensionless"),
    ).to_dict()


def test_export_and_saved_history_require_verification_status(tmp_path):
    passport = reference_passport()
    history = History(tmp_path / "history.sqlite3")
    history.add(passport)
    saved = History(history.path).read(history.entries()[0][0])
    export = passport_markdown(saved)
    assert export.index("Independent check:") < export.index("## Result")
    assert "Compared quantities" in export and "absolute tolerance" in export
    assert "Assumptions" in export and "Source" in export and "DE440" in export
    del passport["status"]
    with pytest.raises(ValueError, match="verification status"):
        history.add(passport)
    with pytest.raises(ValueError, match="verification status"):
        passport_markdown(passport)
    history.clear()
    assert History(history.path).entries() == []


def test_window_calculates_displays_unverified_exports_and_opens_history(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QSettings, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from clovey.desktop import MainWindow

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    history = History(tmp_path / "history.sqlite3")
    window = MainWindow(app, history, settings)
    window.show()
    window.activateWindow()
    app.processEvents()
    try:
        assert window.windowTitle() == "cloveY"
        assert not window.windowIcon().isNull()
        assert app.font().family().startswith("Inter")
        window.nav_buttons[0].setFocus()
        QTest.keyClick(window.nav_buttons[0], Qt.Key.Key_Tab)
        assert app.focusWidget() is window.nav_buttons[1]
        QTest.keyClick(window.nav_buttons[1], Qt.Key.Key_Space)

        calculator = window.calculator
        assert window.pages.currentWidget() is calculator
        calculator.fields["semi_major_axis"].entry.setText("50000")
        eccentricity = calculator.fields["eccentricity"].entry
        eccentricity.setText("0.86")
        QTest.keyClick(eccentricity, Qt.Key.Key_Return)
        assert calculator.passport.payload is not None, calculator.message.text()
        assert calculator.passport.status.text().startswith("UNVERIFIED")
        assert "UNVERIFIED" in calculator.passport.status.accessibleName()
        assert calculator.passport.status.property("warning") is True
        assert "No numerical comparison is available." in calculator.passport.body.toPlainText()
        assert calculator.outputs.isVisible()

        export = tmp_path / "result.md"
        monkeypatch.setattr(QFileDialog, "exec", lambda self: 1)
        monkeypatch.setattr(QFileDialog, "selectedFiles", lambda self: [str(export)])
        calculator.passport.export_button.click()
        assert "**UNVERIFIED" in export.read_text(encoding="utf-8")
        eccentricity.setText("bad input")
        QTest.keyClick(eccentricity, Qt.Key.Key_Return)
        assert not calculator.outputs.isVisible()
        assert calculator.passport.payload is None
        assert calculator.message.isVisible()

        window.nav_buttons[2].click()
        page = window.history_page
        page.entries.setCurrentRow(0)
        page.open_button.click()
        assert page.passport.payload is not None
        assert page.passport.status.text().startswith("UNVERIFIED")
        assert "Period" in page.passport.body.toPlainText()
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        page.clear_button.click()
        assert history.entries() == []
        assert page.passport.payload is None

        window.theme_choice.setCurrentIndex(1)
        window.text_scale.setCurrentIndex(4)
        assert app.font().pointSizeF() == window.theme.base_size * 2
        assert settings.value("theme") == "light"
        assert settings.value("text_size") == 200
    finally:
        window.close()
