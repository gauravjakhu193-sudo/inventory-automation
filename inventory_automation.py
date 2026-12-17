"""Inventory reorder automation.

Reads a stock CSV, validates every row, finds items that need reordering
and writes a reorder report. Problems are logged, never silently ignored.
"""
import csv
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

REQUIRED_COLUMNS = ["sku", "name", "quantity", "reorder_level", "target_stock", "supplier"]
logger = logging.getLogger("inventory")


def setup_logging(log_file):
    """Send log messages to a file AND the screen."""
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    for handler in (logging.FileHandler(log_file), logging.StreamHandler()):
        handler.setFormatter(fmt)
        logger.addHandler(handler)


def load_config(path):
    """Read settings (file paths) from a JSON file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_row(row, line_no):
    """Check one CSV row. Returns (clean_item, None) or (None, error_message)."""
    sku = (row.get("sku") or "").strip()
    if not sku:
        return None, f"Line {line_no}: missing SKU"
    try:
        quantity = int(row["quantity"])
        reorder_level = int(row["reorder_level"])
        target_stock = int(row["target_stock"])
    except (ValueError, TypeError):
        return None, f"Line {line_no} ({sku}): quantity/reorder_level/target_stock must be whole numbers"
    if quantity < 0 or reorder_level < 0:
        return None, f"Line {line_no} ({sku}): numbers cannot be negative"
    if target_stock < reorder_level:
        return None, f"Line {line_no} ({sku}): target_stock is below reorder_level"
    return {
        "sku": sku,
        "name": (row.get("name") or "").strip(),
        "quantity": quantity,
        "reorder_level": reorder_level,
        "target_stock": target_stock,
        "supplier": (row.get("supplier") or "").strip(),
    }, None


def read_inventory(path):
    """Load the CSV. Returns (valid_items, error_messages)."""
    items, errors, seen = [], [], set()
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Input file is missing columns: {missing}")
        for line_no, row in enumerate(reader, start=2):  # line 1 is the header
            item, error = validate_row(row, line_no)
            if error:
                errors.append(error)
                logger.warning(error)
            elif item["sku"] in seen:
                msg = f"Line {line_no} ({item['sku']}): duplicate SKU skipped"
                errors.append(msg)
                logger.warning(msg)
            else:
                seen.add(item["sku"])
                items.append(item)
    return items, errors


def find_low_stock(items):
    """Items at or below their reorder level, with how many to order."""
    low = []
    for item in items:
        if item["quantity"] <= item["reorder_level"]:
            low.append({**item, "order_qty": item["target_stock"] - item["quantity"]})
    return low


def write_report(low_items, path):
    """Save the reorder list as a CSV the buyer can use straight away."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fields = ["sku", "name", "supplier", "quantity", "reorder_level", "order_qty"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(low_items)


def run(config_path="config.json"):
    """Run the whole workflow. Returns 0 on success, 1 on failure."""
    config = load_config(config_path)
    setup_logging(config["log_file"])
    logger.info("Run started %s", datetime.now().isoformat(timespec="seconds"))
    try:
        items, errors = read_inventory(config["input_file"])
    except FileNotFoundError:
        logger.error("Input file not found: %s", config["input_file"])
        return 1
    except ValueError as exc:
        logger.error(str(exc))
        return 1
    low = find_low_stock(items)
    write_report(low, config["report_file"])
    logger.info("Valid rows: %d | Rejected rows: %d | Items to reorder: %d",
                len(items), len(errors), len(low))
    return 0


if __name__ == "__main__":
    cfg = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    sys.exit(run(cfg))
