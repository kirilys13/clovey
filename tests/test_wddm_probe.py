from __future__ import annotations

import pytest

from tools import wddm_probe


def test_help_lists_required_bus_address(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        wddm_probe.main(["--help"])
    assert exit_info.value.code == 0
    assert "--pci-bus-id" in capsys.readouterr().out


def test_probe_uses_requested_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    chosen = []
    monkeypatch.setattr(wddm_probe.sys, "platform", "win32")
    monkeypatch.setattr(wddm_probe, "_probe", chosen.append)
    assert wddm_probe.main(["--pci-bus-id", "00000000:AB:12.3"]) == 0
    assert chosen == ["0000:ab:12.3"]


@pytest.mark.parametrize(
    "args", [[], ["--pci-bus-id", "no address"], ["--pci-bus-id", "0000:01:00.8"]]
)
def test_probe_rejects_missing_or_invalid_address(args: list[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        wddm_probe.main(args)
    assert exit_info.value.code == 2
