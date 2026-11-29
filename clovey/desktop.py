"""Native, offline desktop workspace for the orbital calculator."""

from __future__ import annotations

import ctypes
import json
import sqlite3
import sys
from datetime import datetime
from html import escape
from math import ceil
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QIODevice,
    QLibraryInfo,
    QLocale,
    QPoint,
    QRect,
    QSaveFile,
    QSettings,
    QSize,
    QStandardPaths,
    Qt,
    QTimer,
    QTranslator,
)
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QFont, QFontMetrics
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionComboBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from clovey import (
    CalculationError,
    Constant,
    Field,
    Quantity,
    calculate,
    constant,
    formula,
    list_formulas,
)
from clovey.desktop_data import (
    History,
    check_title,
    history_summary,
    label,
    passport_markdown,
    passport_sections,
    result_lines,
    result_status,
    status_lines,
)
from clovey.desktop_locale import calculation_message, display_unit, formula_title, tr
from clovey.desktop_theme import DesktopTheme, Hero, reduced_motion, waypoint, window_icon

EDUCATIONAL_USE = (
    "For education and preliminary estimates only. Do not use cloveY for flight "
    "or other safety-critical decisions."
)
UNITS = {
    "m": ("km", "m", "mi"),
    "kg": ("kg", "tonne", "lb"),
    "m/s": ("km/s", "m/s", "ft/s"),
    "s": ("s", "ms"),
    "m**3/s**2": ("km³/s²", "m³/s²"),
    "dimensionless": ("dimensionless", "percent"),
}


def text(value: str, role: str = "") -> QLabel:
    widget = QLabel(value)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    widget.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    if role:
        widget.setProperty("role", role)
    if value:
        widget.setProperty("textSource", value)
    return widget


def action(message: str) -> QPushButton:
    widget = QPushButton(message)
    widget.setProperty("textSource", message)
    return widget


def checkbox(message: str) -> QCheckBox:
    widget = QCheckBox(message)
    widget.setProperty("textSource", message)
    return widget


def accessible(widget: QWidget, message: str) -> None:
    widget.setAccessibleName(message)
    widget.setProperty("accessibleSource", message)


def card() -> tuple[QFrame, QVBoxLayout]:
    widget = QFrame()
    widget.setObjectName("card")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    return widget, layout


def scroll(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setWidget(widget)
    return area


def fit_combo_text(combo: QComboBox) -> None:
    # QSS padding and the drop-down can leave less text space than sizeHint suggests.
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    hint = combo.sizeHint()
    option.rect = QRect(0, 0, hint.width(), hint.height())
    text_width = (
        combo.style()
        .subControlRect(
            QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, combo
        )
        .width()
    )
    font = QFontMetrics(combo.font())
    widest = max(font.horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))
    width = widest + max(0, hint.width() - text_width) + 6
    if combo.minimumWidth() != width:
        combo.setMinimumWidth(width)


class ResponsiveColumns(QScrollArea):
    """Place both cards in one vertical viewport and reflow them as a unit."""

    def __init__(self, first: QWidget, second: QWidget) -> None:
        super().__init__()
        self.first = first
        self.second = second
        self.stacked = False
        self.flow = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.flow.setSpacing(12)
        self.flow.addWidget(first, 1)
        self.flow.addWidget(second, 1)
        self.content = QWidget()
        self.content.setProperty("clearBackground", True)
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self.flow)
        layout.addStretch(1)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(self.content)

    def reflow(self) -> None:
        # Reserve scrollbar space even when the viewport currently fits all content.
        available = self.width() - self.style().pixelMetric(
            QStyle.PixelMetric.PM_ScrollBarExtent, None, self
        )
        controls = self.first.minimumSizeHint().width() + self.second.minimumSizeHint().width()
        readable = QFontMetrics(self.font()).height() * 48
        stacked = available < max(controls + self.flow.spacing(), readable)
        if self.stacked != stacked:
            self.stacked = stacked
            self.flow.setDirection(
                QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight
            )
            for index in range(2):
                self.flow.setStretch(index, 0 if stacked else 1)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.reflow()

    def reveal(self, widget: QWidget) -> None:
        if self.stacked and widget.isVisible():
            top = widget.mapTo(self.content, QPoint()).y()
            self.verticalScrollBar().setValue(top)


