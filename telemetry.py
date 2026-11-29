"""Sample process RAM and local NVIDIA framebuffer usage in bytes."""

from __future__ import annotations

import ctypes as ct
import os
import threading
from dataclasses import dataclass

import psutil


STAGE0_BUDGET_BYTES = 3_500_000_000
DEVICE_LIMIT_BYTES = 4_500_000_000


class TelemetryError(RuntimeError):
    pass


@dataclass(frozen=True)
class GpuSample:
    device_used_bytes: int
    process_used_bytes: int | None
    process_source: str | None = None


class _OpenAdapter(ct.Structure):
    _fields_ = [("luid_low", ct.c_uint32), ("luid_high", ct.c_uint32),
                ("handle", ct.c_uint32)]


class _VideoMemoryInfo(ct.Structure):
    # D3DKMT_QUERYVIDEOMEMORYINFO from d3dkmthk.h.
    _fields_ = [("process", ct.c_void_p), ("adapter", ct.c_uint32),
                ("segment", ct.c_uint32), ("budget", ct.c_uint64),
                ("usage", ct.c_uint64), ("reservation", ct.c_uint64),
                ("available", ct.c_uint64), ("node", ct.c_uint32)]


class _WindowsLocalMemory:
    """Query the current process's WDDM local segment on this exact PCI adapter."""

    def __init__(self, pci_bus_id: str) -> None:
        cuda = ct.WinDLL("nvcuda.dll", winmode=0x800)  # System32
        self._gdi = ct.WinDLL("gdi32.dll", winmode=0x800)
        domain, address = pci_bus_id.split(":", 1)
        pci_id = f"{int(domain, 16):04x}:{address}".encode("ascii")
        device, mask = ct.c_int(), ct.c_uint32()
        self._adapter = _OpenAdapter()
        if cuda.cuInit(0) or cuda.cuDeviceGetByPCIBusId(ct.byref(device), pci_id):
            raise OSError("CUDA не нашла адаптер по PCI-адресу.")
        if cuda.cuDeviceGetLuid(ct.byref(self._adapter), ct.byref(mask), device):
            raise OSError("CUDA не сообщила LUID адаптера.")
        if mask.value.bit_count() != 1:
            raise OSError("Для адаптера не определён единственный узел WDDM.")
        self._node = mask.value.bit_length() - 1
        if self._gdi.D3DKMTOpenAdapterFromLuid(ct.byref(self._adapter)):
            raise OSError("Не удалось открыть адаптер WDDM.")

    def read(self) -> int | None:
        # Null process = current process; segment 0 = dedicated local memory.
        info = _VideoMemoryInfo(process=None, adapter=self._adapter.handle, segment=0,
                                node=self._node)
        if self._gdi.D3DKMTQueryVideoMemoryInfo(ct.byref(info)) or not info.budget:
            return None
        return info.usage

    def close(self) -> None:
        self._gdi.D3DKMTCloseAdapter(ct.byref(ct.c_uint32(self._adapter.handle)))


class NvidiaMemory:
    """Keep an NVML connection open to one physical GPU."""

    def __init__(self, device_index: int = 0) -> None:
        self.device_index = device_index
        self.device_name = ""
        self.uuid = ""
        self._nvml = None
        self._handle = None
        self._windows: _WindowsLocalMemory | None = None

    def __enter__(self) -> NvidiaMemory:
        try:
            import pynvml
        except ImportError as exc:
            raise TelemetryError("Установите nvidia-ml-py для измерения VRAM.") from exc
        try:
            pynvml.nvmlInit()
            self._nvml = pynvml
            self._handle = pynvml.nvmlDeviceGetHandleByIndex(self.device_index)
            self.device_name = self._decode(pynvml.nvmlDeviceGetName(self._handle))
            self.uuid = self._decode(pynvml.nvmlDeviceGetUUID(self._handle))
        except pynvml.NVMLError as exc:
            self.close()
            raise TelemetryError(f"NVML, GPU {self.device_index}: {exc}") from exc
        if os.name == "nt":
            try:
                pci_id = self._decode(pynvml.nvmlDeviceGetPciInfo(self._handle).busId)
                self._windows = _WindowsLocalMemory(pci_id)
            except (pynvml.NVMLError, OSError, AttributeError, ValueError):
                pass  # NVML device totals remain available without a WDDM query.
        return self

    @staticmethod
    def _decode(value: bytes | str) -> str:
        return value.decode() if isinstance(value, bytes) else value

    def read(self) -> GpuSample:
        api = self._nvml
        if api is None:
            raise TelemetryError("Соединение с NVML закрыто.")
        try:
            used = int(api.nvmlDeviceGetMemoryInfo(self._handle).used)
        except api.NVMLError as exc:
            raise TelemetryError(f"Не удалось прочитать объём VRAM: {exc}") from exc
        process_bytes = None
        try:
            for proc in api.nvmlDeviceGetComputeRunningProcesses(self._handle):
                if proc.pid == os.getpid():
                    size = proc.usedGpuMemory  # None or ULL(-1) under WDDM.
                    if isinstance(size, int) and 0 <= size < (1 << 63):
                        process_bytes = size
                    break
        except api.NVMLError:
            pass  # The whole-device reading remains valid.
        if process_bytes is not None:
            return GpuSample(used, process_bytes, "NVML")
        if self._windows is not None:
            process_bytes = self._windows.read()
            if process_bytes is not None:
                return GpuSample(used, process_bytes, "WDDM.D3DKMT")
        return GpuSample(used, None)

    def close(self) -> None:
        if self._windows is not None:
            self._windows.close()
            self._windows = None
        if self._nvml is not None:
            try:
                self._nvml.nvmlShutdown()
            finally:
                self._nvml = self._handle = None

    def __exit__(self, *_exc: object) -> None:
        self.close()


