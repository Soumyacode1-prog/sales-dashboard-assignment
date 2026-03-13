"""
Part 3 — Backend API  (FastAPI)
Usage: uvicorn backend.main:app --reload --port 8000
"""
import pandas as pd
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Sales Dashboard API")

# Allow frontend (on any port) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Path to processed CSVs — one level up from this file
DATA = Path(__file__).parent.parent / "data/processed"


def read_csv_or_404(filename: str) -> list[dict]:
    """Read a processed CSV and return as list of records, or raise 404."""
    path = DATA / filename
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Data file '{filename}' not found. Run analyze.py first.",
        )
    try:
        df = pd.read_csv(path)
        # Replace NaN with None so JSON serialises cleanly
        return df.where(pd.notnull(df), None).to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── endpoints ──────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/revenue")
def get_revenue():
    """Monthly revenue trend data."""
    return read_csv_or_404("monthly_revenue.csv")


@app.get("/api/top-customers")
def get_top_customers():
    """Top 10 customers by total spend."""
    return read_csv_or_404("top_customers.csv")


@app.get("/api/categories")
def get_categories():
    """Category performance breakdown."""
    return read_csv_or_404("category_performance.csv")


@app.get("/api/regions")
def get_regions():
    """Regional analysis summary."""
    return read_csv_or_404("regional_analysis.csv")