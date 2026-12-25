# PermitGridForge

**Check a proposed tool plan against exact declared capability grants.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Index explicitly allowed actor/tool/resource/operation tuples. Check every planned call, report unused grants and missing exact capabilities. No wildcard expansion or hidden escalation.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
permitgridforge examples/clean.json
permitgridforge examples/flagged.json --json
```

Or run without installing: `python permitgridforge.py examples/clean.json`.

## Input contract

grants and calls: lists of objects actor, tool, resource, operation (nonempty strings); calls additionally unique id. Labels are canonical opaque identifiers resolved by caller. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from permitgridforge import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
calls: 1
denied: 0
unused_grants: 0
exit: 0
```
### Flagged fixture

```text
calls: 1
denied: 1
unused_grants: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Offline policy preflight, not an authorization system. Canonicalize paths/aliases and enforce permissions at execution separately. Empty grant set denies all. No tool invocation.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