class QuantityInput(QWidget):
    def __init__(self, field: Field) -> None:
        super().__init__()
        self.field = field
        self.entry = QLineEdit()
        self.entry.setAccessibleName(label(field.id))
        if field.optional:
            self.entry.setPlaceholderText("Optional")
        self.unit = QComboBox()
        self.unit.setAccessibleName(f"{label(field.id)} unit")
        for unit in UNITS[field.unit]:
            display = {"dimensionless": "ratio", "percent": "%"}.get(unit, unit)
            self.unit.addItem(display, unit)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.entry, 1)
        layout.addWidget(self.unit)

    def retranslate(self, language: str) -> None:
        name = label(self.field.id, language)
        self.entry.setAccessibleName(name)
        self.unit.setAccessibleName(tr("{field} unit", language).format(field=name))
        if self.field.optional:
            self.entry.setPlaceholderText(tr("Optional", language))
        for index in range(self.unit.count()):
            unit = self.unit.itemData(index)
            shown = (
                tr("ratio", language) if unit == "dimensionless" else display_unit(unit, language)
            )
            if unit == "percent":
                shown = "%"
            self.unit.setItemText(index, shown)

    def value(self, language: str) -> Quantity | None:
        raw = self.entry.text().strip()
        if not raw and self.field.optional:
            return None
        try:
            value = float(raw.replace(",", ".") if language == "ru" else raw)
        except ValueError as error:
            self.entry.setFocus()
            raise CalculationError(
                "entry_number",
                self.field.id,
            ) from error
        return Quantity(value, self.unit.currentData())


class Disclosure(QWidget):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.title = title
        self.language = "en"
        self.button = QPushButton()
        self.button.setProperty("disclosure", True)
        self.button.setCheckable(True)
        self.button.toggled.connect(self._toggle)
        self.body = QTextEdit()
        self.body.setReadOnly(True)
        self.body.setTabChangesFocus(True)
        self.body.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body.setMinimumWidth(0)
        self.body.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.body.document().documentLayout().documentSizeChanged.connect(self._resize_body)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.button)
        layout.addWidget(self.body)
        self._toggle(False)

    def _resize_body(self, size) -> None:
        self.body.setFixedHeight(max(32, ceil(size.height()) + 2 * self.body.frameWidth() + 4))

    def _toggle(self, open_: bool) -> None:
        title = tr(self.title, self.language)
        self.button.setText(("▾  " if open_ else "▸  ") + title)
        self.button.setAccessibleName(title)
        self.body.setVisible(open_)

    def set_content(self, title: str, entries: dict[str, list[str]], language: str) -> None:
        self.title = title
        self.language = language
        self.body.setAccessibleName(tr(title, language))
        self.body.setHtml(
            "".join(
                f"<h4>{escape(tr(key, language))}</h4>"
                + "".join(f"<p>{escape(line).replace(chr(10), '<br>')}</p>" for line in lines)
                for key, lines in entries.items()
                if lines
            )
        )
        self._toggle(self.button.isChecked())


