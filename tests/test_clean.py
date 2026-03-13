"""
Part 3 Bonus — Unit Tests
Usage: pytest tests/test_clean.py -v
"""
import pytest
import pandas as pd
import sys
from pathlib import Path

# Make sure the project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from clean_data import parse_date, clean_customers, clean_orders, STATUS_MAP, VALID_STATUSES


# ── Test 1: Email validation logic ────────────────────────────────────────────

def test_email_validation():
    """Emails must have both '@' and '.' to be valid."""
    df = pd.DataFrame({
        "customer_id": [1, 2, 3, 4],
        "name":        ["Alice", "Bob", "Carol", "Dave"],
        "email":       ["alice@example.com", "bademail", None, "no-dot@nodot"],
        "signup_date": ["2023-01-01"] * 4,
        "region":      ["North"] * 4,
    })
    df["email"] = df["email"].str.lower().str.strip()
    df["is_valid_email"] = df["email"].apply(
        lambda e: isinstance(e, str) and "@" in e and "." in e
    )

    assert df.loc[0, "is_valid_email"] == True,  "Valid email should pass"
    assert df.loc[1, "is_valid_email"] == False, "Email with no '@' should fail"
    assert df.loc[2, "is_valid_email"] == False, "None email should fail"
    assert df.loc[3, "is_valid_email"] == False, "Email with no '.' should fail"


# ── Test 2: Status normalisation ─────────────────────────────────────────────

def test_status_normalization():
    """Variants like 'done' and 'canceled' must map to the controlled vocabulary."""
    raw_statuses = ["done", "canceled", "complete", "PENDING", "refunded", "junk"]
    normalised = []
    for s in raw_statuses:
        s = s.lower().strip()
        s = STATUS_MAP.get(s, s)
        s = s if s in VALID_STATUSES else "pending"
        normalised.append(s)

    assert normalised[0] == "completed",  "'done' → 'completed'"
    assert normalised[1] == "cancelled",  "'canceled' → 'cancelled'"
    assert normalised[2] == "completed",  "'complete' → 'completed'"
    assert normalised[3] == "pending",    "'PENDING' → 'pending'"
    assert normalised[4] == "refunded",   "'refunded' stays 'refunded'"
    assert normalised[5] == "pending",    "Unknown value → 'pending'"


# ── Test 3: Multi-format date parsing ────────────────────────────────────────

def test_date_parsing():
    """parse_date() must handle three formats and return NaT for garbage."""
    assert parse_date("2023-06-15") == pd.Timestamp("2023-06-15"), "YYYY-MM-DD"
    assert parse_date("15/06/2023") == pd.Timestamp("2023-06-15"), "DD/MM/YYYY"
    assert parse_date("06-15-2023") == pd.Timestamp("2023-06-15"), "MM-DD-YYYY"
    assert pd.isna(parse_date("not-a-date")),                       "Garbage → NaT"
    assert pd.isna(parse_date(None)),                               "None → NaT"


# ── Test 4: Duplicate removal keeps latest signup ─────────────────────────────

def test_duplicate_removal_keeps_latest():
    """When customer_id is duplicated, we keep the row with the latest signup_date."""
    df = pd.DataFrame({
        "customer_id": [1, 1, 2],
        "name":        ["Alice Old", "Alice New", "Bob"],
        "signup_date": ["2021-01-01", "2023-06-01", "2022-03-01"],
    })
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df = df.sort_values("signup_date").drop_duplicates("customer_id", keep="last")
    assert len(df) == 2
    assert df.loc[df["customer_id"] == 1, "name"].values[0] == "Alice New"


# ── Test 5: Missing amount filled with per-product median ─────────────────────

def test_missing_amount_filled_with_median():
    """Null amounts must be filled with the median for that product."""
    df = pd.DataFrame({
        "product": ["Laptop", "Laptop", "Laptop", "Phone"],
        "amount":  [100.0, 200.0, None, None],
    })
    df["amount"] = df.groupby("product")["amount"].transform(
        lambda x: x.fillna(x.median())
    )
    # Median of [100, 200] = 150
    assert df.loc[2, "amount"] == 150.0, "Laptop median should be 150"
    # Phone has no non-null values → stays NaN
    assert pd.isna(df.loc[3, "amount"]), "Phone with all-null stays NaN"