"""
Part 2 — Data Merging & Analysis  (30 points)
Usage: python analyze.py
"""
import pandas as pd
from pathlib import Path

PROCESSED = Path(__file__).parent / "data/processed"
RAW       = Path(__file__).parent / "data/raw"


# ── helpers ────────────────────────────────────────────────────────────────────

def load_csv(path: Path) -> pd.DataFrame:
    try:
        df = pd.read_csv(path)
        if df.empty:
            raise pd.errors.EmptyDataError(f"{path.name} is empty.")
        return df
    except FileNotFoundError:
        raise FileNotFoundError(f"❌  File not found: {path}. Did you run clean_data.py first?")
    except pd.errors.EmptyDataError as e:
        raise pd.errors.EmptyDataError(f"❌  {e}")


def save(df: pd.DataFrame, filename: str):
    path = PROCESSED / filename
    df.to_csv(path, index=False)
    print(f"  ✅  Saved → data/processed/{filename}  ({len(df)} rows)")


# ── 2.1  Merging ───────────────────────────────────────────────────────────────

def build_full_data():
    customers = load_csv(PROCESSED / "customers_clean.csv")
    orders    = load_csv(PROCESSED / "orders_clean.csv")
    products  = load_csv(RAW / "products.csv")

    # Left-join orders onto customers
    orders_with_customers = orders.merge(
        customers, on="customer_id", how="left"
    )

    # Left-join products onto the merged frame
    full_data = orders_with_customers.merge(
        products, left_on="product", right_on="product_name", how="left"
    )

    # Report unmatched rows
    no_customer = full_data["name"].isna().sum()
    no_product  = full_data["product_name"].isna().sum()
    print(f"\n  Orders with no matching customer : {no_customer}")
    print(f"  Orders with no matching product  : {no_product}\n")

    return full_data


# ── 2.2  Analysis ──────────────────────────────────────────────────────────────

def monthly_revenue(full_data: pd.DataFrame):
    """Total completed revenue grouped by YYYY-MM."""
    completed = full_data[full_data["status"] == "completed"]
    df = (
        completed
        .groupby("order_year_month", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "total_revenue"})
        .sort_values("order_year_month")
    )
    save(df, "monthly_revenue.csv")
    return df


def top_customers(full_data: pd.DataFrame):
    """Top 10 customers by total completed spend, with churn flag."""
    completed = full_data[full_data["status"] == "completed"].copy()
    completed["order_date"] = pd.to_datetime(completed["order_date"], errors="coerce")

    df = (
        completed
        .groupby(["customer_id", "name", "region"], as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "total_spend"})
        .nlargest(10, "total_spend")
    )

    # Churn flag: no completed order in the last 90 days
    latest_date = completed["order_date"].max()
    cutoff      = latest_date - pd.Timedelta(days=90)
    active_ids  = set(
        completed.loc[completed["order_date"] >= cutoff, "customer_id"]
    )
    df["churned"] = ~df["customer_id"].isin(active_ids)

    save(df, "top_customers.csv")
    return df


def category_performance(full_data: pd.DataFrame):
    """Revenue, avg order value, and order count by product category."""
    completed = full_data[full_data["status"] == "completed"]
    df = (
        completed
        .groupby("category", as_index=False)
        .agg(
            total_revenue   =("amount", "sum"),
            avg_order_value =("amount", "mean"),
            num_orders      =("order_id", "count"),
        )
    )
    df["avg_order_value"] = df["avg_order_value"].round(2)
    save(df, "category_performance.csv")
    return df


def regional_analysis(full_data: pd.DataFrame):
    """Customer count, order count, revenue, and avg revenue per customer by region."""
    df = (
        full_data
        .groupby("region", as_index=False)
        .agg(
            num_customers=("customer_id", "nunique"),
            num_orders   =("order_id",    "count"),
            total_revenue=("amount",      "sum"),
        )
    )
    df["avg_revenue_per_customer"] = (
        df["total_revenue"] / df["num_customers"]
    ).round(2)
    save(df, "regional_analysis.csv")
    return df


# ── main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n📊  Starting analysis...\n")
    full_data = build_full_data()

    monthly_revenue(full_data)
    top_customers(full_data)
    category_performance(full_data)
    regional_analysis(full_data)

    print("\n🎉  Analysis complete!\n")