class PassportPanel(QFrame):
    def __init__(self, *, show_outputs: bool = False) -> None:
        super().__init__()
        self.setObjectName("card")
        self.language = "en"
        self.from_history = show_outputs
        self.status = text("")
        self.status.setObjectName("checkStatus")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.hint = text("", "muted")
        self.summary = text("", "heading")
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.main_assumption = text("", "muted")
        self.check_summary = text("", "muted")
        self.check_block = Disclosure("Result check")
        self.assumption_block = Disclosure("Assumptions")
        self.source_block = Disclosure("Source")
        self.inputs_block = Disclosure("Inputs, constants and formula")
        self.blocks = (
            self.check_block,
            self.assumption_block,
            self.source_block,
            self.inputs_block,
        )
        self.body = self.check_block.body
        content = QWidget()
        content.setProperty("clearBackground", True)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 2, 0)
        content_layout.setSpacing(9)
        for widget in (
            self.hint,
            self.summary,
            self.main_assumption,
            self.check_summary,
            *self.blocks,
        ):
            content_layout.addWidget(widget)
        content_layout.addStretch(1)
        self.export_button = action("Export Markdown…")
        self.export_button.clicked.connect(self.export_markdown)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.addWidget(text("Result passport", "heading"))
        layout.addWidget(self.status)
        layout.addWidget(content)
        layout.addWidget(self.export_button)
        self.clear()

    def clear(self) -> None:
        self.payload: dict[str, Any] | None = None
        self.status.hide()
        self.summary.hide()
        self.main_assumption.hide()
        self.check_summary.hide()
        for block in self.blocks:
            block.hide()
            block.button.setChecked(False)
            block.body.clear()
        prompt = (
            "Select a saved calculation to see its result and passport."
            if self.from_history
            else "Choose a calculation, enter the values and select Calculate. The result, check status and assumptions appear here."
        )
        self.hint.setText(tr(prompt, self.language))
        self.hint.show()
        self.export_button.setEnabled(False)

    def retranslate(self, language: str) -> None:
        self.language = language
        if self.payload is None:
            self.clear()
        else:
            self.present(self.payload, announce=False)

    def _warning_style(self, warning: bool) -> None:
        self.status.setProperty("warning", warning)
        style = self.status.style()
        style.unpolish(self.status)
        style.polish(self.status)
        self.status.update()

    def present(self, passport: dict[str, Any], *, announce: bool = True) -> None:
        language = self.language
        heading, detail, warning = status_lines(passport, language)
        sections = passport_sections(passport, language)
        result = result_lines(passport, language)
        status = result_status(passport)
        symbol = {"verified": "✓", "cross-checked": "≈", "unverified": "⚠"}[status]
        verification = check_title(passport)
        checks = {
            key: sections[key] for key in (verification, "Compared quantities", "Formula evidence")
        }
        if not passport["verification"]["comparisons"]:
            checks["Result"] = result
        self.check_block.set_content(verification, checks, language)
        self.assumption_block.set_content(
            "Assumptions",
            {key: sections[key] for key in ("Assumptions", "Applicability")},
            language,
        )
        self.source_block.set_content("Source", {"Source": sections["Source"]}, language)
        self.inputs_block.set_content(
            "Inputs, constants and formula",
            {
                key: sections[key]
                for key in ("Inputs as entered", "Normalized inputs", "Constants", "Formula")
            },
            language,
        )
        self.body.setAccessibleName(tr("Result passport details", language))
        self.status.setText(f"{heading}  {symbol}")
        self.status.setAccessibleName(
            f"{tr('Result verification status', language)}: {heading}. {detail}"
        )
        self.summary.setText("\n".join(result_lines(passport, language, digits=8)))
        self.main_assumption.setText(
            f"{tr('Main assumption', language)}: {sections['Assumptions'][0]}"
        )
        runtime = tr(passport["verification"]["status"], language)
        self.check_summary.setText(f"{tr(verification, language)} · {runtime}")
        self._warning_style(warning)
        self.hint.hide()
        for widget in (
            self.status,
            self.summary,
            self.main_assumption,
            self.check_summary,
            *self.blocks,
        ):
            widget.show()
        self.payload = passport
        self.export_button.setEnabled(True)
        if announce and QAccessible.isActive():
            event = QAccessibleAnnouncementEvent(self.status, f"{heading}. {detail}")
            QAccessible.updateAccessibility(event)

    def export_markdown(self) -> None:
        if self.payload is None:
            return
        directory = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        language = self.language
        dialog = QFileDialog(
            self, tr("Export result and passport", language), directory, "Markdown (*.md)"
        )
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setDefaultSuffix("md")
        dialog.selectFile("clovey-result.md")
        if not dialog.exec():
            return
        destination = Path(dialog.selectedFiles()[0])
        if sys.platform == "win32" and (
            destination.anchor.startswith("\\\\")
            or ctypes.windll.kernel32.GetDriveTypeW(destination.anchor) == 4
        ):
            QMessageBox.warning(
                self,
                tr("Choose a local drive", language),
                tr("Exports are stored on this device.", language),
            )
            return
        output = QSaveFile(str(destination))
        data = passport_markdown(self.payload, language).encode("utf-8")
        if (
            not output.open(QIODevice.OpenModeFlag.WriteOnly)
            or output.write(data) != len(data)
            or not output.commit()
        ):
            QMessageBox.warning(
                self, tr("Export could not be saved", language), output.errorString()
            )


