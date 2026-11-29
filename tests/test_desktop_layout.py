"""Exercise the compact window at both sizes, languages, themes and all four zooms."""

import pytest

from clovey import Quantity, calculate, constant
from clovey.desktop_data import History


def test_compact_pages_fit_without_horizontal_scrolling(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QPoint, QSettings
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QLabel,
        QListWidget,
        QScrollArea,
        QStyle,
        QStyleOptionComboBox,
    )

    from clovey.desktop import MainWindow

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    history = History(tmp_path / "history.sqlite3")
    record = calculate(
        "vis_viva",
        mu=constant("earth_gm"),
        radius=Quantity(6778, "km"),
        semi_major_axis=Quantity(16940, "km"),
    ).to_dict()
    history.add(record)
    window = MainWindow(app, history, settings)
    window.show()
    calculator = window.calculator
    calculator.formula_choice.setCurrentIndex(calculator.formula_choice.findData("vis_viva"))
    calculator.passport.present(record)
    calculator.passport.source_block.button.setChecked(True)
    try:
        for width, height in ((1100, 780), (800, 600)):
            window.resize(width, height)
            for language in ("en", "ru"):
                window.language_choice.setCurrentIndex(window.language_choice.findData(language))
                for theme in ("light", "dark"):
                    window.theme_choice.setCurrentIndex(window.theme_choice.findData(theme))
                    for scale in (100, 125, 150, 200):
                        window.text_scale.setCurrentIndex(window.text_scale.findData(scale))
                        for screen in range(4):
                            point = width, height, language, theme, scale, screen
                            window.show_page(screen)
                            if screen == 2:
                                window.history_page.entries.setCurrentRow(0)
                                window.history_page.open_selected()
                            app.processEvents()
                            app.processEvents()
                            assert window.width() == width and window.height() == height, point
                            for area in window.findChildren((QScrollArea)):
                                if area.isVisible():
                                    assert area.horizontalScrollBar().maximum() == 0, point
                                    assert area.widget().width() <= area.viewport().width(), point
                            for entries in window.findChildren(QListWidget):
                                if entries.isVisible():
                                    assert entries.horizontalScrollBar().maximum() == 0, point
                            for caption in window.findChildren(QLabel):
                                if caption.isVisible() and caption.text() and caption.wordWrap():
                                    minimum_height = caption.heightForWidth(caption.width())
                                    assert caption.height() + 2 >= minimum_height, (
                                        point,
                                        caption.text(),
                                        caption.height(),
                                        minimum_height,
                                    )
                            for combo in window.findChildren(QComboBox):
                                if combo.isVisible():
                                    option = QStyleOptionComboBox()
                                    combo.initStyleOption(option)
                                    field = combo.style().subControlRect(
                                        QStyle.ComplexControl.CC_ComboBox,
                                        option,
                                        QStyle.SubControl.SC_ComboBoxEditField,
                                        combo,
                                    )
                                    needed = QFontMetrics(combo.font()).horizontalAdvance(
                                        option.currentText
                                    )
                                    assert field.width() + 2 >= needed, (point, option.currentText)
                            if scale == 200 and screen == 1:
                                viewport = calculator.columns.viewport()
                                calculator.columns.verticalScrollBar().setValue(0)
                                title = next(
                                    child
                                    for child in calculator.columns.first.findChildren(QLabel)
                                    if child.property("role") == "title"
                                )
                                assert title.mapTo(viewport, QPoint()).y() >= 0, point
                                calculator.columns.reveal(calculator.passport)
                                summary = calculator.passport.summary
                                assert summary.mapTo(viewport, QPoint(0, summary.height())).y() <= (
                                    viewport.height()
                                ), point
                        if scale == 200:
                            assert calculator.columns.stacked
                            assert window.history_page.columns.stacked
    finally:
        window.close()
