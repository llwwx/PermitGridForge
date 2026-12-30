"""Check a proposed tool plan against exact declared capability grants."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PermitGridForge"
TAGLINE = "Check a proposed tool plan against exact declared capability grants."


def analyze(data, base_dir):
    def key(r):
        k = tuple(r[x] for x in ("actor", "tool", "resource", "operation"))
        if any(not isinstance(v, str) or not v for v in k):
            raise ValueError("invalid capability")
        return k

    grants = set()
    limits = {}
    consumed = {}
    for r in rows(data, "grants"):
        k = key(r)
        if k in grants:
            raise ValueError("duplicate grant")
        grants.add(k)
        if "max_calls" in r:
            limits[k] = integer(r["max_calls"], 0, 10**9)
            consumed[k] = 0
    exhausted = 0
    seen = set()
    used = set()
    out = []
    bad = 0
    for r in rows(data, "calls"):
        i = r["id"]
        k = key(r)
        if not isinstance(i, str) or not i or i in seen:
            raise ValueError("invalid call ID")
        seen.add(i)
        reason = None
        if k not in grants:
            reason = "no_grant"
        elif k in limits and consumed[k] >= limits[k]:
            reason = "quota_exhausted"
            exhausted += 1
        allowed = reason is None
        if allowed:
            used.add(k)
            if k in limits:
                consumed[k] += 1
        else:
            bad += 1
        out.append(
            {
                "id": i,
                "actor": k[0],
                "tool": k[1],
                "resource": k[2],
                "operation": k[3],
                "allowed": allowed,
            }
        )
        if limits:
            remaining = limits[k] - consumed[k] if k in limits else None
            out[-1].update(reason=reason, remaining=remaining)
    if not out:
        raise ValueError("need proposed calls")
    summary = {"calls": len(out), "denied": bad, "unused_grants": len(grants - used)}
    if limits:
        summary["quota_denials"] = exhausted
    return report(
        not bad, summary, {"calls": out, "unused": [list(k) for k in sorted(grants - used)]}
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