class Calculator(QWidget):
    def __init__(self, history: History) -> None:
        super().__init__()
        self.history = history
        self.language = "en"
        self.issue: CalculationError | OSError | sqlite3.Error | None = None
        self.formula_choice = QComboBox()
        accessible(self.formula_choice, "Calculation")
        self.formula_choice.setMinimumContentsLength(12)
        self.formula_choice.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        for entry in list_formulas():
            self.formula_choice.addItem(formula_title(entry.name), entry.id)
        self.formula_choice.setCurrentIndex(self.formula_choice.findData("orbital_period"))
        self.assumptions = text("", "muted")
        self.field_container = QWidget()
        self.form = QFormLayout(self.field_container)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.form.setVerticalSpacing(9)
        self.earth = checkbox("Use Earth GM (DE440)")
        self.earth.setChecked(True)
        self.earth.toggled.connect(self._adjust_inputs)
        self.rocket_mode = QComboBox()
        accessible(self.rocket_mode, "Rocket propulsion input")
        self.rocket_mode.addItem("Exhaust velocity", "exhaust_velocity")
        self.rocket_mode.addItem("Specific impulse", "specific_impulse")
        self.rocket_mode.currentIndexChanged.connect(self._adjust_inputs)
        self.form.addRow(self.earth)
        self.form.addRow(self.rocket_mode)
        self.fields: dict[str, QuantityInput] = {}
        self.captions: dict[str, QLabel] = {}
        self.calculate_button = action("Calculate")
        accessible(self.calculate_button, "Calculate result")
        self.calculate_button.setProperty("primary", True)
        self.calculate_button.clicked.connect(self._calculate)
        self.message = text("", "error")
        self.message.hide()
        self.passport = PassportPanel()
        self.outputs = self.passport.summary

        left, left_layout = card()
        left_layout.addWidget(text("Orbital mechanics", "title"))
        formula_label = text("&Calculation")
        formula_label.setBuddy(self.formula_choice)
        left_layout.addWidget(formula_label)
        left_layout.addWidget(self.formula_choice)
        left_layout.addWidget(self.assumptions)
        left_layout.addWidget(self.field_container)
        left_layout.addWidget(self.calculate_button)
        left_layout.addWidget(self.message)
        left_layout.addStretch(1)
        self.columns = ResponsiveColumns(left, self.passport)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.columns)
        self.formula_choice.currentIndexChanged.connect(self._rebuild_form)
        self._rebuild_form()

    def _clear_result(self) -> None:
        self.passport.clear()
        self.issue = None
        self.message.hide()

    def _adjust_inputs(self) -> None:
        rocket = self.formula_choice.currentData() == "rocket_equation"
        self.form.setRowVisible(self.earth, not rocket)
        self.form.setRowVisible(self.rocket_mode, rocket)
        hidden = self._inactive_fields()
        for key, control in self.fields.items():
            self.form.setRowVisible(control, key not in hidden)
        self._clear_result()

    def _inactive_fields(self) -> set[str]:
        if self.formula_choice.currentData() == "rocket_equation":
            return {"exhaust_velocity", "specific_impulse"} - {self.rocket_mode.currentData()}
        return {"mu"} if self.earth.isChecked() else set()

    def _rebuild_form(self) -> None:
        while self.form.rowCount() > 2:
            self.form.removeRow(2)
        self.fields.clear()
        self.captions.clear()
        entry = formula(self.formula_choice.currentData())
        self.assumptions.setText(tr(entry.applicability[0], self.language))
        for field in entry.inputs:
            control = QuantityInput(field)
            caption = text("")
            caption.setText(label(field.id, self.language))
            caption.setBuddy(control.entry)
            self.fields[field.id] = control
            self.captions[field.id] = caption
            control.retranslate(self.language)
            self.form.addRow(caption, control)
            control.entry.textChanged.connect(self._clear_result)
            control.entry.returnPressed.connect(self._calculate)
            control.unit.currentIndexChanged.connect(self._clear_result)
        focus_order: list[QWidget] = [self.formula_choice, self.earth, self.rocket_mode]
        for control in self.fields.values():
            focus_order.extend((control.entry, control.unit))
        focus_order.append(self.calculate_button)
        for block in self.passport.blocks:
            focus_order.extend((block.button, block.body))
        focus_order.append(self.passport.export_button)
        for first, second in zip(focus_order, focus_order[1:]):
            QWidget.setTabOrder(first, second)
        self._adjust_inputs()
        self.reflow()

    def reflow(self) -> None:
        for combo in (
            self.formula_choice,
            self.rocket_mode,
            *(control.unit for control in self.fields.values()),
        ):
            fit_combo_text(combo)
        self.columns.reflow()
        self.form.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapAllRows
            if self.columns.stacked
            else QFormLayout.RowWrapPolicy.WrapLongRows
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.reflow()

    def retranslate(self, language: str) -> None:
        self.language = language
        for index in range(self.formula_choice.count()):
            entry = formula(self.formula_choice.itemData(index))
            self.formula_choice.setItemText(index, formula_title(entry.name, language))
        self.rocket_mode.setItemText(0, tr("Exhaust velocity", language))
        self.rocket_mode.setItemText(1, tr("Specific impulse", language))
        entry = formula(self.formula_choice.currentData())
        self.assumptions.setText(tr(entry.applicability[0], language))
        for key, control in self.fields.items():
            self.captions[key].setText(label(key, language))
            control.retranslate(language)
        self.passport.retranslate(language)
        self._show_issue()

    def _show_issue(self) -> None:
        if isinstance(self.issue, CalculationError):
            labels = {key: label(key, self.language) for key in self.fields}
            error = self.issue
            if error.code == "entry_number":
                message = tr("Enter a number for {field}.", self.language).format(
                    field=labels[error.message]
                )
            else:
                message = calculation_message(error, self.language, labels)
        elif self.issue is not None:
            details = str(self.issue) if self.language == "en" else ""
            template = "The result could not be saved to local history. {error}"
            message = tr(template, self.language).format(error=details).strip()
        else:
            return
        self.message.setText(message)
        self.message.show()

    def _calculate(self) -> None:
        self._clear_result()
        try:
            values: dict[str, Quantity | Constant] = {}
            hidden = self._inactive_fields()
            if "mu" in hidden:
                values["mu"] = constant("earth_gm")
            for field_id, control in self.fields.items():
                if field_id not in hidden:
                    value = control.value(self.language)
                    if value is not None:
                        values[field_id] = value
            passport = calculate(self.formula_choice.currentData(), verify=True, **values).to_dict()
            self.passport.present(passport)
            QTimer.singleShot(0, lambda: self.columns.reveal(self.passport))
        except CalculationError as error:
            self.issue = error
            self._show_issue()
            return
        try:
            self.history.add(passport)
        except (OSError, sqlite3.Error) as error:
            self.issue = error
            self._show_issue()


