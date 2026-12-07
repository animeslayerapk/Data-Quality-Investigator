# Data Quality Investigator

A focused data-quality investigation prototype for CSV/Excel files. It profiles columns, flags configurable business-rule violations, previews repairs, screens unusual numeric rows with Isolation Forest, and exports a repair audit trail.

## Run locally
1. Install Python 3.10+.
2. `python -m venv .venv` and activate it.
3. `pip install -r requirements.txt`
4. `streamlit run app.py`

## Features
- CSV and Excel input
- Missingness, duplicates, types and distinct-value profile
- Configurable checks for duplicate IDs, negative quantities/prices, arithmetic total mismatch, and date-order violations
- Isolation Forest anomaly screening with configurable expected outlier fraction
- Repair preview that preserves the original in memory
- Downloadable reviewed CSV, violations CSV, and audit log

## Limits
Rule violations are signals for review, not proof of a defect. Validate business rules for your own domain before relying on outputs. Uploaded data is processed by the app session; do not upload confidential data to an untrusted deployment.

Student: Saad | Roll number: MSDS26018

## Verification
Run `python -m compileall -q .` and `pytest -q` to check Python syntax and the included dataset-quality smoke tests. GitHub Actions runs these checks automatically on pushes and pull requests.

For legacy `.xls` workbooks, the `xlrd` dependency is included; `.xlsx` files use `openpyxl`.
