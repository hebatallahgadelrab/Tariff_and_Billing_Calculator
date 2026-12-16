"""Tests for the billing system."""
from src import billing
from src import plans
import pytest
from src import data_access
import pytest
import pandas as pd
from src import app

def test_charge_under_limit():    #0/plus_fess/pre under limit/post under limit
    usage = {"call_minutes": 0, "sms_count": 0, "data_mb": 0}
    res = plans.Prepaid("Basic").charge(usage)
    assert res["base_fee"] == 1000
    assert res["total"] == 1000
    assert res["late"] is False


    assert plans.Postpaid("Max").charge(usage)["total"] == 2100

    usage = {"call_minutes": 10, "sms_count": 20, "data_mb": 100}
    assert plans.Prepaid("Plus").charge(usage)["total"] == 1500

    usage = {"call_minutes": 22, "sms_count": 35, "data_mb": 47}
    assert plans.Postpaid("Basic").charge(usage)["total"] == 1100



def test_limit_boundaries(): #equal limits/extra mins
    plan = plans.Prepaid("Basic")
    usage = {"call_minutes": 100, "sms_count": 100, "data_mb": 10000}
    res = plan.charge(usage)
    assert res["extra_min"] == 0
    assert res["extra_sms"] == 0
    assert res["extra_data"] == 0
    assert res["total"] == 1000

    usage = {"call_minutes": 101, "sms_count": 0, "data_mb": 0}
    res = plan.charge(usage)
    assert res["extra_min"] == 1
    assert res["total"] == pytest.approx(1000.01)


def test_extra_charges(): #extra for sms and  /total for extras 
    plan = plans.Prepaid("Basic")

    usage = {"call_minutes": 0, "sms_count": 0, "data_mb": 10500}
    res = plan.charge(usage)
    assert res["extra_data"] == 500
    assert res["total"] == pytest.approx(1005)

    usage = {"call_minutes": 0, "sms_count": 150, "data_mb": 0}
    res = plan.charge(usage)
    assert res["extra_sms"] == 50
    assert res["total"] == pytest.approx(1000.5)

    usage = {"call_minutes": 130, "sms_count": 0, "data_mb": 0}
    res = plan.charge(usage)
    assert res["extra_min"] == 30
    assert res["total"] == pytest.approx(1000.3)

    usage = {"call_minutes": 120, "sms_count": 110, "data_mb": 10100}
    res = plan.charge(usage)
    assert res["extra_min"] == 20
    assert res["extra_sms"] == 10
    assert res["extra_data"] == 100
    assert res["total"] == pytest.approx(1001.3)

def test_unknown_plans():

    with pytest.raises(ValueError):
        plans.Prepaid("Gold")
    with pytest.raises(ValueError):
        plans.Postpaid("Platinum")


def test_postpaid_with_extra(): #same as prepaid but with late fees
    usage = {"call_minutes": 130, "sms_count": 20, "data_mb": 10500}
    post = plans.Postpaid("Basic").charge(usage)
    assert post["base_fee"] == 1000
    assert post["late"] is True
    assert post["extra_data"] == 500
    assert post["total"] == 1105.3



def test_load_customers_and_usage(tmp_path):

    customers = tmp_path / "customers.csv"
    customers.write_text("customer_id,name,plan,region,signup_date\n"
                         "C001,Rahaf,Basic,Cairo,2024-01-01\n")
    usage = tmp_path / "usage.csv"
    usage.write_text("customer_id,date,call_minutes,sms_count,data_mb\n"
                     "C001,2024-05-01,10,5,100\n")

    assert len(data_access.load_customers(str(customers))) == 1
    assert len(data_access.load_usage_records(str(usage))) == 1

    bad = tmp_path / "bad.csv"
    for load in (data_access.load_customers, data_access.load_usage_records):
        # file not found
        with pytest.raises(FileNotFoundError):
            load(str(tmp_path / "Rahaf.csv"))
        # empty file, missing columns
        for text in ("", "a,b,c\n1,2,3\n"):
            bad.write_text(text)
            with pytest.raises(ValueError):
                load(str(bad))


def fake_customer(earliest, signup):
    return {
        "customer_id": 1,
        "plan": "Basic",
        "signup_date": signup,
        "earliest_date": pd.Timestamp(earliest),
        "call_minutes": 130,
        "sms_count": 20,
        "data_mb": 10500,
    }


usage = {"call_minutes": 130, "sms_count": 20, "data_mb": 10500}


def test_earlier_usage_date():  #post
    billing.start = lambda: pd.DataFrame([fake_customer("2026-01-01", "2026-02-01")])
    result = billing.build_invoice(1)
    assert result["total"] == pytest.approx(1105.3)


def test_same_earliest_and_signup_date():  #pre
    billing.start = lambda: pd.DataFrame([fake_customer("2026-02-01", "2026-02-01")])
    result = billing.build_invoice(1)
    assert result["total"] == pytest.approx(1005.3)


def test_later_earliest_date():  #pre
    billing.start = lambda: pd.DataFrame([fake_customer("2026-03-01", "2026-02-01")])
    result = billing.build_invoice(1)
    assert result["total"] == pytest.approx(1005.3)


def test_no_matching_id():
    billing.start = lambda: pd.DataFrame(columns=["customer_id"])
    with pytest.raises(ValueError):
        billing.build_invoice(999)



def fake_customers():
    return pd.DataFrame({
        "customer_id": [1, 2],
        "plan": ["Basic", "Max"],
        "signup_date": ["2026-02-01", "2026-02-01"],
    })


def fake_usage():
    return pd.DataFrame({
        "customer_id": [1, 1, 1, 2],
        "date": pd.to_datetime(["2026-11-05", "2026-11-20", "2026-10-15", "2026-10-01"]),
        "call_minutes": [100, 50, 999, 5],
        "sms_count": [10, 5, 999, 1],
        "data_mb": [500, 250, 999, 10],
    })


def test_sums_usage_of_same_customer_in_month():
    result = data_access.group_monthly_usage(fake_customers(), fake_usage(), "2026-11")
    row = result[result["customer_id"] == 1].iloc[0]
    assert row["call_minutes"] == 150
    assert row["sms_count"] == 15
    assert row["data_mb"] == 750


def test_customer_without_usage_gets_zero():
    result = data_access.group_monthly_usage(fake_customers(), fake_usage(), "2026-11")
    row = result[result["customer_id"] == 2].iloc[0]
    assert row["call_minutes"] == 0
    assert row["sms_count"] == 0
    assert row["data_mb"] == 0




# def fake_negative_usage():
#     return pd.DataFrame({
#         "customer_id": ["C1"],
#         "date": pd.to_datetime(["2026-11-05"]),
#         "call_minutes": [-5],
#         "sms_count": [1],
#         "data_mb": [100],
#     })

# def test_negative_usage_raises_error():
#     with pytest.raises(ValueError):
#         data_access.clean_usage_data(fake_negative_usage())