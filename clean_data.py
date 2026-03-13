"""
Part 1 — Data Cleaning  (30 points)
Usage: python clean_data.py
"""
import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

RAW       = Path(__file__).parent / "data/raw"
PROCESSED = Path(__file__).parent / "data/processed"
PROCESSED.mkdir(parents=True, exist_ok=True)


# ── helpers ────────────────────────────────────────────────────────────────────

def load_csv(path: Path) -> pd.DataFrame:
    """Load CSV with friendly error messages."""
    try:
        df = pd.read_csv(path)
        if df.empty:
            raise pd.errors.EmptyDataError(f"{path.name} is empty.")
        return df
    except FileNotFoundError:
        raise FileNotFoundError(f"❌  File not found: {path}")
    except pd.errors.EmptyDataError as e:
        raise pd.errors.EmptyDataError(f"❌  {e}")


def print_report(name: str, before: pd.DataFrame, after: pd.DataFrame, dupes_removed: int = 0):
    """Print a cleaning summary report."""
    print(f"\n{'='*55}")
    print(f"  CLEANING REPORT — {name}")
    print(f"{'='*55}")
    print(f"  Rows before : {len(before)}")
    print(f"  Rows after  : {len(after)}")
    print(f"  Duplicates removed: {dupes_removed}")
    print(f"\n  Null counts before → after:")
    for col in before.columns:
        b = int(before[col].isna().sum())
        a = int(after[col].isna().sum()) if col in after.columns else "—"
        print(f"    {col:<25} {b:>4}  →  {a}")
    print(f"{'='*55}\n")


# ── 1.1  customers.csv ─────────────────────────────────────────────────────────

def clean_customers() -> pd.DataFrame:
    df_raw = load_csv(RAW / "customers.csv")
    df = df_raw.copy()

    # Remove duplicates — keep most recent signup_date
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce")
    dupes_before = len(df)
    df = df.sort_values("signup_date", ascending=True, na_position="first")
    df = df.drop_duplicates(subset=["customer_id"], keep="last")
    dupes_removed = dupes_before - len(df)

    # Warn about unparseable dates
    if df["signup_date"].isna().any():
        logging.warning(
            "%d signup_date value(s) could not be parsed → set to NaT",
            df["signup_date"].isna().sum(),
        )

    # Standardize email; mark invalid
    df["email"] = df["email"].str.lower().str.strip()
    df["is_valid_email"] = df["email"].apply(
        lambda e: isinstance(e, str) and "@" in e and "." in e
    )

    # Strip whitespace from name & region
    df["name"]   = df["name"].str.strip()
    df["region"] = df["region"].str.strip() if df["region"].dtype == object else df["region"]

    # Fill missing region
    df["region"] = df["region"].fillna("Unknown")

    print_report("customers.csv", df_raw, df, dupes_removed)
    df.to_csv(PROCESSED / "customers_clean.csv", index=False)
    print("  ✅  Saved → data/processed/customers_clean.csv")
    return df


# ── 1.2  orders.csv ────────────────────────────────────────────────────────────

STATUS_MAP = {
    "done":     "completed",
    "complete": "completed",
    "canceled": "cancelled",
    "cancel":   "cancelled",
}
VALID_STATUSES = {"completed", "pending", "cancelled", "refunded"}


def parse_date(val):
    """Try three date formats; return NaT on failure."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return pd.to_datetime(val, format=fmt)
        except (ValueError, TypeError):
            pass
    return pd.NaT


def clean_orders() -> pd.DataFrame:
    df_raw = load_csv(RAW / "orders.csv")
    df = df_raw.copy()

    # Drop rows where BOTH customer_id AND order_id are null
    before_drop = len(df)
    df = df.dropna(subset=["customer_id", "order_id"], how="all")
    dropped = before_drop - len(df)
    if dropped:
        logging.warning("Dropped %d unrecoverable rows (both IDs null).", dropped)

    # Parse order_date with multi-format support
    df["order_date"] = df["order_date"].apply(parse_date)
    if df["order_date"].isna().any():
        logging.warning(
            "%d order_date value(s) could not be parsed → set to NaT",
            df["order_date"].isna().sum(),
        )

    # Fill missing amount with per-product median
    df["amount"] = df.groupby("product")["amount"].transform(
        lambda x: x.fillna(x.median())
    )

    # Normalize status
    df["status"] = df["status"].str.lower().str.strip()
    df["status"] = df["status"].replace(STATUS_MAP)
    df["status"] = df["status"].where(df["status"].isin(VALID_STATUSES), other="pending")

    # Derived column: YYYY-MM
    df["order_year_month"] = df["order_date"].dt.strftime("%Y-%m")

    print_report("orders.csv", df_raw, df, dropped)
    df.to_csv(PROCESSED / "orders_clean.csv", index=False)
    print("  ✅  Saved → data/processed/orders_clean.csv")
    return df


# ── main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🧹  Starting data cleaning...\n")
    clean_customers()
    clean_orders()
    print("\n🎉  Cleaning complete!\n")