"""Validate the commercial tracker against the versioned master plan."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md"
TRACKER = ROOT / "docs/COMMERCIAL_DEVELOPMENT_TRACKER.md"
REPO = "Kylekk29/Tallymint"
GROUPS = {
    3: ("原始 P0–P2", 270),
    4: ("原始 P3", 7),
    5: ("補充技術", 119),
    6: ("UI/UX 微項", 64),
    7: ("逐頁 UI/UX", 28),
}
PRIORITIES = ("P0", "P1", "P2", "P3", "UI")
STATUSES = (
    "NOT REVIEWED", "PARTIALLY IMPLEMENTED", "IMPLEMENTED — TESTS PENDING",
    "VERIFIED", "BLOCKED", "DEFERRED P3",
)
SUMMARY = re.compile(r"(?ms)^## 狀態統計\b[^\n]*\n.*?(?=^## )")
TASK_ID = re.compile(r"[A-Z]+(?:-[A-Z]+)*-?\d{2}")
SHA_LIST = re.compile(r"[a-f0-9]{7,40}(?:\s*/\s*[a-f0-9]{7,40})*")
ACTION_ID = re.compile(r"(?:\bCI\s+|\bSecurity\s+|/actions/runs/)(\d{6,})\b")
WORKFLOWS = {"Tallymint CI", "Static Security Checks"}
OWNER_CI_WAIVER = "OWNER CI WAIVED 2026-12-16"
MISSING = {"", "—", "-", "未執行", "未核對", "not run", "pending"}
TRACKER_COLUMNS = (
    "Task ID", "Priority", "Requirement", "Current implementation", "Actual gap",
    "Dependencies", "Modified files", "Database changes", "Security considerations",
    "Test cases", "Test results", "Commit SHA", "GitHub Actions", "Remaining issues",
    "Acceptance status",
)


def cells(line):
    return [value.strip() for value in re.split(r"(?<!\\)\|", line[1:-1])]


def master_tasks(document):
    tasks = {}
    section = None
    for line in document.splitlines():
        if line.startswith("## "):
            match = re.match(r"^## ([3-7])\.", line)
            section = int(match[1]) if match else None
        if section is None or not line.startswith("|"):
            continue
        task_id, priority, *_ = cells(line)
        if not TASK_ID.fullmatch(task_id):
            continue
        if task_id in tasks:
            raise ValueError(f"Master plan has duplicate ID {task_id}")
        if section == 4:
            priority = "P3"
        elif section in (6, 7):
            priority = "UI"
        else:
            match = re.match(r"P[0-3](?=$|（)", priority)
            if not match:
                raise ValueError(f"Master plan has invalid priority for {task_id}: {priority}")
            priority = match[0]
        tasks[task_id] = (section, priority)

    for group, (label, count) in GROUPS.items():
        actual = sum(section == group for section, _ in tasks.values())
        if actual != count:
            raise ValueError(f"Master plan {label}: expected {count} IDs, found {actual}")
    original = Counter(priority for section, priority in tasks.values() if section == 3)
    if original != {"P0": 123, "P1": 97, "P2": 50}:
        raise ValueError(f"Unexpected original engineering priorities: {dict(original)}")
    return tasks


def tracker_rows(document, tasks):
    rows = {}
    errors = []
    _, marker, register = document.partition("\n## Engineering Register\n")
    if not marker:
        return rows, ["Missing Engineering Register heading"]
    lines = register.partition("\n## ")[0].strip().splitlines()
    if not lines or tuple(cells(lines[0])) != TRACKER_COLUMNS:
        return rows, ["Engineering Register columns differ from the tracker schema"]
    for line in lines[2:]:
        if not line.strip():
            continue
        fields = cells(line)
        if not line.startswith("|") or not line.endswith("|") or len(fields) != len(TRACKER_COLUMNS):
            errors.append(f"Malformed tracker row: {fields[0]}")
            continue
        task_id, priority = fields[:2]
        status = fields[-1]
        if task_id not in tasks:
            errors.append(f"Unexpected tracker ID {task_id}")
            continue
        if task_id in rows:
            errors.append(f"Duplicate tracker ID {task_id}")
            continue
        rows[task_id] = fields
        if priority != tasks[task_id][1]:
            errors.append(f"{task_id}: expected priority {tasks[task_id][1]}, found {priority}")
        if status not in STATUSES or (priority == "P3") != (status == "DEFERRED P3"):
            errors.append(f"{task_id}: invalid status {status} for priority {priority}")
        if not all(fields):
            errors.append(f"{task_id}: empty evidence field, use — for inapplicable fields")

        cases, results, shas, actions = fields[9:13]
        if shas != "—" and not SHA_LIST.fullmatch(shas):
            errors.append(f"{task_id}: invalid commit SHA field")
        if status == "BLOCKED" and fields[13].casefold() in MISSING:
            errors.append(f"{task_id}: missing blocker")
        if status == "VERIFIED":
            if cases.casefold() in MISSING or results.casefold() in MISSING:
                errors.append(f"{task_id}: missing executed test evidence")
            waived = OWNER_CI_WAIVER.casefold() in actions.casefold()
            if not waived and (shas == "—" or not ACTION_ID.search(actions) or not re.search(r"\bsuccess\b", actions)):
                errors.append(f"{task_id}: missing successful CI evidence and commit SHA")
    missing = sorted(tasks.keys() - rows.keys())
    if missing:
        errors.append(f"Missing tracker IDs: {', '.join(missing)}")
    return rows, errors


def summary_text(tasks, rows):
    def table(title, groups):
        headings = (title, *STATUSES, "合計")
        lines = ["| " + " | ".join(headings) + " |", "|" + "---|" * len(headings)]
        for label, row_ids in groups:
            counts = Counter(rows[task_id][-1] for task_id in row_ids)
            figures = [counts[status] for status in STATUSES]
            lines.append("| " + " | ".join(map(str, (label, *figures, counts.total()))) + " |")
        return "\n".join(lines)

    groups = [(label, [task_id for task_id in tasks if tasks[task_id][0] == section])
              for section, (label, _) in GROUPS.items()]
    priorities = [(priority, [task_id for task_id in tasks if tasks[task_id][1] == priority])
                  for priority in PRIORITIES]
    original_priorities = [(priority, [task_id for task_id in tasks if tasks[task_id] == (3, priority)])
                           for priority in PRIORITIES[:3]]
    return (
        "## 狀態統計\n\n"
        "執行 `python validate_tracker.py` 核對下方統計及證據欄位。更新任務後用 "
        "`python validate_tracker.py --write-summary` 重新生成統計。"
        "`--check-actions` 會用 GitHub CLI 核對 VERIFIED 項目引用嘅 run。\n\n"
        + table("來源", [*groups, ("合計", tasks)]) + "\n\n"
        + table("原始工程優先級", original_priorities) + "\n\n"
        + table("全部 ID 優先級", priorities) + "\n\n"
    )


def action_run(run_id):
    result = subprocess.run(
        ["gh", "run", "view", run_id, "--repo", REPO,
         "--json", "headSha,conclusion,status,workflowName"],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)


def verify_actions(rows):
    errors = []
    runs = {}
    for task_id, row in rows.items():
        if row[-1] != "VERIFIED":
            continue
        if OWNER_CI_WAIVER.casefold() in row[12].casefold():
            continue  # owner waived exact-head CI; local verification evidence remains mandatory above
        shas = tuple(sha.strip() for sha in row[11].split("/"))
        successful = {}
        for run_id in dict.fromkeys(ACTION_ID.findall(row[12])):
            if run_id not in runs:
                runs[run_id] = action_run(run_id)
            run = runs[run_id]
            sha = run["headSha"]
            if not sha.startswith(shas):
                errors.append(f"{task_id}: run {run_id} has mismatched head SHA {sha}")
            elif run["status"] == "completed" and run["conclusion"] == "success":
                successful.setdefault(sha, set()).add(run["workflowName"])
        if not any(WORKFLOWS <= names for names in successful.values()):
            errors.append(f"{task_id}: no commit with successful CI and security workflows")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-summary", action="store_true", help="Regenerate the tracker summary")
    parser.add_argument("--check-actions", action="store_true", help="Verify cited runs through GitHub CLI")
    args = parser.parse_args()

    try:
        tasks = master_tasks(PLAN.read_text(encoding="utf-8"))
        tracker = TRACKER.read_text(encoding="utf-8")
        rows, errors = tracker_rows(tracker, tasks)
        if not errors and args.check_actions:
            errors.extend(verify_actions(rows))
        if not errors:
            updated, matches = SUMMARY.subn(lambda _: summary_text(tasks, rows), tracker)
            if matches != 1:
                errors.append("Expected one tracker summary section")
            elif updated != tracker:
                if args.write_summary:
                    TRACKER.write_text(updated, encoding="utf-8", newline="\n")
                else:
                    errors.append("Summary differs from task rows. Run python validate_tracker.py --write-summary")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Tracker validation could not finish: {exc}\n")

    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"PASS tracker: {len(rows)} IDs match the master plan; summary and evidence fields are consistent")
    if args.check_actions:
        print("PASS GitHub Actions: VERIFIED rows cite successful workflows for the same commit or an explicit owner CI waiver")


if __name__ == "__main__":
    main()
