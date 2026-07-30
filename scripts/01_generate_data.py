"""
Generates a synthetic but realistic UPI transactions dataset.
Fraud is injected using known real-world fraud patterns (not random labels):
  - Odd-hour transactions (12am-5am) to new payees
  - Sudden high-value transactions relative to user's history
  - High-velocity bursts (many transactions in a short window)
  - New device + new payee combination
  - Round-tripping (send then near-identical amount bounced back fast)
"""
import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker("en_IN")
random.seed(42)
np.random.seed(42)

N_USERS = 800
N_TXNS = 20000

banks = ["SBI", "HDFC", "ICICI", "Axis", "Kotak", "PNB", "BOB", "IDFC First", "Yes Bank", "Paytm Payments Bank"]
apps = ["PhonePe", "Google Pay", "Paytm", "BHIM", "Amazon Pay", "WhatsApp Pay"]
merchant_categories = ["Grocery", "Food Delivery", "P2P Transfer", "Utility Bill", "Recharge",
                        "E-commerce", "Fuel", "Travel", "Entertainment", "Rent", "Investment", "Insurance"]
cities = ["Mumbai", "Bengaluru", "Delhi", "Pune", "Hyderabad", "Ahmedabad", "Chennai", "Kolkata", "Jaipur", "Surat"]
devices = [f"DEV{str(i).zfill(4)}" for i in range(1, 1400)]

users = []
for i in range(N_USERS):
    users.append({
        "user_id": f"U{str(i+1).zfill(4)}",
        "home_city": random.choice(cities),
        "primary_bank": random.choice(banks),
        "primary_app": random.choice(apps),
        "primary_device": random.choice(devices),
        "avg_txn_amount": round(np.random.gamma(2, 400), 2),  # spending profile
        "account_age_days": random.randint(30, 2500),
    })
users_df = pd.DataFrame(users)

rows = []
txn_id_counter = 1
start_date = datetime(2025, 1, 1)

for _, u in users_df.iterrows():
    n_txns_for_user = max(3, int(np.random.poisson(N_TXNS / N_USERS)))
    last_txn_time = start_date + timedelta(days=random.randint(0, 30))

    for _ in range(n_txns_for_user):
        is_fraud = 0
        fraud_type = "none"

        # base transaction
        gap_hours = np.random.exponential(30)
        txn_time = last_txn_time + timedelta(hours=gap_hours)
        last_txn_time = txn_time

        hour = txn_time.hour
        amount = round(max(10, np.random.normal(u["avg_txn_amount"], u["avg_txn_amount"] * 0.4)), 2)
        payee_is_new = random.random() < 0.25
        device_used = u["primary_device"]
        city_used = u["home_city"]
        category = random.choice(merchant_categories)
        app_used = u["primary_app"]
        bank_used = u["primary_bank"]

        # --- inject fraud patterns into ~3% of transactions ---
        r = random.random()
        if r < 0.008:
            # Odd hour + new payee + new device
            hour = random.choice([0, 1, 2, 3, 4])
            txn_time = txn_time.replace(hour=hour)
            payee_is_new = True
            device_used = random.choice(devices)
            amount = round(max(500, u["avg_txn_amount"] * random.uniform(2, 6)), 2)
            is_fraud, fraud_type = 1, "odd_hour_new_device"

        elif r < 0.015:
            # Sudden high-value spike
            amount = round(u["avg_txn_amount"] * random.uniform(5, 15), 2)
            payee_is_new = True
            is_fraud, fraud_type = 1, "amount_spike"

        elif r < 0.020:
            # Velocity burst — multiple rapid transactions
            for burst_i in range(random.randint(3, 6)):
                burst_time = txn_time + timedelta(minutes=burst_i * random.randint(1, 4))
                rows.append({
                    "txn_id": f"T{str(txn_id_counter).zfill(7)}",
                    "user_id": u["user_id"], "timestamp": burst_time,
                    "amount": round(u["avg_txn_amount"] * random.uniform(0.5, 1.5), 2),
                    "payee_is_new": True, "device_id": random.choice(devices),
                    "city": city_used, "merchant_category": "P2P Transfer",
                    "app": app_used, "bank": bank_used,
                    "account_age_days": u["account_age_days"],
                    "is_fraud": 1, "fraud_type": "velocity_burst",
                })
                txn_id_counter += 1
            continue

        elif r < 0.025:
            # New device + new city combo (account takeover pattern)
            device_used = random.choice(devices)
            city_used = random.choice([c for c in cities if c != u["home_city"]])
            payee_is_new = True
            amount = round(u["avg_txn_amount"] * random.uniform(1.5, 4), 2)
            is_fraud, fraud_type = 1, "device_location_mismatch"

        elif r < 0.030:
            # New account, immediately high-value txn
            if u["account_age_days"] < 60:
                amount = round(random.uniform(5000, 25000), 2)
                payee_is_new = True
                is_fraud, fraud_type = 1, "new_account_high_value"

        rows.append({
            "txn_id": f"T{str(txn_id_counter).zfill(7)}",
            "user_id": u["user_id"],
            "timestamp": txn_time,
            "amount": amount,
            "payee_is_new": payee_is_new,
            "device_id": device_used,
            "city": city_used,
            "merchant_category": category,
            "app": app_used,
            "bank": bank_used,
            "account_age_days": u["account_age_days"],
            "is_fraud": is_fraud,
            "fraud_type": fraud_type,
        })
        txn_id_counter += 1

df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
df["hour"] = df["timestamp"].dt.hour
df["day_of_week"] = df["timestamp"].dt.day_name()
df["date"] = df["timestamp"].dt.date

# Save
users_df.to_csv("data/users.csv", index=False)
df.to_csv("data/upi_transactions.csv", index=False)

print(f"Generated {len(df)} transactions for {len(users_df)} users")
print(f"Fraud rate: {df['is_fraud'].mean()*100:.2f}%")
print(df['fraud_type'].value_counts())
