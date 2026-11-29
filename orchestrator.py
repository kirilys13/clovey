"""Перевод условия, проверка формальной модели и до двух исправлений."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
from typing import Any, Protocol

from stage0_llm import Stage0Error, Stage0LLM
from stage1_math_engine import ModelError, solve_model


class Translator(Protocol):
    def translate(self, query: str, feedback: str | None = None) -> str: ...


MAX_JSON_CHARS = 32_768


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Повтор ключа {key!r} в одном объекте.")
        obj[key] = value
    return obj


def _reject_nonfinite(value: str) -> None:
    raise ValueError(f"Значение {value} недопустимо в JSON.")


def parse_translation(raw: str) -> dict:
    """Accept exactly one JSON object. Reject duplicates and non-standard constants."""
    if not isinstance(raw, str) or len(raw) > MAX_JSON_CHARS:
        raise ValueError(f"Ожидается JSON-текст длиной до {MAX_JSON_CHARS} символов.")
    try:
        obj = json.loads(raw, object_pairs_hook=_unique_keys, parse_constant=_reject_nonfinite)
    except RecursionError as exc:
        raise ValueError("Превышена глубина вложенности JSON.") from exc
    if not isinstance(obj, dict):
        raise ValueError("Верхний уровень JSON должен быть объектом.")
    return obj


def _feedback(error: dict, draft: str) -> str:
    return (
        f"Код проверки: {error['code']}. Диагностика: {error['message']}\n"
        "Сверь предыдущий перевод с исходным условием. Исправь ошибки перевода. "
        "Сохрани все заданные факты, ограничения, единицы и цель. Если исходные условия "
        "действительно несовместимы, верни верную модель с обоими условиями.\n"
        f"Предыдущий перевод:\n{draft[:MAX_JSON_CHARS]}"
    )


def run_query(translator: Translator, query: str, max_attempts: int = 3) -> dict:
    """Return the proof or diagnostic, translated models and wall time for each call."""
    if type(max_attempts) is not int or not 1 <= max_attempts <= 3:
        raise ValueError("Число попыток должно быть целым от 1 до 3.")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Введите непустое условие задачи.")

    attempts = []
    feedback = None
    for _ in range(max_attempts):
        attempt: dict[str, Any] = {
            "model": None,
            "stage0_seconds": 0.0,
            "stage1_seconds": 0.0,
            "error": None,
        }
        attempts.append(attempt)
        started = perf_counter()
        try:
            draft = translator.translate(query, feedback=feedback)
        except Stage0Error as exc:
            error = {"code": "stage0_error", "message": str(exc)}
            attempt["error"] = error
            return {"status": "error", "result": None, "error": error, "attempts": attempts}
        finally:
            attempt["stage0_seconds"] = perf_counter() - started

        started = perf_counter()
        try:
            try:
                model = parse_translation(draft)
            except ValueError as exc:
                error = {"code": "invalid_json", "message": str(exc)}
            else:
                attempt["model"] = model
                try:
                    result = solve_model(model)
                except ModelError as exc:
                    error = {"code": exc.code, "message": str(exc), "details": exc.details}
                else:
                    return {
                        "status": "solved",
                        "result": result,
                        "error": None,
                        "attempts": attempts,
                    }
        finally:
            attempt["stage1_seconds"] = perf_counter() - started

        attempt["error"] = error
        feedback = _feedback(error, draft if isinstance(draft, str) else "")

    status = "contradiction" if error["code"] == "contradiction" else "error"
    return {"status": status, "result": None, "error": error, "attempts": attempts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Условие задачи на естественном языке.")
    parser.add_argument(
        "--model", type=Path, required=True, help="Локальный GGUF Qwen2.5 Instruct."
    )
    parser.add_argument("--gpu-layers", type=int, default=-1, help="Число слоёв на GPU (-1 = все).")
    args = parser.parse_args()
    try:
        with Stage0LLM(args.model, n_gpu_layers=args.gpu_layers) as translator:
            report = run_query(translator, args.query)
    except (Stage0Error, OSError, ValueError) as exc:
        print(
            json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["status"] == "error")


if __name__ == "__main__":
    raise SystemExit(main())
