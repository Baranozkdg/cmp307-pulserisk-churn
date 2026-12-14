# -*- coding: utf-8 -*-
"""Create the synthetic telecom customer dataset used by PulseRisk.

The file is deterministic (seed 307) so the database load and the reported
metrics can be reproduced exactly.
"""
import numpy as np
import pandas as pd

from src.config import RAW_DIR


def generate(n=1800, seed=307):
    rng = np.random.default_rng(seed)
    customer_id = [f"C{i:04d}" for i in range(1, n + 1)]
    tenure_months = rng.integers(1, 61, n)
    contract_type = rng.choice(
        ["month-to-month", "one-year", "two-year"], n, p=[0.55, 0.25, 0.20]
    )

    base_charge = np.where(
        contract_type == "month-to-month", 47.0,
        np.where(contract_type == "one-year", 63.0, 77.0)
    )
    monthly_charge = np.round(
        np.clip(base_charge + rng.normal(0, 13, n) - 0.10 * tenure_months, 19.9, 119.0), 2
    )

    support_calls = rng.poisson(
        0.65 + 0.75 * (contract_type == "month-to-month") + 0.02 * np.maximum(0, 30 - tenure_months)
    )
    data_usage_gb = np.round(
        np.clip(
            rng.normal(23.0 + 4.0 * (contract_type != "month-to-month") - 0.10 * np.maximum(0, 24 - tenure_months), 9.5, n),
            1.0, 85.0,
        ), 1
    )
    payment_delay_days = np.clip(
        rng.poisson(0.9 + 1.1 * (contract_type == "month-to-month"), n), 0, 21
    ).astype(int)
    auto_pay = rng.choice([0, 1], n, p=[0.42, 0.58])

    logit = (
        -0.055 * tenure_months
        + 0.34 * support_calls
        + 0.13 * payment_delay_days
        + 0.016 * monthly_charge
        - 0.018 * data_usage_gb
        - 0.55 * auto_pay
        + 1.12 * (contract_type == "month-to-month")
        + 0.24 * (contract_type == "one-year")
        - 1.05
    )
    churn_probability = 1.0 / (1.0 + np.exp(-logit))
    churn = (rng.random(n) < churn_probability).astype(int)

    return pd.DataFrame({
        "customer_id": customer_id,
        "tenure_months": tenure_months.astype(int),
        "monthly_charge": monthly_charge,
        "support_calls": support_calls.astype(int),
        "data_usage_gb": data_usage_gb,
        "payment_delay_days": payment_delay_days,
        "contract_type": contract_type,
        "auto_pay": auto_pay,
        "churn": churn,
    })


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    df = generate()
    out = RAW_DIR / "customers.csv"
    df.to_csv(out, index=False)
    print(f"wrote {out} rows={len(df)} churn_rate={df['churn'].mean():.3f}")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
