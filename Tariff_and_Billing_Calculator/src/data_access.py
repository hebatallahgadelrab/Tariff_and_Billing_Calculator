"""Data access: read, clean and group usage per customer for one month."""

from datetime import datetime

import pandas as pd

NUMERIC_COLUMNS = ["call_minutes", "sms_count", "data_mb"]


def read_csv_safely(path, required_columns):
    """Read a CSV. Raises FileNotFoundError / ValueError for bad files."""
    try:
        df = pd.read_csv(path, dtype={"customer_id": str})
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {path}")
    except pd.errors.EmptyDataError:
        raise ValueError(f"File is empty: {path}")

    if df.empty:
        raise ValueError(f"No rows in file: {path}")

    missing = set(required_columns) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in {path}: {missing}")

    return df


def clean_customers_data(customers):
    """Drop rows with missing ID/plan, strip spaces, fix plan names, drop duplicates."""
    before = len(customers)

    # dropna BEFORE astype(str), so missing values do not become "nan"
    customers = customers.dropna(subset=["customer_id", "plan"]).copy()

    for col in ["customer_id", "name", "region", "plan"]:
        customers[col] = customers[col].astype(str).str.strip()
    customers["plan"] = customers["plan"].str.title()

    customers = customers[customers["customer_id"] != ""]
    customers = customers.drop_duplicates(subset="customer_id", keep="first")

    #print(f"[customers] rows removed: {before - len(customers)}")
    #print(f"[customers] plans found: {sorted(customers['plan'].unique())}")
    return customers


def clean_usage_data(usage):
    """Drop duplicates/missing IDs; wrong numbers become the column median."""
    before = len(usage)

    usage = usage.dropna(subset=["customer_id"]).drop_duplicates().copy()
    usage["customer_id"] = usage["customer_id"].astype(str).str.strip()

    for column in NUMERIC_COLUMNS:
        usage[column] = pd.to_numeric(usage[column], errors="coerce")
        usage[column] = usage[column].where(usage[column] >= 0)  # negative -> NaN

    usage["call_minutes"] = usage["call_minutes"].where(usage["call_minutes"] <= 1440)

    for column in NUMERIC_COLUMNS:
        # median_value = usage[column].median()     

        # if pd.isna(median_value):
        #     raise ValueError(f"Cannot calculate median for {column}")
        
        usage[column] = usage.groupby("customer_id")[column].transform(
            lambda x: x.fillna(x.median())
        )
        # usage[column] = usage[column].fillna(median_value)

    #print(f"[usage] rows removed: {before - len(usage)}")
    return usage


def load_customers(path="data/customers.csv"):
    """Return the clean customers DataFrame. Raises ValueError on bad data."""
    customers = read_csv_safely(
        path, ["customer_id", "name", "plan", "region", "signup_date"]
    )
    customers = clean_customers_data(customers)

    if customers.empty:
        raise ValueError("No valid customers after cleaning")
    return customers


def load_usage_records(path="data/usage_records.csv"):
    """Return the clean usage DataFrame. Raises ValueError on bad data."""
    usage = read_csv_safely(
        path, ["customer_id", "date", "call_minutes", "sms_count", "data_mb"]
    )
    usage = clean_usage_data(usage)

    usage["date"] = pd.to_datetime(usage["date"], errors="coerce")
    bad_dates = usage["date"].isna().sum()
    usage = usage.dropna(subset=["date"])
    #print(f"[usage] rows removed (invalid date): {bad_dates}")

    if usage.empty:
        raise ValueError("No valid usage records after cleaning")
    return usage


def group_monthly_usage(customers, usage, month):
    """One row per customer with total usage for month ("YYYY-MM").

    Raises ValueError if month is not in YYYY-MM form.
    """
    try:
        datetime.strptime(month, "%Y-%m")
    except (ValueError, TypeError):
        raise ValueError("month must look like YYYY-MM, e.g. 2024-05")

    monthly = usage[usage["date"].dt.strftime("%Y-%m") == month]

    grouped = monthly.groupby("customer_id")[NUMERIC_COLUMNS].sum().reset_index()

    result = customers.merge(grouped, on="customer_id", how="left")
    result[NUMERIC_COLUMNS] = result[NUMERIC_COLUMNS].fillna(0)

    # One earliest date for ALL usage records (same value in every row)
    result["earliest_date"] = usage["date"].min()

    return result
