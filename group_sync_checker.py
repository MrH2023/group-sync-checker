#!/usr/bin/env python3
"""Group sync checker: compare a directory group export with a role-mapping file.

Flags the problems that most often break group-to-role sync:
  MISSING     mapped group ID not in the directory export (deleted, or ID changed)
  ID_MISMATCH mapped group name exists in the directory under a different ID
              (the group was likely deleted and recreated)
  STALE       group exists but has not been modified in N days
  EMPTY       group exists but has no members

Uses only the Python standard library. All sample data is synthetic.
"""
import argparse
import csv
import json
import sys
from datetime import date, datetime


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(directory, mappings, as_of, stale_days):
    by_id = {g["group_object_id"].strip().lower(): g for g in directory}
    by_name = {}
    for g in directory:
        by_name.setdefault(g["display_name"].strip().lower(), []).append(g)

    findings = []
    for m in mappings:
        gid = m["mapped_group_object_id"].strip().lower()
        name = m["mapped_group_name"].strip()
        base = {"district": m["district"], "role": m["platform_role"], "group": name}
        group = by_id.get(gid)

        if group is None:
            same_name = by_name.get(name.lower(), [])
            if same_name:
                new_id = same_name[0]["group_object_id"]
                findings.append({**base, "status": "ID_MISMATCH",
                                 "detail": f"name found with a different ID ({new_id}); group was likely recreated"})
            else:
                findings.append({**base, "status": "MISSING",
                                 "detail": "mapped group ID not found in directory export"})
            continue

        issues = False
        last = datetime.strptime(group["last_modified"], "%Y-%m-%d").date()
        age = (as_of - last).days
        if age > stale_days:
            findings.append({**base, "status": "STALE",
                             "detail": f"last modified {group['last_modified']} ({age} days ago)"})
            issues = True
        if int(group["member_count"]) == 0:
            findings.append({**base, "status": "EMPTY", "detail": "group has 0 members"})
            issues = True
        if not issues:
            findings.append({**base, "status": "OK", "detail": "group exists, recent, has members"})
    return findings


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--directory", required=True, help="CSV export of directory groups")
    p.add_argument("--mappings", required=True, help="CSV of group-to-role mappings")
    p.add_argument("--stale-days", type=int, default=90, help="days before a group is flagged STALE (default 90)")
    p.add_argument("--as-of", default=None, help="reference date YYYY-MM-DD (default: today)")
    p.add_argument("--json", dest="json_out", help="also write findings to this JSON file")
    a = p.parse_args()

    as_of = datetime.strptime(a.as_of, "%Y-%m-%d").date() if a.as_of else date.today()
    findings = check(load_csv(a.directory), load_csv(a.mappings), as_of, a.stale_days)

    print(f"Group sync check (as of {as_of}, stale after {a.stale_days} days)\n")
    print(f"{'DISTRICT':<22}{'ROLE':<18}{'GROUP':<26}{'STATUS':<12}DETAIL")
    for f in findings:
        print(f"{f['district']:<22}{f['role']:<18}{f['group']:<26}{f['status']:<12}{f['detail']}")

    counts = {}
    for f in findings:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    print("\nSummary: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump(findings, fh, indent=2)
    sys.exit(0 if set(counts) <= {"OK"} else 1)


if __name__ == "__main__":
    main()
