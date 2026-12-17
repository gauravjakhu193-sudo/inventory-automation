# Inventory Reorder Automation

Automates the daily task of checking stock levels and producing a reorder list.

## Problem
Staff manually scan a stock spreadsheet to spot low items. This is slow and error-prone.

## What it does
1. Reads `data/inventory.csv`
2. Validates each row (missing SKU, non-numeric, negative, duplicate)
3. Finds items at or below their reorder level
4. Writes `output/reorder_report.csv` with the quantity to order
5. Logs everything to `logs/automation.log`

## Setup
```
python -m venv venv
venv\Scripts\activate        # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

## Run
```
python inventory_automation.py                    # normal data
python inventory_automation.py config_bad.json    # demo with deliberately bad data
```

## Test
```
pytest -v
```

## Folder structure
```
inventory_automation.py   main script
config.json               file paths (no secrets)
data/                     sample input files
tests/                    pytest tests
output/                   generated reports (ignored by Git)
logs/                     run logs (ignored by Git)
```

## Troubleshooting
| Problem | Fix |
|---|---|
| "Input file not found" in log | Check `input_file` path in config.json |
| "missing columns" | CSV header must be: sku,name,quantity,reorder_level,target_stock,supplier |
| Rows rejected | Read the WARNING lines in logs/automation.log |
| `ModuleNotFoundError: pytest` | Run `pip install -r requirements.txt` |

## Limitations
CSV input only; no email or database yet; assumes one supplier per item.
## Troubleshooting

- Missing input file — Check the input_file path in config.json.
- Missing columns — Check that the CSV contains all required headers.
- Rejected rows — Open the log file to find the row numbers and errors.
- Python not recognised — Check that Python is installed and available in your terminal.
