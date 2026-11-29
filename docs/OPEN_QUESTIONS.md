# Open questions

| Question | Who can resolve it | When |
| --- | --- | --- |
| What name should be used for project copyright attribution? Does the owner have permission to publish all inherited prototype source? | Project owner, with a licensing lawyer if ownership is unclear | Before public release |
| Does a hosted GitHub Actions job pass on all three configured platforms? | Repository maintainer with access to the target GitHub repository | Once a remote is available |
| Does the existing CUDA-backed translator load and generate valid bounded output with the target GGUF on a supported machine? | Maintainer with a working local CUDA build | During the optional AI stage |

## Resolved: pytest temporary directory on Windows

On 2026-11-29 the project owner reported 148 passing tests and one skip on Windows
with Python 3.13.2, and asked for the suite to work with restricted Temp access.
During follow-up, `git status` reported a permission error for an existing
`.pytest_tmp` directory. A write probe confirmed that the restricted Windows
account could not create a subdirectory there. Pointing pytest's default temp
root at that directory reproduced `PermissionError` (`WinError 5`) during setup
of the `tmp_path` fixture in
`test_missing_model_fails_before_loading_optional_backend`.

The first fix used a fixed `.pytest-tmp` path. The project owner subsequently
reported 158 passes, one skip and three setup errors from `WinError 5` while
pytest tried to remove that path. An explicit `--basetemp=.pytest_tmp` under
their account passed 161 tests and skipped the optional converter test.

The failure was reproduced with Python 3.13.2 using a private directory created
by a second Windows account. Forcing that directory as `--basetemp` produced
`WinError 5` inside `shutil.rmtree`. With restricted `TEMP`, two concurrent
fixture runs passed and logged distinct project-local directories.

Each default invocation now chooses a fresh `.pytest-run-<UUID>` in the
project. Only the current run's directory is eligible for cleanup after
success. Failed runs leave artifacts for diagnosis. An explicit
`--basetemp` remains available and pytest manages its contents as usual.

## Name availability

Public checks were performed on 2026-11-28. The checks read public records only.
A trademark clearance requires a separate legal review.

| Check | Result |
| --- | --- |
| PyPI distribution `clovey` | The [JSON endpoint](https://pypi.org/pypi/clovey/json) and [Simple API endpoint](https://pypi.org/simple/clovey/) each returned HTTP 404. No public distribution appeared under that name. PyPI applies additional [rules at publication](https://docs.pypi.org/project-management/choosing-a-name/), so the responses give public lookup status only. |
| GitHub account and repository | The top-level [profile address](https://github.com/clovey) belongs to an existing account. The [public repository search](https://api.github.com/search/repositories?q=clovey%20in%3Aname) returned ten results and zero exact name matches on the check date. The project owner subsequently reported that the empty public repository `kirilys13/clovey` has been created. The local checkout has no configured remote. |
| Public product overlap | An [iPhone and iPad entertainment app](https://apps.apple.com/us/app/clovey/id819359123) uses the same name for a talking four-leaf clover. [Nubis Systems](https://nubissystems.com/) uses the same name for a restaurant phone assistant. The App Store listing overlaps in both name and clover imagery. |
