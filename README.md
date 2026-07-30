# UPI Digital Payments — Fraud & Transaction Analytics

End-to-end analytics project on a synthetic UPI (Unified Payments Interface) transaction
dataset: SQL-based fraud pattern analysis, exploratory data analysis, and a machine
learning fraud detection model.

## Why this project
India's UPI processes billions of transactions a month, and fraud detection is a core
analytics problem for every bank, fintech, and payments platform in the ecosystem. This
project simulates that problem end-to-end — from raw transaction data to a working
fraud classifier — using patterns drawn from real-world UPI fraud typologies (odd-hour
transfers, account takeover signals, transaction velocity abuse, and value spikes).

## Dataset
- **20,362 synthetic transactions** across 800 users, generated with realistic spending
  profiles, device/app/bank distributions, and time-of-day patterns
- Fraud (**3.82%** of transactions) is not randomly labelled — it's injected using five
  known fraud typologies so the analysis and model reflect genuine underlying signal:
  - Odd-hour transactions to new payees from new devices
  - Sudden high-value spikes relative to a user's normal spend
  - Velocity bursts (multiple rapid transactions in a short window)
  - Device + location mismatch (account takeover signal)
  - New accounts (<60 days) making abnormally high-value transfers
- `data/upi_transactions.csv` — transaction-level data
- `data/users.csv` — user profile / behavioural baseline data

## Tech stack
`Python (Pandas, NumPy)` · `SQL (MySQL syntax)` · `Matplotlib / Seaborn` · `Scikit-learn`

## Project structure
```
upi_fraud_project/
├── data/
│   ├── upi_transactions.csv
│   └── users.csv
├── sql/
│   └── fraud_analysis_queries.sql      # 12 analysis queries
├── scripts/
│   ├── 01_generate_data.py             # synthetic data generation
│   ├── 02_eda.py                       # EDA + 4 visualizations
│   └── 03_fraud_detection_model.py     # feature engineering + Random Forest
├── visuals/                            # exported charts (PNG)
└── README.md
```

## Key findings

**1. Fraud clusters heavily in the 12am–5am window**
Transactions between midnight and 4am show a fraud rate roughly 2x the daily average —
consistent with real-world patterns where fraudulent transfers are timed to avoid
detection while account holders are asleep.
`visuals/fraud_rate_by_hour.png`

**2. Fraud transactions skew toward higher amounts**
Legitimate transactions cluster below ₹1,000; fraudulent ones show a fatter tail,
especially in the "amount spike" and "new account, high value" categories.
`visuals/amount_distribution.png`

**3. Velocity bursts are the most common fraud pattern**
389 of 778 fraud transactions (50%) were part of rapid-fire transaction bursts —
multiple transfers within minutes of each other, a classic sign of a compromised
account being drained quickly.
`visuals/fraud_type_breakdown.png`

**4. P2P transfers carry the highest fraud exposure by category**
Peer-to-peer transfers show a materially higher fraud rate than bill payments or
recharges, reinforcing why UPI fraud controls focus heavily on P2P flows.
`visuals/fraud_by_category.png`

## Fraud detection model
A Random Forest classifier was trained on engineered features (transaction velocity,
amount vs. user's historical average, odd-hour flag, new-payee flag, account age,
categorical encodings for app/bank/city/merchant category).

Because fraud is rare (~4% of transactions), the model was evaluated on
**precision, recall, and ROC-AUC** rather than raw accuracy, which would be
misleadingly high on imbalanced data.

| Metric | Legitimate | Fraud |
|---|---|---|
| Precision | 1.00 | 0.75 |
| Recall | 0.99 | 0.91 |
| F1-score | 0.99 | 0.82 |

**ROC-AUC: 0.997**

The model catches **91% of fraud transactions** in the test set while keeping false
positives low enough to be operationally usable — 177 of 195 actual fraud cases
correctly flagged, against 59 false alarms out of ~4,900 legitimate transactions.

`visuals/feature_importance.png` shows transaction velocity (minutes since last
transaction) and amount-relative-to-user-average as the strongest predictors —
consistent with the injected fraud typologies and with how real fraud detection
systems weight behavioural deviation over any single transaction attribute.

## SQL analysis
`sql/fraud_analysis_queries.sql` contains 12 queries covering: overall fraud rate,
hourly/category/city fraud breakdowns, high-risk user identification, a velocity
self-join to catch rapid transaction bursts, device/payee mismatch detection, and
amount-band risk profiling. All queries were validated against the generated dataset.

## How to run
```bash
pip install pandas numpy scikit-learn matplotlib seaborn faker
python scripts/01_generate_data.py      # generates data/*.csv
python scripts/02_eda.py                # generates EDA charts
python scripts/03_fraud_detection_model.py   # trains model, generates ROC/feature charts
```
For the SQL queries, load `data/upi_transactions.csv` and `data/users.csv` into a MySQL
database and run `sql/fraud_analysis_queries.sql`.

## Notes on the data
This dataset is synthetically generated (not real UPI transaction data, which is not
publicly available for privacy/regulatory reasons) but designed to mirror realistic
transaction volumes, spending distributions, and — most importantly — genuine fraud
typologies rather than arbitrary random labels, so the analysis and model results
reflect real analytical patterns rather than noise.