class HistoryRows(QStyledItemDelegate):
    def __init__(self, view: QListWidget) -> None:
        super().__init__(view)
        self.view = view

    def sizeHint(self, option, index) -> QSize:
        width = max(100, self.view.viewport().width() - 24)
        content = option.fontMetrics.boundingRect(
            QRect(0, 0, width, 10000),
            Qt.TextFlag.TextWordWrap | Qt.TextFlag.TextWrapAnywhere,
            index.data(Qt.ItemDataRole.DisplayRole),
        )
        return QSize(width, content.height() + 16)


class HistoryPage(QWidget):
    def __init__(self, history: History) -> None:
        super().__init__()
        self.history = history
        self.language = "en"
        self.entries = QListWidget()
        accessible(self.entries, "Saved calculations")
        self.entries.setWordWrap(True)
        self.entries.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.entries.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.entries.setItemDelegate(HistoryRows(self.entries))
        self.entries.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.entries.setMinimumHeight(170)
        self.entries.currentItemChanged.connect(self._selection_changed)
        self.entries.itemActivated.connect(self.open_selected)
        self.message = text("", "muted")
        self.open_button = action("Open selected result")
        self.open_button.clicked.connect(self.open_selected)
        self.clear_button = action("Clear history…")
        self.clear_button.clicked.connect(self.clear_history)
        self.passport = PassportPanel(show_outputs=True)

        left, layout = card()
        layout.addWidget(text("History", "title"))
        layout.addWidget(self.message)
        layout.addWidget(self.entries, 1)
        layout.addWidget(self.open_button)
        layout.addWidget(self.clear_button)
        self.columns = ResponsiveColumns(left, self.passport)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.columns)
        self._selection_changed()

    def _selection_changed(self) -> None:
        self.open_button.setEnabled(self.entries.currentItem() is not None)

    def retranslate(self, language: str) -> None:
        self.language = language
        self.passport.retranslate(language)
        if self.isVisible():
            self.refresh(preserve=True)

    def refresh(self, *, preserve: bool = False) -> None:
        selected = self.entries.currentItem()
        selected_id = selected.data(Qt.ItemDataRole.UserRole) if preserve and selected else None
        opened = self.passport.payload if preserve else None
        self.entries.clear()
        if opened is None:
            self.passport.clear()
        self.clear_button.setEnabled(False)
        self._selection_changed()
        try:
            for item_id, saved_at, stored in self.history.snapshots():
                try:
                    passport = json.loads(stored)
                    if not isinstance(passport, dict):
                        continue
                    status = tr(result_status(passport).capitalize(), self.language)
                    local = (
                        datetime.fromisoformat(saved_at).astimezone().strftime("%Y-%m-%d  %H:%M")
                    )
                    title = formula_title(passport["formula_name"], self.language)
                    summary = history_summary(passport, self.language)
                except (IndexError, StopIteration, ValueError, KeyError, TypeError):
                    continue
                item = QListWidgetItem(f"{title} · {status}\n{summary}\n{local}")
                item.setData(Qt.ItemDataRole.UserRole, item_id)
                self.entries.addItem(item)
                if selected_id == item_id:
                    self.entries.setCurrentItem(item)
            has_entries = bool(self.entries.count())
            self.message.setText(
                tr(
                    "Saved on this device." if has_entries else "No saved calculations.",
                    self.language,
                )
            )
            self.clear_button.setEnabled(has_entries)
        except (OSError, sqlite3.Error, ValueError) as error:
            self._failure("Local history could not be read. {error}", error)

    def _failure(self, template: str, error: Exception) -> None:
        details = str(error) if self.language == "en" else tr(str(error), self.language)
        if self.language == "ru" and details == str(error):
            details = ""
        self.message.setText(tr(template, self.language).format(error=details).strip())

    def open_selected(self) -> None:
        item = self.entries.currentItem()
        if item is None:
            return
        self.passport.clear()
        try:
            self.passport.present(self.history.read(item.data(Qt.ItemDataRole.UserRole)))
            QTimer.singleShot(0, lambda: self.columns.reveal(self.passport))
        except (OSError, sqlite3.Error, IndexError, KeyError, ValueError, TypeError) as error:
            self._failure("The saved result could not be displayed. {error}", error)

    def clear_history(self) -> None:
        answer = QMessageBox.question(
            self,
            tr("Clear local history", self.language),
            tr("Remove all saved calculations from this device?", self.language),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.history.clear()
        except (OSError, sqlite3.Error) as error:
            self._failure("Local history could not be cleared. {error}", error)
        else:
            self.refresh()


class MainWindow(QMainWindow):
    def __init__(self, app: QApplication, history: History, settings: QSettings) -> None:
        super().__init__()
        self.app = app
        self.settings = settings
        self.qt_translator = QTranslator(self)
        self.theme = DesktopTheme(app)
        self.setWindowTitle("cloveY")
        self.setWindowIcon(window_icon())
        self.resize(1100, 760)
        self.setMinimumSize(760, 550)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(20, 16, 20, 20)
        root_layout.setSpacing(14)
        header = QFrame()
        header.setObjectName("header")
        header_layout = QGridLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)
        header_layout.setHorizontalSpacing(10)
        self.header_logo = QLabel()
        self.header_logo.setFixedSize(24, 24)
        header_layout.addWidget(self.header_logo, 0, 0)
        header_layout.addWidget(text("cloveY", "heading"), 0, 1)

        self.pages = QStackedWidget()
        self.navigation = QWidget()
        navigation_layout = QGridLayout(self.navigation)
        navigation_layout.setContentsMargins(0, 0, 0, 0)
        navigation_layout.setSpacing(8)
        self.navigation_layout = navigation_layout
        self.navigation_positions: list[tuple[int, int]] = []
        self.nav_buttons: list[QPushButton] = []
        for index, name in enumerate(("&Home", "&Calculate", "H&istory", "&About")):
            button = action(name)
            button.setCheckable(True)
            button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            button.clicked.connect(lambda _checked=False, page=index: self.show_page(page))
            self.nav_buttons.append(button)
            navigation_layout.addWidget(button, 0, index)
        header_layout.addWidget(self.navigation, 0, 2)
        header_layout.setColumnStretch(3, 1)

        self.preferences = QWidget()
        preferences_layout = QHBoxLayout(self.preferences)
        preferences_layout.setContentsMargins(0, 0, 0, 0)
        preferences_layout.setSpacing(8)

        self.theme_choice = QComboBox()
        accessible(self.theme_choice, "Color theme")
        self.theme_choice.addItem("Dark", "dark")
        self.theme_choice.addItem("Light", "light")
        theme_index = self.theme_choice.findData(settings.value("theme", "dark", type=str))
        self.theme_choice.setCurrentIndex(max(theme_index, 0))
        self.theme_choice.currentIndexChanged.connect(self._apply_appearance)
        preferences_layout.addWidget(self.theme_choice)

        self.text_scale = QComboBox()
        accessible(self.text_scale, "Text size")
        self.text_scale.setMinimumContentsLength(5)
        self.text_scale.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        for scale in (100, 125, 150, 175, 200):
            self.text_scale.addItem(f"{scale}%", scale)
        scale_index = self.text_scale.findData(settings.value("text_size", 100, type=int))
        self.text_scale.setCurrentIndex(max(scale_index, 0))
        self.text_scale.currentIndexChanged.connect(self._apply_appearance)
        preferences_layout.addWidget(self.text_scale)
        self.language_choice = QComboBox()
        accessible(self.language_choice, "Language")
        self.language_choice.addItem("English", "en")
        self.language_choice.addItem("Русский", "ru")
        language_index = self.language_choice.findData(settings.value("language", "en", type=str))
        self.language_choice.setCurrentIndex(max(language_index, 0))
        self.language_choice.currentIndexChanged.connect(self._apply_language)
        preferences_layout.addWidget(self.language_choice)
        header_layout.addWidget(self.preferences, 0, 4)
        self.header_layout = header_layout
        self.header_arrangement = (False, False)
        root_layout.addWidget(header)

        self.home_page = self._home()
        self.calculator = Calculator(history)
        self.history_page = HistoryPage(history)
        self.about_page = self._about()
        for page in (self.home_page, self.calculator, self.history_page, self.about_page):
            self.pages.addWidget(page)
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        header_focus: list[QWidget] = [
            *self.nav_buttons,
            self.theme_choice,
            self.text_scale,
            self.language_choice,
        ]
        for first, second in zip(header_focus, header_focus[1:]):
            QWidget.setTabOrder(first, second)
        self._apply_appearance()
        self._apply_language()
        self.show_page(0)

    def _home(self) -> QScrollArea:
        page = QWidget()
        page.setProperty("clearBackground", True)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        self.hero = Hero()
        hero_layout = QHBoxLayout(self.hero)
        hero_layout.setContentsMargins(30, 20, 36, 20)
        copy = QVBoxLayout()
        copy.addWidget(text("cloveY", "wordmark"))
        copy.addWidget(text("Verifiable aerospace calculations", "heading"))
        self.hero_logo = QLabel()
        self.hero_logo.setFixedSize(108, 108)
        hero_layout.addLayout(copy, 1)
        hero_layout.addWidget(self.hero_logo)
        layout.addWidget(self.hero)

        module, body = card()
        body.addWidget(text("Orbital mechanics", "title"))
        body.addWidget(
            text(
                "Six calculations for orbital speeds, escape, period, transfers and rocket Δv.",
                "muted",
            )
        )
        open_module = action("Open orbital mechanics")
        open_module.setProperty("primary", True)
        open_module.clicked.connect(lambda: self.show_page(1))
        body.addWidget(open_module, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(module)
        self.grid_button = checkbox("Show warped grid")
        self.grid_button.setChecked(bool(self.settings.value("grid", False, type=bool)))
        self.grid_button.toggled.connect(self._toggle_grid)
        layout.addWidget(self.grid_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)
        return scroll(page)

    def _about(self) -> QScrollArea:
        panel, layout = card()
        layout.addWidget(text("About and limitations", "title"))
        layout.addWidget(text(EDUCATIONAL_USE, "heading"))
        layout.addWidget(
            text(
                "The orbital model assumes two bodies and idealized orbits or impulsive "
                "maneuvers. The rocket equation assumes constant exhaust velocity and "
                "omits gravity and drag losses. See the passport for the scope of each formula."
            )
        )
        layout.addWidget(
            text(
                "Every result includes its verification status. Unverified results require "
                "independent review. History and exports are stored on this device."
            )
        )
        layout.addWidget(
            text(
                "cloveY is open source under Apache License 2.0. The desktop uses Qt and "
                "PySide6 under LGPLv3 and Inter under the SIL Open Font License."
            )
        )
        layout.addStretch(1)
        return scroll(panel)

    def _toggle_grid(self, enabled: bool) -> None:
        self.settings.setValue("grid", enabled)
        self.hero.grid_visible = enabled
        self.hero.update()

    def _apply_appearance(self) -> None:
        theme = self.theme_choice.currentData()
        scale = self.text_scale.currentData()
        self.settings.setValue("theme", theme)
        self.settings.setValue("text_size", scale)
        self.theme.apply(theme, scale)
        self.header_logo.setPixmap(waypoint(theme, 24))
        self.hero_logo.setPixmap(waypoint(theme, 108))
        self._toggle_grid(self.grid_button.isChecked())
        self._adapt_layout()

    def _apply_language(self) -> None:
        language = self.language_choice.currentData()
        self.settings.setValue("language", language)
        QLocale.setDefault(QLocale("ru_RU" if language == "ru" else "en_US"))
        self.app.removeTranslator(self.qt_translator)
        translations = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if language == "ru" and self.qt_translator.load("qtbase_ru", translations):
            self.app.installTranslator(self.qt_translator)
        for widget in self.findChildren(QWidget):
            source = widget.property("textSource")
            if source and isinstance(widget, (QPushButton, QCheckBox, QLabel)):
                widget.setText(tr(source, language))
            name = widget.property("accessibleSource")
            if name:
                widget.setAccessibleName(tr(name, language))
        self.theme_choice.setItemText(0, tr("Dark", language))
        self.theme_choice.setItemText(1, tr("Light", language))
        self.calculator.retranslate(language)
        self.history_page.retranslate(language)
        self._adapt_layout()

    def _adapt_layout(self) -> None:
        scale = self.text_scale.currentData()
        available = max(240, self.width() - 66)
        for combo in (self.theme_choice, self.text_scale, self.language_choice):
            fit_combo_text(combo)
        widths = []
        for button in self.nav_buttons:
            bold = QFont(button.font())
            bold.setWeight(QFont.Weight.DemiBold)
            width = max(
                button.sizeHint().width(),
                QFontMetrics(bold).horizontalAdvance(button.text().replace("&", "")) + 34,
            )
            if button.minimumWidth() != width:
                button.setMinimumWidth(width)
            widths.append(width)
        preferred = self.preferences.sizeHint().width()
        brand_space = 160 if scale >= 175 else 132
        preferences_below = preferred + brand_space > available
        nav_below = sum(widths) + 24 + preferred + brand_space > available
        arrangement = (nav_below, preferences_below)
        if arrangement != self.header_arrangement:
            self.header_arrangement = arrangement
            if preferences_below:
                self.header_layout.addWidget(
                    self.preferences, 1, 0, 1, 5, Qt.AlignmentFlag.AlignLeft
                )
            else:
                self.header_layout.addWidget(self.preferences, 0, 4)
            if nav_below:
                self.header_layout.addWidget(
                    self.navigation,
                    2 if preferences_below else 1,
                    0,
                    1,
                    5,
                    Qt.AlignmentFlag.AlignLeft,
                )
            else:
                self.header_layout.addWidget(self.navigation, 0, 2)
        positions: list[tuple[int, int]] = []
        row = column = used = 0
        for width in widths:
            if column and used + width > available:
                row += 1
                column = used = 0
            positions.append((row, column))
            column += 1
            used += width + 8
        if positions != self.navigation_positions:
            self.navigation_positions = positions
            for button, (row, column) in zip(self.nav_buttons, positions):
                self.navigation_layout.addWidget(button, row, column)
        self.calculator.reflow()
        self.history_page.columns.reflow()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "history_page"):
            self._adapt_layout()

    def show_page(self, index: int) -> None:
        for button_index, button in enumerate(self.nav_buttons):
            button.setChecked(button_index == index)
        self.pages.setCurrentIndex(index)
        if index == 2:
            self.history_page.refresh()
        self.nav_buttons[index].setFocus()


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("clovey")
    app.setApplicationDisplayName("cloveY")
    app.setWindowIcon(window_icon())
    # The optional grid is static. These flags also disable platform UI animation
    # effects when Windows asks for reduced motion.
    if reduced_motion():
        app.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, False)
        app.setEffectEnabled(Qt.UIEffect.UI_AnimateMenu, False)
        app.setEffectEnabled(Qt.UIEffect.UI_FadeMenu, False)
    local = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    path = Path(local) / "history.sqlite3"
    settings = QSettings(str(Path(local) / "settings.ini"), QSettings.Format.IniFormat)
    window = MainWindow(app, History(path), settings)
    window.show()
    return app.exec()
