#!/usr/bin/env python3
"""Parse and policy-check the shared repo's workflows.

The `gate` job in `.github/workflows/s-gate.yml` runs this on every pull request,
and the ruleset requires the `gate` check before a merge. It is deliberately
cheap and deterministic:

  python3 tools/check_workflows.py .github/workflows

Rules:
  - every file parses as YAML and has `name:`, a trigger and `permissions:`
  - every job with `runs-on:` has `timeout-minutes:`
  - a `pull_request_target` workflow never checks out the PR head
  - no `run:` script interpolates an untrusted PR or issue field through `${{ }}`
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

UNTRUSTED = re.compile(
    r"\$\{\{[^}]*github\.(?:event\.(?:pull_request|issue|comment|discussion)"
    r"\.(?:title|body|head\.ref)|head_ref)[^}]*\}\}"
)


def check_file(path: Path) -> list[str]:
    problems: list[str] = []
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        return [f"YAML parse error: {exc}"]
    if not isinstance(data, dict):
        return ["workflow is not a mapping"]

    if not data.get("name"):
        problems.append("missing top-level name:")
    if not (data.get("on") or data.get(True)):
        problems.append("missing top-level on:")
    if not data.get("permissions"):
        problems.append("missing top-level permissions:")

    triggers = data.get("on") or data.get(True) or {}
    is_prt = isinstance(triggers, dict) and "pull_request_target" in triggers

    for job_id, job in (data.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        if "runs-on" in job and "timeout-minutes" not in job:
            problems.append(f"job {job_id}: missing timeout-minutes:")
        if is_prt:
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                if not str(step.get("uses", "")).startswith("actions/checkout"):
                    continue
                ref = str((step.get("with") or {}).get("ref", ""))
                if "pull_request.head" in ref or "head_ref" in ref:
                    problems.append(f"job {job_id}: pull_request_target checks out the PR head")
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            script = step.get("run")
            if isinstance(script, str):
                hit = UNTRUSTED.search(script)
                if hit:
                    problems.append(f"job {job_id}: untrusted expression in run: {hit.group(0)}")
    return problems


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".github/workflows")
    files = sorted([*root.glob("*.yml"), *root.glob("*.yaml")])
    if not files:
        print(f"::error::no workflows under {root}")
        return 1
    total = 0
    for path in files:
        problems = check_file(path)
        for problem in problems:
            print(f"::error file={path}::{problem}")
        total += len(problems)
        print(f"checked {path}")
    print(f"checked {len(files)} workflow(s), {total} problem(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
