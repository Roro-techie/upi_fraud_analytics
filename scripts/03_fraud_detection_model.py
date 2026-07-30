"""
Fraud detection classifier for UPI transactions.
Uses feature engineering + Random Forest, evaluated with metrics
appropriate for imbalanced fraud data (precision, recall, F1, ROC-AUC)
rather than plain accuracy.
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (classification_report, confusion_matrix,
                              roc_auc_score, roc_curve, precision_recall_curve)

df = pd.read_csv("data/upi_transactions.csv", parse_dates=["timestamp"])

# --- Feature engineering ---
df["is_odd_hour"] = df["hour"].isin([0, 1, 2, 3, 4]).astype(int)
df["payee_is_new"] = df["payee_is_new"].astype(int)
df["log_amount"] = np.log1p(df["amount"])

# user-level rolling behaviour features
df = df.sort_values(["user_id", "timestamp"])
df["prev_txn_time"] = df.groupby("user_id")["timestamp"].shift(1)
df["mins_since_last_txn"] = (df["timestamp"] - df["prev_txn_time"]).dt.total_seconds() / 60
df["mins_since_last_txn"] = df["mins_since_last_txn"].fillna(df["mins_since_last_txn"].median())
df["is_rapid_txn"] = (df["mins_since_last_txn"] < 10).astype(int)

user_avg = df.groupby("user_id")["amount"].transform("mean")
df["amount_vs_user_avg"] = df["amount"] / user_avg

cat_cols = ["merchant_category", "app", "bank", "city"]
for c in cat_cols:
    df[c + "_enc"] = LabelEncoder().fit_transform(df[c])

features = [
    "amount", "log_amount", "payee_is_new", "is_odd_hour",
    "mins_since_last_txn", "is_rapid_txn", "amount_vs_user_avg",
    "account_age_days", "merchant_category_enc", "app_enc", "bank_enc", "city_enc",
]
X = df[features]
y = df["is_fraud"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

model = RandomForestClassifier(
    n_estimators=300, max_depth=10, min_samples_leaf=5,
    class_weight="balanced", random_state=42, n_jobs=-1
)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

print("=== Classification Report ===")
print(classification_report(y_test, y_pred, target_names=["Legitimate", "Fraud"]))
print(f"ROC-AUC: {roc_auc_score(y_test, y_proba):.4f}")

cm = confusion_matrix(y_test, y_pred)
print("\nConfusion Matrix:")
print(cm)

# --- Feature importance chart ---
importances = pd.Series(model.feature_importances_, index=features).sort_values()
fig, ax = plt.subplots(figsize=(8, 5))
importances.plot(kind="barh", ax=ax, color="#4c72b0")
ax.set_title("Feature Importance — Fraud Detection Model", fontsize=13, fontweight="bold")
ax.set_xlabel("Importance")
plt.tight_layout()
plt.savefig("visuals/feature_importance.png")
plt.close()

# --- ROC curve ---
fpr, tpr, _ = roc_curve(y_test, y_proba)
fig, ax = plt.subplots(figsize=(6, 5))
ax.plot(fpr, tpr, color="#c94c4c", label=f"ROC-AUC = {roc_auc_score(y_test, y_proba):.3f}")
ax.plot([0, 1], [0, 1], linestyle="--", color="grey")
ax.set_title("ROC Curve — Fraud Detection Model", fontsize=13, fontweight="bold")
ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")
ax.legend()
plt.tight_layout()
plt.savefig("visuals/roc_curve.png")
plt.close()

print("\nSaved feature_importance.png and roc_curve.png to visuals/")
