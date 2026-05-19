"""
csv_matcher.py
==============

Compare a master CSV against one or more smaller "update" CSVs, match on a
shared unique-identifier column, and update a target field in the master based
on whether each record exists in any of the smaller files.

Usage:
    python csv_matcher.py \
        --master master.csv \
        --updates file1.csv file2.csv file3.csv \
        --key customer_id \
        --field status \
        --match_value "Active" \
        --no_match_value "Inactive" \
        --output updated_master.csv

Behavior:
    1. Reads the master CSV.
    2. Builds a set of all unique-identifier values from every update CSV.
    3. For every row in the master, sets the target field to --match_value if
       the row's identifier is in the set, otherwise to --no_match_value.
       (If --no_match_value is omitted, non-matching rows are left unchanged.)
    4. Writes the result to --output.

The script preserves all other columns and row order in the master file.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def load_update_ids(paths: list[str], key: str) -> set:
    """Read every update CSV, return the union of identifier values."""
    ids: set = set()
    for p in paths:
        path = Path(p)
        if not path.exists():
            print(f"WARNING: update file not found, skipping: {p}", file=sys.stderr)
            continue
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        if key not in df.columns:
            print(
                f"ERROR: column '{key}' not in {p}. Available: {list(df.columns)}",
                file=sys.stderr,
            )
            sys.exit(2)
        ids.update(df[key].dropna().astype(str).str.strip().tolist())
        print(f"  Loaded {len(df)} rows from {path.name}")
    return ids


def update_master(
    master_path: str,
    update_paths: list[str],
    key: str,
    field: str,
    match_value: str,
    no_match_value: str | None,
    output_path: str,
) -> None:
    print(f"Loading update CSVs ({len(update_paths)} file(s))...")
    update_ids = load_update_ids(update_paths, key)
    print(f"  Total unique identifiers in updates: {len(update_ids)}")
    print()

    print(f"Loading master CSV: {master_path}")
    master = pd.read_csv(master_path, dtype=str, keep_default_na=False)
    print(f"  {len(master)} rows, columns: {list(master.columns)}")

    if key not in master.columns:
        print(
            f"ERROR: column '{key}' not in master. Available: {list(master.columns)}",
            file=sys.stderr,
        )
        sys.exit(2)

    if field not in master.columns:
        print(f"  Column '{field}' not in master — will be created.")
        master[field] = ""

    keys_in_master = master[key].astype(str).str.strip()
    matches = keys_in_master.isin(update_ids)

    matched_count = int(matches.sum())
    unmatched_count = int(len(master) - matched_count)

    master.loc[matches, field] = match_value
    if no_match_value is not None:
        master.loc[~matches, field] = no_match_value

    print()
    print(f"Match summary:")
    print(f"  Matched   : {matched_count}")
    print(f"  Unmatched : {unmatched_count}")

    master.to_csv(output_path, index=False)
    print()
    print(f"Wrote {len(master)} rows to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Match smaller CSVs against a master CSV and update a target field."
    )
    parser.add_argument("--master", required=True, help="Path to the master CSV")
    parser.add_argument(
        "--updates",
        required=True,
        nargs="+",
        help="One or more smaller CSV files containing subsets of identifiers",
    )
    parser.add_argument(
        "--key", required=True, help="Column name with the unique identifier (must exist in both files)"
    )
    parser.add_argument(
        "--field", required=True, help="Column name in master to update (created if missing)"
    )
    parser.add_argument(
        "--match_value", required=True, help="Value to write when a record IS in any update file"
    )
    parser.add_argument(
        "--no_match_value",
        default=None,
        help="Value to write when a record is NOT in any update file (omit to leave unchanged)",
    )
    parser.add_argument("--output", required=True, help="Output CSV path")
    args = parser.parse_args()

    update_master(
        master_path=args.master,
        update_paths=args.updates,
        key=args.key,
        field=args.field,
        match_value=args.match_value,
        no_match_value=args.no_match_value,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()
