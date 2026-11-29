"""Give each run a project-local pytest directory it alone owns."""

from pathlib import Path
from shutil import rmtree
from uuid import uuid4

import pytest

_OWN_TEMP = pytest.StashKey[Path]()


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp is None:
        path = config.rootpath.resolve() / f".pytest-run-{uuid4().hex}"
        config.stash[_OWN_TEMP] = path
        config.option.basetemp = str(path)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    path = session.config.stash.get(_OWN_TEMP, None)
    if path is not None and exitstatus == pytest.ExitCode.OK:
        session.config.add_cleanup(lambda: _remove_run_directory(path))


def _remove_run_directory(path: Path) -> None:
    try:
        if path.resolve() == path:
            rmtree(path, ignore_errors=True)
    except OSError:
        # A locked log or file may outlive a run. No later run reuses this path.
        pass
