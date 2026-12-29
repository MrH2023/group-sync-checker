# Group Sync Checker

A small Python tool that compares a **directory group export** against a **group-to-role mapping file** and flags the problems that most often break group sync.

All sample data in this repo is synthetic. No real organization, customer, or directory is represented.

## Why this exists
When roles in an application are mapped to directory groups (for example, Microsoft Entra ID or Active Directory groups), sync fails quietly in a few predictable ways. Checking the group **object ID**, not just the group name, catches the most confusing one: a group that was deleted and recreated with the same name.

## What it checks
| Status | Meaning |
|---|---|
| `OK` | Group exists, was updated recently, and has members |
| `MISSING` | The mapped group ID is not in the directory export |
| `ID_MISMATCH` | A group with the same name exists under a different ID (likely deleted and recreated) |
| `STALE` | Group exists but has not been modified in N days (default 90) |
| `EMPTY` | Group exists but has no members |

## Usage
Requires Python 3.8+ and no third-party packages.

```bash
python3 group_sync_checker.py \
  --directory sample_data/directory_groups.csv \
  --mappings sample_data/role_mappings.csv \
  --as-of 2026-12-08
```

Options: `--stale-days 90`, `--as-of YYYY-MM-DD` (for reproducible runs), `--json findings.json`.
The exit code is `0` when everything is `OK` and `1` otherwise, so it can run in a scheduled job.

## Input formats
`directory_groups.csv`: `group_object_id, display_name, last_modified, member_count`
`role_mappings.csv`: `district, platform_role, mapped_group_name, mapped_group_object_id`

Run it once per directory export. One directory contains one customer's groups.

## Sample output
See `sample_output.txt`.

## Limitations and next steps
- It reads CSV exports. It does not call any directory API.
- Possible extensions: pull groups with the Microsoft Graph API, add nested-group checks, and add an email or ticket summary.
