"""English and Russian text for the desktop and exported passports."""

from __future__ import annotations

import re

from clovey import CalculationError

_RU_UNIT_SYMBOLS = {
    "m": "м",
    "km": "км",
    "cm": "см",
    "mm": "мм",
    "mi": "ми",
    "ft": "фт",
    "kg": "кг",
    "g": "г",
    "t": "т",
    "tonne": "т",
    "lb": "фунт",
    "s": "с",
    "ms": "мс",
    "min": "мин",
    "h": "ч",
    "J": "Дж",
    "joule": "Дж",
    "N": "Н",
    "newton": "Н",
    "Hz": "Гц",
    "hertz": "Гц",
    "rad": "рад",
    "radian": "рад",
    "percent": "%",
}
_EXPONENTS = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")


def display_unit(unit: str, language: str = "en") -> str:
    """Localize a stored unit's presentation without interpreting or converting it."""
    if language != "ru":
        return unit
    localized = re.sub(r"[A-Za-z]+", lambda match: _RU_UNIT_SYMBOLS.get(match[0], match[0]), unit)
    return re.sub(r"(?:\*\*|\^)([+-]?\d+)", lambda match: match[1].translate(_EXPONENTS), localized)


RU = {
    "&Home": "&Главная",
    "&Calculate": "&Расчёт",
    "H&istory": "&История",
    "&About": "&О проекте",
    "Color theme": "Цветовая тема",
    "Text size": "Размер текста",
    "Language": "Язык",
    "Dark": "Тёмная",
    "Light": "Светлая",
    "Verifiable aerospace calculations": "Проверяемые аэрокосмические расчёты",
    "Orbital mechanics": "Орбитальная механика",
    "Six calculations for orbital speeds, escape, period, transfers and rocket Δv.": (
        "Шесть расчётов: орбитальная скорость, скорость убегания, период, переход и Δv ракеты."
    ),
    "Open orbital mechanics": "Открыть орбитальную механику",
    "Show warped grid": "Показать искривлённую сетку",
    "About and limitations": "О проекте и ограничениях",
    "For education and preliminary estimates only. Do not use cloveY for flight or other safety-critical decisions.": (
        "Для обучения и предварительных оценок. Не используйте cloveY для полётов и решений, связанных с безопасностью."
    ),
    "The orbital model assumes two bodies and idealized orbits or impulsive maneuvers. The rocket equation assumes constant exhaust velocity and omits gravity and drag losses. See the passport for the scope of each formula.": (
        "Орбитальная модель описывает задачу двух тел, идеализированные орбиты и импульсные манёвры. "
        "В ракетном уравнении скорость истечения постоянна, а потери на гравитацию и сопротивление не учитываются. "
        "Границы применимости каждой формулы указаны в паспорте."
    ),
    "Every result includes its verification status. Unverified results require independent review. History and exports are stored on this device.": (
        "У каждого результата есть статус проверки. Непроверенные результаты требуют независимой проверки. "
        "История и экспорт сохраняются на этом устройстве."
    ),
    "cloveY is open source under Apache License 2.0. The desktop uses Qt and PySide6 under LGPLv3 and Inter under the SIL Open Font License.": (
        "Код cloveY открыт по лицензии Apache 2.0. Приложение использует Qt и PySide6 по LGPLv3 "
        "и шрифт Inter по лицензии SIL Open Font License."
    ),
    "Calculation": "Вид расчёта",
    "&Calculation": "&Вид расчёта",
    "Use Earth GM (DE440)": "Использовать GM Земли (DE440)",
    "Rocket propulsion input": "Параметр ракетного двигателя",
    "Exhaust velocity": "Скорость истечения",
    "Specific impulse": "Удельный импульс",
    "Calculate": "Рассчитать",
    "Calculate result": "Рассчитать результат",
    "Optional": "Необязательно",
    "ratio": "доля",
    "{field} unit": "Единица измерения: {field}",
    "Enter a number for {field}.": "Введите число в поле «{field}».",
    "The result could not be saved to local history. {error}": "Не удалось сохранить результат в историю. {error}",
    "Saved calculations": "Сохранённые расчёты",
    "Open selected result": "Открыть выбранный результат",
    "Clear history…": "Очистить историю…",
    "History": "История",
    "Saved on this device.": "Расчёты сохранены на этом устройстве.",
    "No saved calculations.": "Сохранённых расчётов пока нет.",
    "Local history could not be read. {error}": "Не удалось прочитать историю. {error}",
    "The saved result could not be displayed. {error}": "Не удалось открыть сохранённый результат. {error}",
    "Local history could not be cleared. {error}": "Не удалось очистить историю. {error}",
    "Clear local history": "Очистить локальную историю",
    "Remove all saved calculations from this device?": "Удалить все сохранённые расчёты с этого устройства?",
    "The saved result does not contain a recognized verification status.": "В сохранённом результате нет известного статуса проверки.",
    "This result is no longer in the history.": "Этого результата больше нет в истории.",
    "The saved passport is invalid.": "Сохранённый паспорт повреждён.",
    "Result passport": "Паспорт результата",
    "Result passport details": "Подробности паспорта результата",
    "No result yet": "Результата пока нет",
    "Choose a calculation, enter the values and select Calculate. The result, check status and assumptions appear here.": (
        "Выберите вид расчёта, введите значения и нажмите «Рассчитать». Здесь появятся результат, статус проверки и допущения."
    ),
    "Select a saved calculation to see its result and passport.": "Выберите сохранённый расчёт, чтобы увидеть результат и паспорт.",
    "Result verification status": "Статус проверки результата",
    "Main assumption": "Главное допущение",
    "Export Markdown…": "Экспорт в Markdown…",
    "Export result and passport": "Экспорт результата и паспорта",
    "Choose a local drive": "Выберите локальный диск",
    "Exports are stored on this device.": "Файлы экспорта сохраняются на этом устройстве.",
    "Export could not be saved": "Не удалось сохранить экспорт",
    "Result": "Результат",
    "Verified": "Проверено",
    "Cross-checked": "Сверено",
    "Unverified": "Не проверено",
    "UNVERIFIED — review before use": "НЕ ПРОВЕРЕНО — проверьте перед использованием",
    "passed": "пройдена",
    "failed": "не пройдена",
    "unverified": "не подтверждена",
    "Independent check": "Независимая проверка",
    "Independent numerical check": "Независимая численная проверка",
    "Consistency check": "Проверка согласованности",
    "Result check": "Проверка результата",
    "Formula evidence": "Проверка формулы",
    "Independent numerical test": "Независимый численный тест",
    "Published example test": "Тест по опубликованному примеру",
    "These tests cover reference cases. They are not rerun for these inputs.": (
        "Эти тесты проверяют эталонные примеры. Для введённых значений они не запускаются."
    ),
    "This balance reuses the speed equation. It checks consistency and does not independently confirm this result.": (
        "В балансе используется то же уравнение скорости. Он проверяет согласованность и не подтверждает результат независимо."
    ),
    "This check confirms the zero-transfer boundary without integrating an orbit.": (
        "Эта проверка подтверждает нулевой переход на границе применимости без интегрирования орбиты."
    ),
    "Disabled by caller": "Отключена при вызове",
    "The independent check was skipped.": "Проверка результата пропущена.",
    "The result check was skipped.": "Проверка результата пропущена.",
    "The check exceeded numeric range.": "Числа вышли за пределы диапазона проверки.",
    "Compared quantities": "Сравниваемые величины",
    "No numerical comparison is available.": "Численное сравнение недоступно.",
    "{name}: calculated {value}, reference {reference}, absolute tolerance {tolerance}": (
        "{name}: расчёт {value}, эталон {reference}, абсолютный допуск {tolerance}"
    ),
    "Source": "Источники",
    "Assumptions": "Допущения",
    "Applicability": "Применимость",
    "Inputs as entered": "Введённые данные",
    "Normalized inputs": "Входные данные в СИ",
    "Constants": "Константы",
    "Formula": "Формула",
    "Inputs, constants and formula": "Входные данные, константы и формула",
    "Accessed {date}.": "Дата обращения: {date}.",
    "Edition": "Издание",
    "Reference": "Раздел источника",
    "Ideal rocket equation": "Идеальное уравнение Циолковского",
    "Circular orbital speed": "Скорость на круговой орбите",
    "Parabolic escape speed": "Скорость убегания",
    "Vis-viva (orbital speed and energy)": "vis-viva (орбитальная скорость и энергия)",
    "Keplerian orbital period": "Кеплеровский период орбиты",
    "Two-impulse Hohmann transfer": "Двухимпульсный переход Гомана",
    "Gravitational parameter (GM)": "Гравитационный параметр (GM)",
    "Distance from center": "Расстояние от центра",
    "Surface radius": "Радиус поверхности",
    "Semimajor axis": "Большая полуось",
    "Eccentricity": "Эксцентриситет",
    "Departure radius": "Начальный радиус",
    "Arrival radius": "Конечный радиус",
    "Velocity change (Δv)": "Изменение скорости (Δv)",
    "Departure impulse (Δv)": "Первый импульс (Δv)",
    "Arrival impulse (Δv)": "Второй импульс (Δv)",
    "Total Δv": "Суммарное Δv",
    "Initial mass": "Начальная масса",
    "Final mass": "Конечная масса",
    "Speed": "Скорость",
    "Specific energy": "Удельная энергия",
    "Period": "Период",
    "Transfer time": "Время перехода",
    "Closure position": "Невязка положения",
    "Closure velocity": "Невязка скорости",
    "Acceleration ratio": "Отношение ускорений",
    "Earth geocentric gravitational parameter": "Геоцентрический гравитационный параметр Земли",
    "WGS 84 Earth equatorial radius": "Экваториальный радиус Земли по WGS 84",
    "Conventional standard acceleration of gravity": "Стандартное ускорение свободного падения",
    "TDB-compatible DE440 parameter": "Параметр DE440, совместимый со шкалой TDB",
    "Not applicable to a defining ellipsoid length": "Шкала времени неприменима к длине эллипсоида",
    "Not applicable to a conventional conversion factor": "Шкала времени неприменима к коэффициенту пересчёта",
    "OpenStax, College Physics, §8.7, Eqs. 8.80–8.82": "OpenStax, College Physics, §8.7, ур. 8.80–8.82",
    "Curtis, 1st ed., Examples 2.3 and 6.3(a), pp. 53–54, 265": "Curtis, 1-е изд., примеры 2.3 и 6.3(a), с. 53–54 и 265",
    "OpenStax, University Physics Vol. 1, §13.3, Example 13.7": "OpenStax, University Physics, т. 1, §13.3, пример 13.7",
    "Curtis, 1st ed., Example 2.5, pp. 61–62": "Curtis, 1-е изд., пример 2.5, с. 61–62",
    "Curtis, 1st ed., Example 2.5(f), pp. 61–62": "Curtis, 1-е изд., пример 2.5(f), с. 61–62",
    "Curtis, 1st ed., Example 6.3(k)–(l), pp. 265–268": "Curtis, 1-е изд., пример 6.3(k)–(l), с. 265–268",
    "Ideal Rocket Equation, equivalent exit velocity and mass ratio": "Идеальное ракетное уравнение, эффективная скорость истечения и отношение масс",
    "Orbital Maneuvers, Impulsive Maneuvers, ideal rocket equation": "Орбитальные манёвры, импульсные манёвры, идеальное ракетное уравнение",
    "The Orbit Equation, Circular Orbits, Eq. 131": "Уравнение орбиты, круговые орбиты, ур. 131",
    "The Orbit Equation, Parabolic Trajectories, Eqs. 154–155": "Уравнение орбиты, параболические траектории, ур. 154–155",
    "Constants of Orbital Motion, Energy Is Conserved In Orbital Motion, Eq. 95": "Константы орбитального движения, сохранение энергии, ур. 95",
    "The Orbit Equation, Elliptical Orbits, Specific Energy, Eq. 144": "Уравнение орбиты, эллиптические орбиты, удельная энергия, ур. 144",
    "1st edition, Elsevier Butterworth-Heinemann, 2005": "1-е издание, Elsevier Butterworth-Heinemann, 2005",
    "Chapter 2, §2.5, pp. 50–51, Eq. 2.47; §2.7, p. 59, Eqs. 2.70–2.71": "Глава 2, §2.5, с. 50–51, ур. 2.47. §2.7, с. 59, ур. 2.70–2.71",
    "The Orbit Equation, Elliptical Orbits, Period, Eq. 148": "Уравнение орбиты, эллиптические орбиты, период, ур. 148",
    "Orbital Maneuvers, Hohmann Transfer, Eqs. 328–334": "Орбитальные манёвры, переход Гомана, ур. 328–334",
    "Chapter 6, §6.3, pp. 257–258, Fig. 6.2; half period from Chapter 2, §2.7, Eq. 2.73": "Глава 6, §6.3, с. 257–258, рис. 6.2. Полупериод: глава 2, §2.7, ур. 2.73",
    "Planetary Masses, DE440, Earth row; Park et al. (2021), Table 2, p. 5": "Планетные массы, DE440, строка Земли. Park и др. (2021), табл. 2, с. 5",
    "NGA.STND.0036 v1.0.0 (2014), Table 3.1, semimajor axis": "NGA.STND.0036 v1.0.0 (2014), табл. 3.1, большая полуось",
    "1901 proceedings, p. 70, declaration 3": "Труды 1901 года, с. 70, декларация 3",
    "Constant effective exhaust velocity.": "Эффективная скорость истечения постоянна.",
    "No gravity or aerodynamic losses.": "Потери на гравитацию и сопротивление не учитываются.",
    "Ideal speed increment along the thrust direction.": "Идеальное приращение скорости направлено вдоль тяги.",
    "Initial mass is at least final mass, and both are positive.": "Обе массы положительны. Начальная масса не меньше конечной.",
    "Supply exactly one positive exhaust velocity or specific impulse.": "Задайте один положительный параметр: скорость истечения или удельный импульс.",
    "Equal masses imply zero speed increment.": "При равных массах приращение скорости равно нулю.",
    "Newtonian two-body motion with a spherical central body and no perturbations.": "Ньютоновская задача двух тел со сферическим центральным телом, без возмущений.",
    "The orbit is circular. Speed is measured relative to the central body.": "Орбита круговая. Скорость измеряется относительно центрального тела.",
    "Positive gravitational parameter and orbital radius.": "Гравитационный параметр и радиус орбиты положительны.",
    "Radius is measured from the center, outside the central body.": "Радиус отсчитывается от центра за пределами центрального тела.",
    "Isolated Newtonian two-body system.": "Изолированная ньютоновская система двух тел.",
    "Parabolic escape, with zero asymptotic speed.": "Убегание по параболе с нулевой скоростью на бесконечности.",
    "No atmosphere, rotation correction or external gravitational forces.": "Атмосфера, вращение и внешние гравитационные силы не учитываются.",
    "Positive gravitational parameter and radius measured from the center.": "Гравитационный параметр и радиус от центра положительны.",
    "The trajectory must clear the central body.": "Траектория не должна пересекать центральное тело.",
    "Conservative Newtonian two-body motion.": "Ньютоновская задача двух тел с сохранением энергии.",
    "Energy is per unit mass and speed is relative to the central body.": "Энергия отнесена к единице массы. Скорость измеряется относительно центрального тела.",
    "Bound circular or elliptical orbits with positive mu and semimajor axis.": "Замкнутые круговые или эллиптические орбиты с положительными GM и большой полуосью.",
    "Radius from the center satisfies 0 < r < 2a. Inputs describe a point outside the central body.": "Радиус от центра удовлетворяет 0 < r < 2a. Точка находится за пределами центрального тела.",
    "The numerical check uses an ellipse with the stated semimajor axis and the supplied radius as an apsis.": "Численная проверка использует эллипс с заданной большой полуосью и заданным радиусом в апсиде.",
    "Bound Newtonian two-body orbit with no perturbations.": "Замкнутая ньютоновская орбита двух тел без возмущений.",
    "Eccentricity specifies the orbit used by the numerical check.": "Эксцентриситет задаёт орбиту для численной проверки.",
    "Positive gravitational parameter and semimajor axis.": "Гравитационный параметр и большая полуось положительны.",
    "Eccentricity must satisfy 0 <= e < 1. The entire orbit is outside the central body.": "Эксцентриситет удовлетворяет 0 ≤ e < 1. Орбита целиком находится за пределами центрального тела.",
    "Coplanar, co-directional circular orbits around the same body.": "Компланарные круговые орбиты одного направления вокруг одного тела.",
    "Two instantaneous tangential impulses.": "Два мгновенных касательных импульса.",
    "Newtonian two-body coast without perturbations.": "Пассивный полёт в ньютоновской задаче двух тел без возмущений.",
    "Positive signed impulses accelerate along the motion. Negative values brake.": "Положительные импульсы разгоняют, отрицательные тормозят.",
    "Positive gravitational parameter and both radii measured from the center.": "Гравитационный параметр и оба радиуса от центра положительны.",
    "Both circular orbits and the transfer ellipse are outside the central body.": "Круговые орбиты и переходный эллипс лежат за пределами центрального тела.",
    "Equal radii denote no maneuver. Both impulses, the total and the elapsed transfer time are then zero.": "При равных радиусах манёвр не нужен. Оба импульса, их сумма и время перехода равны нулю.",
    "The WGS 84 equatorial radius is the reference surface.": "За опорную поверхность принят экваториальный радиус WGS 84.",
    "The caller must confirm clearance from the central body.": "Проверьте, что орбита не пересекает центральное тело.",
    "Composite Simpson integration of acceleration versus retained mass": "Составной метод Симпсона для интеграла по оставшейся массе",
    "The final mass is below the quadrature's normalized resolution.": "Конечная масса меньше разрешения нормированного численного интегрирования.",
    "The mass integral did not converge within the check budget.": "Интеграл по массе не сошёлся за отведённое число шагов.",
    "Integrated the momentum balance from initial to final mass.": "Баланс импульса проинтегрирован от начальной до конечной массы.",
    "Radial Newtonian force balance": "Радиальный баланс сил по Ньютону",
    "Centripetal acceleration divided by gravitational acceleration.": "Центростремительное ускорение поделено на гравитационное.",
    "Composite Simpson integration of gravitational work to infinity": "Составной метод Симпсона для работы против притяжения до бесконечности",
    "Equated the integrated gravitational work per unit mass to initial kinetic energy.": "Работа на единицу массы приравнена к начальной удельной кинетической энергии.",
    "Newtonian two-body RK4 with step refinement and axis crossings": "Численное решение задачи двух тел методом RK4 с уточнением шага и поиском пересечений оси",
    "Orbit check requires eccentricity at most 0.85 and convergent step refinement.": "Проверка орбиты требует эксцентриситет не более 0,85 и сходимость при уточнении шага.",
    "The next upward crossing returns to the starting apsis after one revolution.": "Следующее пересечение оси в восходящем направлении возвращает тело в начальную апсиду после полного оборота.",
    "Integrated from the opposite apsis and measured speed and energy at arrival.": "Траектория проинтегрирована от противоположной апсиды. В точке прибытия измерены скорость и энергия.",
    "Equal-orbit boundary": "Граничный случай совпадающих орбит",
    "Coincident circular orbits require no impulses or coast.": "При совпадающих круговых орбитах импульсы и время перелёта равны нулю.",
    "Measured the opposite-axis arrival and compared arrival radius, coast time and impulses.": "Найдено пересечение противоположной полуоси. Сравнены конечный радиус, время перелёта и импульсы.",
    "The result is outside floating-point range.": "Результат выходит за пределы числового диапазона.",
    "The orbital radius or periapsis must clear the reference surface.": "Радиус орбиты или перицентр должен находиться выше опорной поверхности.",
    "Initial mass must be at least as large as final mass.": "Начальная масса должна быть не меньше конечной.",
    "For a bound orbit, the radius must be smaller than twice the semimajor axis.": "На замкнутой орбите радиус должен быть меньше удвоенной большой полуоси.",
    "Orbital period requires eccentricity in [0, 1) for a bound orbit.": "Для расчёта периода замкнутой орбиты нужен эксцентриситет от 0 включительно до 1.",
    "Check the values and units for this calculation.": "Проверьте исходные значения и единицы измерения.",
    "{field} must be positive.": "Значение в поле «{field}» должно быть положительным.",
    "{field} requires a finite real number.": "Введите конечное число в поле «{field}».",
    "The local data could not be accessed.": "Не удалось получить доступ к локальным данным.",
}


def tr(message: str, language: str = "en") -> str:
    return RU.get(message, message) if language == "ru" else message


def formula_title(name: str, language: str = "en") -> str:
    if name == "Vis-viva for bound orbits":
        name = "Vis-viva (orbital speed and energy)"
    return tr(name, language)


def calculation_message(error: CalculationError, language: str, fields: dict[str, str]) -> str:
    message = error.message
    if language != "ru" or error.code == "entry_number":
        return message
    if message in RU:
        return RU[message]
    for field_id, name in fields.items():
        for template in ("{field} must be positive.", "{field} requires a finite real number."):
            if message == template.format(field=field_id):
                return RU[template].format(field=name)
    return RU["Check the values and units for this calculation."]
