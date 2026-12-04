import csv
from pathlib import Path


def revenue_from_csv(path: str | Path) -> int:
    """Level 3: CSV(price, quantity)의 총 매출을 계산한다."""
    with open(path, encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        return sum(int(row["price"]) * int(row["quantity"]) for row in rows)
