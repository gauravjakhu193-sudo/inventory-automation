import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import inventory_automation as ia

HEADER = "sku,name,quantity,reorder_level,target_stock,supplier\n"


def make_csv(tmp_path, body, header=HEADER):
    path = tmp_path / "stock.csv"
    path.write_text(header + body, encoding="utf-8")
    return path


def test_valid_input_finds_low_stock(tmp_path):
    """Valid input: low items are found and order quantity is correct."""
    path = make_csv(tmp_path, "A1,Mouse,8,15,60,Sup\nA2,Cable,45,20,100,Sup\n")
    items, errors = ia.read_inventory(path)
    low = ia.find_low_stock(items)
    assert errors == []
    assert [i["sku"] for i in low] == ["A1"]
    assert low[0]["order_qty"] == 52  # 60 - 8


def test_invalid_rows_are_rejected_not_crashing(tmp_path):
    """Invalid input: bad rows are logged and skipped, good rows still processed."""
    path = make_csv(tmp_path, "A1,Mouse,abc,15,60,Sup\n,NoSku,5,5,20,Sup\nA3,Ok,1,5,20,Sup\n")
    items, errors = ia.read_inventory(path)
    assert len(errors) == 2
    assert [i["sku"] for i in items] == ["A3"]


def test_edge_case_quantity_equal_to_reorder_level(tmp_path):
    """Edge case: stock exactly AT the reorder level must be reordered."""
    path = make_csv(tmp_path, "A1,Keyboard,15,15,50,Sup\n")
    items, _ = ia.read_inventory(path)
    assert len(ia.find_low_stock(items)) == 1


def test_negative_and_duplicate_values(tmp_path):
    path = make_csv(tmp_path, "A1,X,-5,10,30,S\nA2,Y,1,10,30,S\nA2,Y2,1,10,30,S\n")
    items, errors = ia.read_inventory(path)
    assert len(items) == 1
    assert len(errors) == 2


def test_missing_column_raises_error(tmp_path):
    path = make_csv(tmp_path, "A1,Mouse,5\n", header="sku,name,quantity\n")
    with pytest.raises(ValueError):
        ia.read_inventory(path)


def test_full_run_creates_report(tmp_path):
    import json
    stock = make_csv(tmp_path, "A1,Mouse,2,10,30,Sup\n")
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({
        "input_file": str(stock),
        "report_file": str(tmp_path / "report.csv"),
        "log_file": str(tmp_path / "run.log"),
    }))
    assert ia.run(str(cfg)) == 0
    assert (tmp_path / "report.csv").exists()


def test_missing_input_file_returns_error_code(tmp_path):
    import json
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({
        "input_file": str(tmp_path / "nope.csv"),
        "report_file": str(tmp_path / "r.csv"),
        "log_file": str(tmp_path / "run.log"),
    }))
    assert ia.run(str(cfg)) == 1
