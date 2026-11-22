"""Batch pricing of a shipment ledger.

Known rough edges, flagged in review:
  * `price_file` does CSV parsing, coercion, pricing and reporting in one pass.
  * Rows that fail validation are counted but the reason is lost.
  * Totals are accumulated as floats. Money should not round-trip through
    binary floating point: the running sum carries error (visible in the raw
    value) even when it happens to round to the right cents today.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .rates import RateCard, quote


@dataclass(frozen=True)
class LedgerRow: 
    shipment_id: str
    origin: str
    dest: str
    weight_kg: Decimal
    length_cm: Decimal
    girth_cm: Decimal
    period: str
    residential: bool

def parse_row(row, period_override=None):
    """ Coerce one CSV row into a LedgerRow. """
    return LedgerRow(
        shipment_id=row["shipment_id"],
        origin=row["origin_postal"],
        dest=row["dest_postal"],
        weight_kg=Decimal(row["actual_weight_kg"]),
        length_cm=Decimal(row["length_cm"]),
        girth_cm=Decimal(row["girth_cm"]),
        period=period_override or row["billing_period"],
        residential=row["residential"].strip().lower() == "true", 
    )

def price_file(card_path, ledger_path, period_override=None, verbose=False):

    """Price every row of a shipment ledger and print a summary."""
    card = RateCard.from_csv(card_path)

    total = Decimal("0")
    priced = 0
    skipped = []
    by_zone = {}

    with open(ledger_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                parsed = parse_row(row, period_override)
            except (KeyError, InvalidOperation) as exc:
                skipped.append((row.get("shipment_id", "?"), f"bad field: {exc}")) 
                continue
            try:
                q = quote (
                    card,
                    parsed.origin,
                    parsed.dest,
                    parsed.weight_kg,
                    parsed.period,
                    length_cm=parsed.length_cm,
                    girth_cm=parsed.girth_cm,
                    is_residential=parsed.residential,
                )
            except ValueError as exc:
                skipped.append((parsed.shipment_id, str(exc)))
                continue

            total += q.total
            priced += 1
            by_zone[q.zone_code] = by_zone.get(q.zone_code, 0) + 1

            if verbose:
                print(f"{row['shipment_id']}: {q.zone_code} {q.total}")

    print(f"priced={priced} skipped={len(skipped)} total={total:,.2f}")
    for z in sorted(by_zone):
        print(f"  {z}: {by_zone[z]}")

    return total


if __name__ == "__main__":
    price_file(
        Path(__file__).parent.parent.parent / "data" / "rate_card_2026Q4.csv",
        Path(__file__).parent.parent.parent / "data" / "shipments_fy2026.csv",
    )
