from __future__ import annotations

import json
import sys

import pytest

from orchestrator import parse_translation, run_query
from stage0_llm import Stage0Error, Stage0LLM


class StubTranslator:
    def __init__(self, *answers: str | Stage0Error) -> None:
        self.answers = iter(answers)
        self.calls: list[tuple[str, str | None]] = []

    def translate(self, query: str, feedback: str | None = None) -> str:
        self.calls.append((query, feedback))
        answer = next(self.answers)
        if isinstance(answer, Stage0Error):
            raise answer
        return answer


def test_offline_query_succeeds_on_first_attempt(simple_model: dict) -> None:
    translator = StubTranslator(json.dumps(simple_model))
    report = run_query(translator, "Find x")
    assert report["status"] == "solved"
    assert report["result"]["solutions"] == ["2"]
    assert report["error"] is None
    assert translator.calls == [("Find x", None)]
    (attempt,) = report["attempts"]
    assert attempt["model"] == simple_model
    assert attempt["stage0_seconds"] >= 0 and attempt["stage1_seconds"] >= 0


def test_offline_query_retries_json_and_model_errors(simple_model: dict) -> None:
    translator = StubTranslator("oops", "{}", json.dumps(simple_model))
    report = run_query(translator, "Find x")
    assert report["status"] == "solved"
    assert [call[0] for call in translator.calls] == ["Find x"] * 3
    assert translator.calls[0][1] is None
    assert "invalid_json" in (translator.calls[1][1] or "")
    assert "schema_error" in (translator.calls[2][1] or "")
    assert [a["error"]["code"] if a["error"] else None for a in report["attempts"]] == [
        "invalid_json",
        "schema_error",
        None,
    ]


def test_offline_query_reports_contradiction_after_last_attempt(
    simple_model: dict,
) -> None:
    simple_model["equations"].append({"lhs": "x", "rhs": "3"})
    translator = StubTranslator(json.dumps(simple_model))
    report = run_query(translator, "Find x", max_attempts=1)
    assert report["status"] == "contradiction"
    assert report["result"] is None
    assert report["error"]["code"] == "contradiction"


def test_failed_translator_is_not_retried() -> None:
    translator = StubTranslator(Stage0Error("Unavailable"))
    report = run_query(translator, "Find x")
    assert report["status"] == "error"
    assert report["error"]["code"] == "stage0_error"
    assert len(translator.calls) == 1


@pytest.mark.parametrize("raw", ['{"a": 1, "a": 2}', '{"x": NaN}', "[]", "{} {}", '"x"'])
def test_translation_parser_rejects_non_contract_input(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_translation(raw)


def test_offline_query_reports_deep_model_as_schema_error() -> None:
    draft = '{"goal":' + "[" * 2_000 + "0" + "]" * 2_000 + "}"
    report = run_query(StubTranslator(draft), "Find x", max_attempts=1)
    assert report["status"] == "error"
    assert report["error"]["code"] == "schema_error"
    assert len(report["error"]["message"]) < 100
    assert report["attempts"][0]["model"] is None
    json.dumps(report, ensure_ascii=False, indent=2)


def test_offline_query_reports_decoder_recursion_as_schema_error(monkeypatch) -> None:
    def reject_depth(*args, **kwargs) -> None:
        raise RecursionError("decoder recursion limit reached")

    monkeypatch.setattr(json, "loads", reject_depth)
    report = run_query(StubTranslator("{}"), "Find x", max_attempts=1)
    assert report["error"]["code"] == "schema_error"
    assert "decoder recursion limit reached" not in report["error"]["message"]


def test_missing_model_fails_before_loading_optional_backend(tmp_path, monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "llama_cpp", None)
    with pytest.raises(Stage0Error, match="GGUF"):
        Stage0LLM(tmp_path / "missing.gguf")
