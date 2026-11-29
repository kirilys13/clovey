"""Translate natural-language problems into the Stage 1 contract with local Qwen."""

from __future__ import annotations

import json
from contextlib import ExitStack
from pathlib import Path
from typing import TYPE_CHECKING, cast

from model_schema import JSON_SCHEMA
from telemetry import NvidiaMemory, STAGE0_BUDGET_BYTES, TelemetryError

if TYPE_CHECKING:
    from llama_cpp import CreateCompletionResponse


class Stage0Error(RuntimeError):
    """The local inference backend, input context, or VRAM budget prevented a run."""


_SYSTEM = """Ты переводишь условие математической задачи в JSON для решателя.
Передай все исходные данные, обозначения, связи и цель. Вычисления выполнит решатель.
Сохрани даже несовместимые условия. В проверочном сообщении исправляй только ошибки перевода.
Если противоречие уже есть в исходном тексте, сохрани его при повторном переводе.
variables: перечисли переменные и заданные величины. name — латинское обозначение.
unit: 1, kg, m, s, m/s, m/s^2, J, N, Hz или rad. Величины приведи к СИ.
domain: real, complex, nonnegative (включая ноль) или positive (строго больше нуля).
Выбирай область по условию. Для модуля скорости допустим ноль. I — мнимая единица.
value: только заданное числовое значение десятичной строкой, для неизвестного — null.
equations: все определяющие уравнения, каждое как {"lhs":"...","rhs":"..."}.
Сохраняй исходные, ещё не решённые уравнения. Используй имена объявленных величин,
числа, скобки, +, -, *, / и ** для целой степени. Явно записывай умножение.
В формулах с размерностями указывай имена исходных величин вместо их числовых значений.
conservation: независимые проверочные равенства законов сохранения, запрошенные в условии.
Для энергии сравни полную энергию в двух состояниях. При отсутствии проверки верни [].
goal: имя искомой переменной. Ответом служит один JSON-объект.
Пример: «Период T равен 6 с. Найти частоту f из соотношения T*f=1».
{"variables":[{"name":"T","unit":"s","domain":"positive","value":"6"},{"name":"f","unit":"Hz","domain":"positive","value":null}],"equations":[{"lhs":"T*f","rhs":"1"}],"conservation":[],"goal":"f"}"""


