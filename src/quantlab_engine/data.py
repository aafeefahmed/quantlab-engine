"""Validated daily OHLC inputs."""
import csv
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List

@dataclass(frozen=True)
class Bar:
    date: date
    open: float
    high: float
    low: float
    close: float


def load_bars(path: Path) -> List[Bar]:
    bars: List[Bar] = []
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fields = ("date", "open", "high", "low", "close")
        if not set(fields).issubset(reader.fieldnames or []):
            raise ValueError("CSV needs date, open, high, low, and close columns")
        for row in reader:
            try:
                session = date.fromisoformat(row["date"])
                opening, high, low, close = (float(row[key]) for key in fields[1:])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid date or price on CSV line {reader.line_num}") from error
            prices = (opening, high, low, close)
            if not all(math.isfinite(price) and price > 0 for price in prices):
                raise ValueError(f"Prices must be positive and finite on {session}")
            if low > min(opening, close) or high < max(opening, close):
                raise ValueError(f"Inconsistent OHLC prices on {session}")
            if bars and session <= bars[-1].date:
                raise ValueError("CSV dates must be unique and in ascending order")
            bars.append(Bar(session, opening, high, low, close))
    if not bars:
        raise ValueError("CSV contains no price bars")
    return bars