class ResourceMonitor:
    """Collect discrete high-water observations, including explicit boundary samples."""

    def __init__(self, device_index: int = 0, interval_s: float = 0.05,
                 monitor_gpu: bool = True) -> None:
        if not 0.01 <= interval_s <= 5:
            raise ValueError("Интервал измерения должен быть от 0.01 до 5 секунд.")
        self.interval_s = interval_s
        self._gpu = NvidiaMemory(device_index) if monitor_gpu else None
        self._pid = psutil.Process()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._errors: set[str] = set()
        self._sources: set[str] = set()
        self._enabled = monitor_gpu
        self._gpu_errors = 0
        self._samples = self._gpu_samples = self._process_samples = 0
        self._rss_baseline = self._rss_peak = self._system_peak = 0
        self._gpu_baseline: int | None = None
        self._device_peak = self._process_peak = self._upper_peak = 0

    def __enter__(self) -> ResourceMonitor:
        if self._gpu is not None:
            try:
                self._gpu.__enter__()
            except TelemetryError as exc:
                self._errors.add(str(exc))
                self._gpu = None
        self.sample()
        self._thread.start()
        return self

    def _poll(self) -> None:
        while not self._stop.wait(self.interval_s):
            self.sample()

    def sample(self) -> None:
        with self._lock:
            rss = self._pid.memory_info().rss
            mem = psutil.virtual_memory()
            if self._samples == 0:
                self._rss_baseline = rss
            self._samples += 1
            self._rss_peak = max(rss, self._rss_peak)
            self._system_peak = max(mem.total - mem.available, self._system_peak)
            if self._gpu is None:
                return
            try:
                reading = self._gpu.read()
            except TelemetryError as exc:
                self._errors.add(str(exc))
                self._gpu_errors += 1
                return
            self._gpu_samples += 1
            if self._gpu_baseline is None:
                self._gpu_baseline = reading.device_used_bytes
            self._device_peak = max(reading.device_used_bytes, self._device_peak)
            # Whole-device usage upper-bounds this process when per-PID is unavailable.
            bound = reading.device_used_bytes
            if reading.process_used_bytes is not None:
                self._process_samples += 1
                self._process_peak = max(reading.process_used_bytes, self._process_peak)
                bound = reading.process_used_bytes
                if reading.process_source:
                    self._sources.add(reading.process_source)
            self._upper_peak = max(bound, self._upper_peak)

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self._thread.join()
        try:
            self.sample()
        finally:
            if self._gpu is not None:
                self._gpu.close()

    def report(self) -> dict:
        device_status = stage0_status = "not_measured"
        if self._gpu_samples:
            device_status = "fail" if self._device_peak >= DEVICE_LIMIT_BYTES else "pass"
            if self._gpu_errors and device_status == "pass":
                device_status = "unverified"
            stage0_status = "unverified"
            if self._process_peak > STAGE0_BUDGET_BYTES:
                stage0_status = "fail"
            elif self._upper_peak <= STAGE0_BUDGET_BYTES and not self._gpu_errors:
                stage0_status = "pass"
        return {
            "sample_interval_seconds": self.interval_s,
            "samples": self._samples,
            "process_rss_baseline_bytes": self._rss_baseline,
            "process_rss_peak_bytes": self._rss_peak,
            "system_ram_in_use_peak_bytes": self._system_peak,
            "gpu_requested": self._enabled,
            "gpu_name": self._gpu.device_name if self._gpu else None,
            "gpu_uuid": self._gpu.uuid if self._gpu else None,
            "gpu_samples": self._gpu_samples,
            "gpu_read_failures": self._gpu_errors,
            "gpu_process_samples": self._process_samples,
            "gpu_process_sources": sorted(self._sources),
            "device_baseline_bytes": self._gpu_baseline,
            "device_peak_bytes": self._device_peak if self._gpu_samples else None,
            "device_peak_minus_baseline_bytes": (
                self._device_peak - self._gpu_baseline if self._gpu_baseline is not None else None
            ),
            "process_vram_peak_bytes": self._process_peak if self._process_samples else None,
            "device_limit_bytes_exclusive": DEVICE_LIMIT_BYTES,
            "sampled_device_limit": device_status,
            "stage0_limit_bytes_inclusive": STAGE0_BUDGET_BYTES,
            "sampled_stage0_limit": stage0_status,
            "errors": sorted(self._errors),
        }
