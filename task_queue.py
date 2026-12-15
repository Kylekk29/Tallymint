"""Read-only, bounded task selection from the canonical commercial register."""
import argparse
import sys
from collections import Counter

from validate_tracker import PLAN, TRACKER, TRACKER_COLUMNS, master_tasks, tracker_rows

GROUPS = {3: "original", 4: "deferred", 5: "technical", 6: "micro", 7: "page"}
PRIORITY = {"P0": 0, "P1": 1, "P2": 2, "UI": 3, "P3": 4}
STATUS = {"IMPLEMENTED — TESTS PENDING": 0, "PARTIALLY IMPLEMENTED": 1, "NOT REVIEWED": 2,
          "BLOCKED": 3, "VERIFIED": 4, "DEFERRED P3": 5}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+", help="Show exact rows, including closed or blocked IDs")
    parser.add_argument("--group", choices=["all", *GROUPS.values()], default="all")
    parser.add_argument("--priority", choices=list(PRIORITY))
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--include-blocked", action="store_true")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        tasks = master_tasks(PLAN.read_text(encoding="utf-8"))
        rows, errors = tracker_rows(TRACKER.read_text(encoding="utf-8"), tasks)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Cannot read register: {exc}\n")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    counts = Counter(rows[i][-1] for i in tasks if tasks[i][0] == 3)
    print("Original P0-P2: " + ", ".join(f"{s}={counts[s]}" for s in STATUS if s != "DEFERRED P3"))
    if args.ids:
        unknown = sorted(set(args.ids) - rows.keys())
        if unknown:
            parser.error("Unknown IDs: " + ", ".join(unknown))
        for task_id in dict.fromkeys(args.ids):
            print("\n" + "\n".join(f"{k}: {v}" for k, v in zip(TRACKER_COLUMNS, rows[task_id])))
        return
    excluded = {"VERIFIED", "DEFERRED P3"}
    if not args.include_blocked:
        excluded.add("BLOCKED")
    selected = [i for i, (group, priority) in tasks.items()
                if (args.group == "all" or GROUPS[group] == args.group)
                and (args.priority is None or priority == args.priority)
                and rows[i][-1] not in excluded]
    selected.sort(key=lambda i: (PRIORITY[tasks[i][1]], STATUS[rows[i][-1]], i))
    print(f"Showing {min(args.limit, len(selected))} of {len(selected)} eligible rows (review dependencies before editing).")
    for i in selected[:args.limit]:
        row = rows[i]
        print(f"\n{i} | {row[1]} | {row[-1]}\nRequirement: {row[2]}\nGap: {row[4]}\nRemaining: {row[13]}")


if __name__ == "__main__":
    main()
