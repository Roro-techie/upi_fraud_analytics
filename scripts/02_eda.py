"""
Exploratory Data Analysis on UPI transactions dataset.
Produces summary stats + 4 key visualizations for the portfolio.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 110

df = pd.read_csv("data/upi_transactions.csv", parse_dates=["timestamp"])

print("Dataset shape:", df.shape)
print("\nFraud rate: {:.2f}%".format(df["is_fraud"].mean() * 100))
print("\nMissing values:\n", df.isnull().sum())
print("\nAmount summary:\n", df["amount"].describe())

# --- Chart 1: Fraud rate by hour of day ---
hourly = df.groupby("hour")["is_fraud"].agg(["count", "sum"])
hourly["rate"] = hourly["sum"] / hourly["count"] * 100

fig, ax = plt.subplots(figsize=(9, 4.5))
bars = ax.bar(hourly.index, hourly["rate"], color="#c94c4c")
ax.set_title("Fraud Rate by Hour of Day", fontsize=13, fontweight="bold")
ax.set_xlabel("Hour (24h)")
ax.set_ylabel("Fraud rate (%)")
ax.set_xticks(range(0, 24))
plt.tight_layout()
plt.savefig("visuals/fraud_rate_by_hour.png")
plt.close()

# --- Chart 2: Transaction amount distribution, fraud vs legit ---
fig, ax = plt.subplots(figsize=(9, 4.5))
sns.kdeplot(df[df.is_fraud == 0]["amount"].clip(upper=20000), label="Legitimate", fill=True, ax=ax)
sns.kdeplot(df[df.is_fraud == 1]["amount"].clip(upper=20000), label="Fraud", fill=True, ax=ax)
ax.set_title("Transaction Amount Distribution: Fraud vs Legitimate", fontsize=13, fontweight="bold")
ax.set_xlabel("Amount (INR, clipped at 20,000)")
ax.legend()
plt.tight_layout()
plt.savefig("visuals/amount_distribution.png")
plt.close()

# --- Chart 3: Fraud type breakdown ---
fraud_types = df[df.is_fraud == 1]["fraud_type"].value_counts()
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(fraud_types.index[::-1], fraud_types.values[::-1], color="#4c72b0")
ax.set_title("Fraud Transactions by Pattern Type", fontsize=13, fontweight="bold")
ax.set_xlabel("Number of transactions")
plt.tight_layout()
plt.savefig("visuals/fraud_type_breakdown.png")
plt.close()

# --- Chart 4: Fraud rate by merchant category ---
cat = df.groupby("merchant_category")["is_fraud"].mean().sort_values(ascending=False) * 100
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.bar(cat.index, cat.values, color="#55a868")
ax.set_title("Fraud Rate by Merchant Category", fontsize=13, fontweight="bold")
ax.set_ylabel("Fraud rate (%)")
plt.xticks(rotation=40, ha="right")
plt.tight_layout()
plt.savefig("visuals/fraud_by_category.png")
plt.close()

print("\nSaved 4 charts to visuals/")
