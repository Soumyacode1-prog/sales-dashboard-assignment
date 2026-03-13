import pandas as pd
import numpy as np
import random
from pathlib import Path

random.seed(42)
np.random.seed(42)

RAW = Path(__file__).parent / "data/raw"
RAW.mkdir(parents=True, exist_ok=True)

regions = ["North", "South", "East", "West", None]
customers = pd.DataFrame({
    "customer_id": list(range(1, 101)),
    "name": [f"  Customer {i}  " for i in range(1, 101)],
    "email": [
        f"user{i}@example.com" if i % 7 != 0
        else ("bademail" if i % 14 != 0 else None)
        for i in range(1, 101)
    ],
    "signup_date": (
        pd.date_range("2022-01-01", periods=100, freq="W")
          .strftime("%Y-%m-%d").tolist()
    ),
    "region": [random.choice(regions) for _ in range(100)],
})
dupes = customers.sample(5).copy()
dupes["signup_date"] = "2021-06-01"
customers = pd.concat([customers, dupes], ignore_index=True)
customers.to_csv(RAW / "customers.csv", index=False)
print(f"customers.csv  -> {len(customers)} rows")

products = pd.DataFrame({
    "product_name": ["Laptop", "Phone", "Tablet", "Watch", "Headphones"],
    "category":     ["Electronics", "Electronics", "Electronics", "Accessories", "Accessories"],
    "price":        [999, 699, 499, 299, 199],
})
products.to_csv(RAW / "products.csv", index=False)
print(f"products.csv   -> {len(products)} rows")

product_names = products["product_name"].tolist()
statuses = ["completed", "pending", "done", "canceled", "refunded", "complete"]

def random_date_fmt(date):
    fmt = random.choice(["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"])
    return date.strftime(fmt)

dates = pd.date_range("2023-01-01", periods=300, freq="D")
orders = pd.DataFrame({
    "order_id":   list(range(1, 301)),
    "customer_id": [random.randint(1, 110) if i % 20 != 0 else None for i in range(300)],
    "product":    [random.choice(product_names) for _ in range(300)],
    "amount":     [round(random.uniform(50, 1200), 2) if random.random() > 0.08 else None for _ in range(300)],
    "status":     [random.choice(statuses) for _ in range(300)],
    "order_date": [random_date_fmt(d) for d in dates],
})
orders.to_csv(RAW / "orders.csv", index=False)
print(f"orders.csv     -> {len(orders)} rows")
print("\nDone! Check data/raw/ folder")
