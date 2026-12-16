"""Build invoice for export"""

import pandas as pd
from src.plans import Prepaid, Postpaid
from src.data_access import load_customers, load_usage_records, group_monthly_usage


def start():
    customers = load_customers()
    usage = load_usage_records()
    monthly_data = group_monthly_usage(customers, usage, "2026-11")
    
    return monthly_data


def build_invoice(id):
    """Determine plan and build one customer invoice."""

    monthly_data = start()

    if id in monthly_data["customer_id"].to_list():
        customer = monthly_data.loc[monthly_data["customer_id"] == id].to_dict(orient="records")[0]
    else:
        raise ValueError("User ID does not exist. Please, enter valid ID")
    
    if customer["earliest_date"] < pd.to_datetime(customer["signup_date"]):
        plan = Postpaid(customer["plan"])
    else:
        plan = Prepaid(customer["plan"])

    usage = {
        "call_minutes": customer["call_minutes"],
        "sms_count": customer["sms_count"],
        "data_mb": customer["data_mb"]
    }

    total = plan.charge(usage)
    total["total"] = round(total["total"], 2)
    customer.update(total)

    return customer
