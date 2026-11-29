"""Sample WDDM local GPU memory around a small diagnostic CUDA allocation."""

from __future__ import annotations

import argparse
import ctypes as ct
import re
import sys


class OpenAdapter(ct.Structure):
    _fields_ = [("luid_low", ct.c_uint32), ("luid_high", ct.c_int32), ("handle", ct.c_uint32)]


class VideoMemoryInfo(ct.Structure):
    _fields_ = [
        ("process", ct.c_void_p),
        ("adapter", ct.c_uint32),
        ("segment", ct.c_uint32),
        ("budget", ct.c_uint64),
        ("usage", ct.c_uint64),
        ("reservation", ct.c_uint64),
        ("available", ct.c_uint64),
        ("node", ct.c_uint32),
    ]


def _pci_bus_id(text: str) -> str:
    match = re.fullmatch(
        r"([0-9A-Fa-f]{4}|[0-9A-Fa-f]{8}):([0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}\.[0-7])", text
    )
    if not match:
        raise argparse.ArgumentTypeError(
            "Expected a PCI bus ID in domain:bus:device.function form."
        )
    domain, address = match.groups()
    return f"{int(domain, 16):04x}:{address.lower()}"


def _check(operation: str, status: int) -> None:
    if status:
        raise OSError(f"{operation} failed with status {status:#x}.")


def _probe(pci_bus_id: str) -> None:
    cuda = ct.WinDLL("nvcuda.dll", winmode=0x800)
    gdi = ct.WinDLL("gdi32.dll", winmode=0x800)
    device, node_mask, adapter = ct.c_int(), ct.c_uint32(), OpenAdapter()
    _check("cuInit", cuda.cuInit(0))
    _check(
        "cuDeviceGetByPCIBusId",
        cuda.cuDeviceGetByPCIBusId(ct.byref(device), pci_bus_id.encode("ascii")),
    )
    _check("cuDeviceGetLuid", cuda.cuDeviceGetLuid(ct.byref(adapter), ct.byref(node_mask), device))
    if node_mask.value.bit_count() != 1:
        raise OSError("CUDA did not identify a single WDDM node.")
    node = node_mask.value.bit_length() - 1

    def read(label: str) -> None:
        # A null process handle selects the current process. Segment 0 is local.
        info = VideoMemoryInfo(process=None, adapter=adapter.handle, segment=0, node=node)
        _check("D3DKMTQueryVideoMemoryInfo", gdi.D3DKMTQueryVideoMemoryInfo(ct.byref(info)))
        print(f"{label}: usage={info.usage} bytes, budget={info.budget} bytes")

    _check("D3DKMTOpenAdapterFromLuid", gdi.D3DKMTOpenAdapterFromLuid(ct.byref(adapter)))
    try:
        read("Before CUDA context")
        context = ct.c_void_p()
        _check("cuCtxCreate_v2", cuda.cuCtxCreate_v2(ct.byref(context), 0, device))
        try:
            read("With CUDA context")
            allocation = ct.c_uint64()
            size = ct.c_size_t(16 << 20)
            _check("cuMemAlloc_v2", cuda.cuMemAlloc_v2(ct.byref(allocation), size))
            try:
                _check("cuMemsetD8_v2", cuda.cuMemsetD8_v2(allocation, 0, size))
                _check("cuCtxSynchronize", cuda.cuCtxSynchronize())
                read("After allocation")
            finally:
                _check("cuMemFree_v2", cuda.cuMemFree_v2(allocation))
        finally:
            _check("cuCtxDestroy_v2", cuda.cuCtxDestroy_v2(context))
        read("After CUDA context")
    finally:
        handle = ct.c_uint32(adapter.handle)
        _check("D3DKMTCloseAdapter", gdi.D3DKMTCloseAdapter(ct.byref(handle)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pci-bus-id",
        required=True,
        type=_pci_bus_id,
        help="PCI bus ID from nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader.",
    )
    args = parser.parse_args(argv)
    if sys.platform != "win32":
        parser.exit(1, "The WDDM probe requires Windows and an NVIDIA driver.\n")
    try:
        _probe(args.pci_bus_id)
    except (OSError, AttributeError) as exc:
        parser.exit(1, f"WDDM probe failed: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
