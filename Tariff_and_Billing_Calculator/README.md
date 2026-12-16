# Billing System

A small Python billing system for a mobile carrier. It reads customer and usage data from CSV files, cleans it, totals each customer's usage for one month, and builds an invoice based on the customer's plan (Prepaid or Postpaid).

## Project Structure

```
.
├── main.py                 # Runs program
├── src/
│   ├── plans.py            # Plan classes: Plan, Prepaid, Postpaid
│   ├── data_access.py      # Reading, cleaning and grouping the CSV data
│   ├── billing.py          # Builds a customer invoice (entry point)
│   └── app.py              # Stores and runs all functions in main
├── tests/
│   └── test_billing.py     # Tests (pytest)
├── data/
│   ├── customers.csv
│   └── usage_records.csv
└── README.md
```

## How It Works

1. **Load and clean** the data (`data_access.py`)
   - `load_customers()` reads `data/customers.csv`, drops rows with a missing ID or plan, strips spaces, normalizes plan names (e.g. `basic` becomes `Basic`) and removes duplicate customers.
   - `load_usage_records()` reads `data/usage_records.csv`, removes duplicates and rows with a missing customer ID or invalid date. Negative or non-numeric values (and call minutes above 1440) are replaced with the column median.
2. **Group by month** with `group_monthly_usage(customers, usage, "YYYY-MM")`. This returns one row per customer with total call minutes, SMS count and data for that month. Customers with no usage get zeros.
3. **Choose the plan type** (`billing.py`)
   - If the customer's earliest usage date is **before** their signup date, they are treated as **Postpaid**.
   - Otherwise they are **Prepaid**.
4. **Calculate the charge** (`plans.py`) and merge it into the customer record to produce the invoice.

## Plans

| Plan  | Monthly fee | Data limit (MB) | SMS limit | Minutes limit |
|-------|-------------|-----------------|-----------|---------------|
| Basic | 1000        | 10000           | 100       | 100           |
| Plus  | 1500        | 15000           | 150       | 150           |
| Max   | 2000        | 20000           | 200       | 200           |

**Charging rules**

- Usage within the limits costs only the monthly fee.
- Each extra unit over a limit (MB of data, SMS, or minute) costs **0.01**.
- **Postpaid** adds a flat **100** fee and sets `late` to `True`.
- An unknown plan name raises `ValueError`.

## Invoice Output

`single_invoice(id)` returns a JSON file with the customer's data plus:

| Key          | Meaning                              |
|--------------|--------------------------------------|
| `base_fee`   | The plan's monthly fee               |
| `status`     | Postpaid or Prepaid                  |
| `extra_data` | MB over the data limit               |
| `extra_sms`  | SMS over the limit                   |
| `extra_min`  | Minutes over the limit               |
| `total`      | Final amount to pay                  |

## Summary Output

`summary()` returns a JSON file with data summary:

| Key          | Meaning                              |
|--------------|--------------------------------------|
| `Users`      | Number of Users                      |
| `Regions`    | Regions and how many users in each   |
| `total_data` | Total data in GB                     |
| `total_sms`  | SMS                                  | 
| `total_min`  | Minutes                              |

## All and Each Output

All`invoices()` returns one JSON File with all invoices

Each`each()` returns each invoice seperately 

## Top Bills Output

`highest()` returns JSON file with highest bills
takes input(int) that represents the number of top bills 
Default Value: 5

## Input File Format

**data/customers.csv**

```csv
customer_id,name,plan,region,signup_date
C001,Ali,Basic,Cairo,2024-01-01
```

**data/usage_records.csv**

```csv
customer_id,date,call_minutes,sms_count,data_mb
C001,2024-05-01,10,5,100
```

Missing files, empty files, or missing columns raise `FileNotFoundError` / `ValueError`.

## Requirements

- Python 3.8+
- pandas
- pytest (for the tests)

```bash
pip install pandas pytest
```

## How to Run
Uses CLI

Run the program using the following commands:

```bash
# Build an invoice for a specific ID
python main.py id C0001

# Show the summary for the past month
python main.py summary

# Save all invoices in one JSON file
python main.py all

# Save each invoice separately
python main.py each

# Show the 5 highest bills (default)
python main.py high

# Show the 10 highest bills
python main.py high 10

Run the tests:

```bash
pytest
```

## Notes

- The billing month is currently hardcoded as `"2026-11"` inside `start()` in `billing.py`. Change it there to bill a different month.
- Customer IDs are read as strings, so pass the ID as a string (e.g. `'C001'`).