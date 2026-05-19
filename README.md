# CSV Matcher

A simple Python script that compares one or more "update" CSV files against a
master CSV, matches on a unique-identifier column, and updates a target field
in the master based on whether each record exists in any of the smaller files.

Built for the common reconciliation pattern: *"I have a master list of 20k
records and a few smaller files telling me which of them changed. Update a
status column accordingly."*

## How it works

1. Reads every update CSV and builds a single set of all identifier values.
2. Iterates through the master CSV and checks each row's identifier against that set.
3. Sets a target column to one value if the row matched, and (optionally) a
   different value if it didn't.
4. Writes the updated master to a new CSV. Original file is never modified.

Performance: 20,000 master rows + 10,000 update rows runs in well under 5 seconds.

## Install

Python 3.10+ and pandas:

```bash
pip install pandas
```

## Usage

```bash
python csv_matcher.py \
  --master master.csv \
  --updates file1.csv file2.csv file3.csv \
  --key customer_id \
  --field status \
  --match_value "Active" \
  --no_match_value "Inactive" \
  --output updated_master.csv
```

### Flags

| Flag | Description |
|------|-------------|
| `--master` | Path to the master CSV |
| `--updates` | One or more smaller CSV files (space-separated) |
| `--key` | Column name with the unique identifier (must exist in master + every update) |
| `--field` | Column in master to update — created automatically if it doesn't exist |
| `--match_value` | Value to write when the record IS found in any update |
| `--no_match_value` | (Optional) Value to write when NOT found. If omitted, non-matching rows are left unchanged. |
| `--output` | Path for the updated CSV |

### Example with omitted `--no_match_value`

```bash
python csv_matcher.py \
  --master master.csv \
  --updates paid_customers.csv \
  --key email \
  --field payment_status \
  --match_value "Paid" \
  --output master_with_payments.csv
```

This will only set `payment_status = "Paid"` for matched rows and leave all
other rows untouched.

## Test data

The `test_data/` folder contains a small example so you can run a sanity check:

```bash
python csv_matcher.py \
  --master test_data/master.csv \
  --updates test_data/update1.csv test_data/update2.csv \
  --key customer_id \
  --field status \
  --match_value "Active" \
  --no_match_value "Inactive" \
  --output test_data/updated_master.csv
```

Expected output: 230 Active, 770 Inactive (out of 1,000 master rows).

## Notes

- Whitespace around identifier values is automatically stripped before comparison.
- The script accepts any column names — `customer_id`, `account_number`, `email`, etc.
- All other columns and the original row order in the master are preserved.
