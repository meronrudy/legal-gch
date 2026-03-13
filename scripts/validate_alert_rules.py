#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = REPO_ROOT / "9-infrastructure" / "monitoring" / "alert_rules.yml"
RUNBOOK_PATH = REPO_ROOT / "docs" / "Alert-Runbook.md"


def _heading_anchors(markdown: str) -> set[str]:
    anchors: set[str] = set()
    for line in markdown.splitlines():
        if not line.startswith("## "):
            continue
        heading = line[3:].strip().lower()
        anchor = "".join(ch for ch in heading if ch.isalnum() or ch in {"-", "_"})
        anchors.add(anchor)
    return anchors


def main() -> int:
    errors: list[str] = []
    payload = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))
    groups = payload.get("groups", [])
    if not isinstance(groups, list) or not groups:
        print("ALERT_RULES_INVALID:groups_missing")
        return 1

    runbook = RUNBOOK_PATH.read_text(encoding="utf-8")
    known_anchors = _heading_anchors(runbook)
    for group in groups:
        for rule in group.get("rules", []):
            alert = rule.get("alert")
            labels = rule.get("labels", {})
            annotations = rule.get("annotations", {})
            if not alert:
                errors.append("ALERT_NAME_MISSING")
                continue
            if "gate_linkage" not in labels:
                errors.append(f"ALERT_GATE_LINKAGE_MISSING:{alert}")
            runbook_url = annotations.get("runbook_url")
            if not runbook_url:
                errors.append(f"ALERT_RUNBOOK_MISSING:{alert}")
            elif runbook_url.startswith("docs/Alert-Runbook.md#"):
                anchor = runbook_url.split("#", 1)[1]
                if anchor.lower() not in known_anchors:
                    errors.append(f"ALERT_RUNBOOK_ANCHOR_INVALID:{alert}:{anchor}")
            else:
                errors.append(f"ALERT_RUNBOOK_PATH_INVALID:{alert}:{runbook_url}")

    if errors:
        for err in errors:
            print(err)
        return 1

    print("ALERT_RULES_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
