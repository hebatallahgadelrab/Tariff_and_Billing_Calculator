"""App Functions"""
import pandas as pd
import json
from pathlib import Path
from src.billing import start, build_invoice

saves_dir = Path("saves")
monthly_data = start()

def structure(id):

    customer = build_invoice(id)

    invoice = {
            "Name": customer["name"],
            "Region": customer["region"],
            "Plan": customer["plan"],
            "Base Fee": customer["base_fee"],
            "Status": "",
            "Extra Data": customer["extra_data"],
            "Total Data": customer["data_mb"],
            "Extra Minutes": customer["extra_min"],
            "Total Minutes": customer["call_minutes"],
            "Extra SMS": customer["extra_sms"],
            "Total SMS": customer["sms_count"],
            "Total Charge": customer["total"]
        }
    
    if customer["late"]:
        invoice["Status"] = "Postpaid"
    else:
        invoice["Status"] = "Prepaid"

    return(invoice)

def single_invoice(args):
    """Print customer invoices."""
    id = args.id
    invoice = structure(id)

    with open ( saves_dir / f"invoice{id}.json", "w", encoding= "utf-8") as f:
        json.dump(invoice, f, indent=4)

def invoices(args):
    invoice_list = []

    for i in monthly_data["customer_id"].to_list():
        invoice_list.append(structure(i))

    with open (saves_dir / "all_invoices.json", "w", encoding= "utf-8") as f:
            json.dump(invoice_list, f, indent=4)
            f.write("\n")

def each(args):
    for i in monthly_data["customer_id"].to_list():#[:5]:
         with open (saves_dir / f"invoice{i}.json", "w", encoding= "utf-8") as f:
            json.dump(structure(i), f, indent=4)

def summary(args):
    stats = {}
    stats["Number of Users"] = len(monthly_data)
    stats["Regions"] = list(monthly_data["region"].value_counts().items())
    stats["Total Minutes"] = float(monthly_data["call_minutes"].sum())
    stats["Total SMS"] = float(monthly_data["sms_count"].sum())
    stats["Total Data in GB"] = float(monthly_data["data_mb"].sum()) / 1000
    with open ( saves_dir / "summary.json", "w", encoding= "utf-8") as f:
            json.dump(stats, f, indent=4)

def highest(args):
    x = args.high
    customer_list = []
    if not isinstance(x, int) or x <= 0:
        raise ValueError("Input Should be a positive number")
    
    for i in monthly_data["customer_id"].to_list():
        customer = build_invoice(i)
        customer_list.append({"Name": customer["name"],"ID": customer["customer_id"], "Bill": customer["total"]})

    top = sorted(customer_list, key=lambda item: item["Bill"], reverse=True)[:x]
    with open ( saves_dir / f"top{x}_bills.json", "w", encoding= "utf-8") as f:
                json.dump(top, f, indent=4)
