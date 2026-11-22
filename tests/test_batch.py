from decimal import Decimal, InvalidOperation

import pytest

from shipcalc.batch import parse_row


def test_parse_row_coerces_decimals():
    row = {
        "shipment_id": "S1", "origin_postal": "M5V", "dest_postal": "V6B",
        "actual_weight_kg": "12.5", "length_cm": "40", "girth_cm": "90",
        "billing_period": "2026-10", "residential": "True",
    }
    parsed = parse_row(row)
    assert parsed.weight_kg == Decimal("12.5")
    assert parsed.residential is True

def test_parse_row_period_override_wins():
    row = {
        "shipment_id": "S2", "origin_postal": "M5V", "dest_postal": "V6B",
        "actual_weight_kg": "1", "length_cm": "1", "girth_cm": "1",
        "billing_period": "2026-09", "residential": "false",  
    }
    assert parse_row(row, period_override="2026-11").period == "2026-11"

def test_parse_row_rejects_bad_weight():
    row = {
        "shipment_id": "S3", "origin_postal": "M5V", "dest_postal": "V6B",
        "actual_weight_kg": "heavy", "length_cm": "1", "girth_cm": "1",
        "billing_period": "2026-10", "residential": "false",
    }

    with pytest.raises(InvalidOperation):
        parse_row(row)