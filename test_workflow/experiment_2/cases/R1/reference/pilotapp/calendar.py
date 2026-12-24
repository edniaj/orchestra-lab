import csv
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).with_name("data")


def records(name):
    with (DATA / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


REPORTING = {
    row["ticker"]: row["reporting_currency"] for row in records("issuers.csv")
}
PERIODS = records("periods.csv")


class Cell(NamedTuple):
    ticker: str
    fiscal: str
    metric: str

    @property
    def key(self):
        return "/".join(self)


def resolve(ticker, raw):
    """Map partners' period identifiers to the reporting master."""
    matches = {
        row["fiscal"]
        for row in PERIODS
        if row["ticker"] == ticker
        and raw in (
            row["fiscal"], row["wire"], row["ending"],
            f"{row['span']}/{row['ending']}",
        )
    }
    if len(matches) != 1:
        raise ValueError("Unknown or ambiguous reporting period")
    return matches.pop()


def parse_cell(key):
    from .metrics import MEASURES

    if not isinstance(key, str) or key.count("/") != 2:
        raise ValueError("Expected ticker/fiscal/metric")
    cell = Cell(*key.split("/"))
    if cell.metric not in MEASURES or resolve(cell.ticker, cell.fiscal) != cell.fiscal:
        raise ValueError("Unknown coverage")
    return cell