class Stage0LLM:
    """One Qwen2.5 ChatML session on GPU 0. Use as a context manager."""

    def __init__(
        self, model_path: str | Path, *, n_ctx: int = 3072, n_gpu_layers: int = -1,
        n_batch: int = 128, n_threads: int = 6, seed: int = 42,
    ) -> None:
        path = Path(model_path)
        if not path.is_file():
            raise Stage0Error(f"Файл GGUF не найден: {path}")
        if not 1024 <= n_ctx <= 4096 or not 1 <= n_batch <= 256:
            raise Stage0Error("Для этого профиля n_ctx = 1024…4096, n_batch = 1…256.")
        if n_gpu_layers == 0 or n_gpu_layers < -1 or n_threads < 1:
            raise Stage0Error("n_gpu_layers должен быть -1 или положительным, n_threads ≥ 1.")
        self._n_ctx = n_ctx
        self._seed = seed
        self._stack = ExitStack()
        self._closed = False
        try:
            self._gpu = self._stack.enter_context(NvidiaMemory(device_index=0))
            self._baseline = self._gpu.read().device_used_bytes
            import llama_cpp

            self._grammar = llama_cpp.LlamaGrammar.from_json_schema(
                json.dumps(JSON_SCHEMA), verbose=False
            )
            self._llm = llama_cpp.Llama(
                model_path=str(path), n_ctx=n_ctx, n_gpu_layers=n_gpu_layers,
                main_gpu=0, split_mode=llama_cpp.LLAMA_SPLIT_MODE_NONE,
                n_batch=n_batch, n_ubatch=min(n_batch, 64),
                n_threads=n_threads, n_threads_batch=n_threads,
                use_mmap=True, flash_attn=False, seed=seed, verbose=False,
            )
            self._stack.callback(self._llm.close)
            if not llama_cpp.llama_supports_gpu_offload() or (
                b"CUDA" not in llama_cpp.llama_print_system_info().upper()
            ):
                raise Stage0Error("Требуется сборка llama-cpp-python с работающим бэкендом CUDA.")
            meta = self._llm.metadata
            if meta.get("general.architecture") != "qwen2" or str(meta.get("general.file_type")) != "15":
                raise Stage0Error("Ожидается модель Qwen2.5-Instruct формата GGUF Q4_K_M.")
            self._check_vram(require_allocation=True)
            self._prefix = self._llm.tokenize(
                f"<|im_start|>system\n{_SYSTEM}<|im_end|>\n<|im_start|>user\n".encode(),
                add_bos=False, special=True,
            )
            self._suffix = self._llm.tokenize(
                b"<|im_end|>\n<|im_start|>assistant\n", add_bos=False, special=True
            )
        except Exception as exc:
            self.close()
            if isinstance(exc, Stage0Error):
                raise
            raise Stage0Error(f"Не удалось запустить Ступень 0: {exc}") from exc

    def _check_vram(self, *, require_allocation: bool = False) -> None:
        reading = self._gpu.read()
        size = reading.process_used_bytes
        source = "память процесса"
        if size is None:
            # WDDM often exposes only device usage. Growth can include other clients.
            size = reading.device_used_bytes - self._baseline
            source = "оценка по изменению памяти устройства"
        if require_allocation and size <= 0:
            raise Stage0Error("NVML не подтвердил выделение видеопамяти на GPU 0.")
        if size > STAGE0_BUDGET_BYTES:
            raise Stage0Error(
                f"Превышен бюджет 3.5 ГБ ({source}: {size / 1e9:.3f} ГБ). "
                "Уменьшите --gpu-layers или закройте другие приложения на GPU."
            )

    def translate(self, query: str, feedback: str | None = None) -> str:
        """Generate the raw translation. Stage 1 handles invalid or incomplete JSON."""
        if self._closed:
            raise Stage0Error("Сеанс модели закрыт.")
        if not isinstance(query, str) or not query.strip():
            raise Stage0Error("Введите непустое условие.")
        if len(query) > 20_000:
            raise Stage0Error("Условие превышает длину входа локальной модели.")
        try:
            # User text never introduces ChatML control tokens. Keep the full question
            # on every retry, trimming the old draft before sacrificing output space.
            question = self._llm.tokenize(query.encode(), add_bos=False, special=False)
            prompt = self._prefix + question
            available = self._n_ctx - len(prompt) - len(self._suffix)
            if available < 256:
                raise Stage0Error("Недостаточно контекста для ответа. Сократите условие.")
            if feedback:
                note = "\n\nПроверка перевода. Исправь JSON по исходному условию.\n" + feedback
                tokens = self._llm.tokenize(note.encode(), add_bos=False, special=False)
                # Reserve room for the diagnosis even with a nearly full prompt.
                allowance = max(0, available - min(768, max(192, available // 2)))
                prompt.extend(tokens[:allowance])
            prompt.extend(self._suffix)
            response = self._llm.create_completion(
                prompt=prompt, grammar=self._grammar, temperature=0.0, seed=self._seed,
                max_tokens=min(1200, self._n_ctx - len(prompt)),
                repeat_penalty=1.0, stop=["<|im_end|>"], stream=False,
            )
            # stream=False requests a single response from llama-cpp-python.
            text = cast("CreateCompletionResponse", response)["choices"][0]["text"]
        except Stage0Error:
            raise
        except Exception as exc:
            raise Stage0Error(f"Ошибка локальной генерации: {exc}") from exc
        try:
            self._check_vram()
        except (TelemetryError, Stage0Error) as exc:
            self.close()
            raise Stage0Error(str(exc)) from exc
        return text

    def close(self) -> None:
        self._closed = True
        self._stack.close()

    def __enter__(self) -> Stage0LLM:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()
