<div align="center">

<img src="assets/banner.svg" alt="PermitGridForge · One read. No retries left." width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PermitGridForge/actions/workflows/ci.yml)

</div>

**Replay tool calls against per-actor grants to tell a spent quota from a missing permission.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

A reader can fetch a project once. The retry consumes no further quota because that grant is already exhausted. A later write has no matching grant at all.

From the checkout with Python 3.11 or later

```bash
python permitgridforge.py examples/quota.json --json
```

[Input](examples/quota.json) → [Full report](examples/quota.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"calls":3,"denied":2,"unused_grants":0,"quota_denials":1}
```

</details>

<img src="assets/concept.svg" alt="The first read uses the only call. Its retry has no quota left, and a write has no matching grant." width="100%">

> Review the retry policy and the write request separately. Increasing a read quota cannot authorize a write.

## Replaying a limited grant

Add integer `max_calls` (0 to 10⁹) to any grant. Omission allows unlimited use of that exact actor, tool, resource and operation. Calls are evaluated in input order, and only an allowed call consumes a unit. A limit of zero disables that grant.

When any limit is present, inspect `details.calls`. The retry has `reason: "quota_exhausted"` and `remaining: 0`. The write has `reason: "no_grant"` and a null balance. An allowed call has a null reason. Counts reset for each plan. This offline simulation neither invokes tools nor enforces authorization at runtime.

## Why PermitGridForge?

- A reader attempts a write.
- A grant covers a different resource.
- An unused capability stays in the manifest.

## How it works

Index explicitly allowed actor/tool/resource/operation tuples. Check every planned call, report unused grants and missing exact capabilities. No wildcard expansion or hidden escalation.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python permitgridforge.py examples/clean.json
python -m pip install .
permitgridforge examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
permitgridforge examples/flagged.json
```

<img src="assets/demo.svg" alt="PermitGridForge terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from permitgridforge import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["calls"][0]["operation"] = "write"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "calls": 1,
  "denied": 1,
  "unused_grants": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
permitgridforge examples/clean.json --json > report.json
```

## Input and output

grants and calls: lists of objects actor, tool, resource, operation (nonempty strings); calls additionally unique id. Labels are canonical opaque identifiers resolved by caller.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `grants` | array (1) | array (1) |
| `calls` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `calls` | `1` | `1` |
| `denied` | `0` | `1` |
| `unused_grants` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
permitgridforge [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Offline policy preflight, not an authorization system. Canonicalize paths/aliases and enforce permissions at execution separately. Empty grant set denies all. No tool invocation.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
