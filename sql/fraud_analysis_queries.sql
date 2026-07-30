-- ============================================================
-- UPI Digital Payments Fraud & Transaction Analytics
-- SQL Analysis Queries (MySQL syntax)
-- Schema: upi_transactions(txn_id, user_id, timestamp, amount,
--         payee_is_new, device_id, city, merchant_category,
--         app, bank, account_age_days, is_fraud, fraud_type,
--         hour, day_of_week, date)
-- ============================================================

-- 1. Overall fraud rate and transaction volume
SELECT
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_transactions,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount_total,
    ROUND(SUM(amount), 2) AS total_amount
FROM upi_transactions;

-- 2. Fraud rate by hour of day (detects odd-hour risk windows)
SELECT
    hour,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct
FROM upi_transactions
GROUP BY hour
ORDER BY fraud_rate_pct DESC;

-- 3. Fraud rate by merchant category
SELECT
    merchant_category,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct
FROM upi_transactions
GROUP BY merchant_category
ORDER BY fraud_rate_pct DESC;

-- 4. Fraud type breakdown with average amount
SELECT
    fraud_type,
    COUNT(*) AS occurrences,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(SUM(amount), 2) AS total_amount
FROM upi_transactions
WHERE is_fraud = 1
GROUP BY fraud_type
ORDER BY occurrences DESC;

-- 5. High-risk users: users with more than one flagged fraud transaction
SELECT
    user_id,
    COUNT(*) AS fraud_txn_count,
    ROUND(SUM(amount), 2) AS total_fraud_amount,
    GROUP_CONCAT(DISTINCT fraud_type) AS fraud_patterns
FROM upi_transactions
WHERE is_fraud = 1
GROUP BY user_id
HAVING COUNT(*) > 1
ORDER BY fraud_txn_count DESC;

-- 6. Velocity check: users with 3+ transactions within a 10-minute window
--    (self-join to compare consecutive transactions per user)
SELECT
    a.user_id,
    a.txn_id AS txn_1,
    b.txn_id AS txn_2,
    a.timestamp AS time_1,
    b.timestamp AS time_2,
    TIMESTAMPDIFF(MINUTE, a.timestamp, b.timestamp) AS gap_minutes
FROM upi_transactions a
JOIN upi_transactions b
    ON a.user_id = b.user_id
   AND b.timestamp > a.timestamp
   AND TIMESTAMPDIFF(MINUTE, a.timestamp, b.timestamp) <= 10
ORDER BY a.user_id, a.timestamp;

-- 7. New device + new payee combination risk (account takeover signal)
SELECT
    t.user_id,
    t.txn_id,
    t.device_id,
    u.primary_device,
    t.payee_is_new,
    t.amount,
    t.is_fraud
FROM upi_transactions t
JOIN users u ON t.user_id = u.user_id
WHERE t.device_id != u.primary_device
  AND t.payee_is_new = TRUE;

-- 8. City-level fraud exposure (helps prioritise regional monitoring)
SELECT
    city,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM upi_transactions
GROUP BY city
ORDER BY fraud_amount DESC;

-- 9. Amount-band risk profile (does fraud cluster at certain ticket sizes?)
SELECT
    CASE
        WHEN amount < 500 THEN '0-500'
        WHEN amount < 2000 THEN '500-2000'
        WHEN amount < 5000 THEN '2000-5000'
        WHEN amount < 15000 THEN '5000-15000'
        ELSE '15000+'
    END AS amount_band,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct
FROM upi_transactions
GROUP BY amount_band
ORDER BY MIN(amount);

-- 10. New accounts (<60 days) transacting above their typical peer average
SELECT
    t.user_id,
    t.account_age_days,
    t.amount,
    t.is_fraud
FROM upi_transactions t
WHERE t.account_age_days < 60
  AND t.amount > (SELECT AVG(amount) * 3 FROM upi_transactions)
ORDER BY t.amount DESC;

-- 11. Daily transaction and fraud trend (for a time-series chart)
SELECT
    date,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(amount), 2) AS total_amount
FROM upi_transactions
GROUP BY date
ORDER BY date;

-- 12. App-wise fraud exposure (which UPI apps see more flagged activity)
SELECT
    app,
    COUNT(*) AS total_txns,
    SUM(is_fraud) AS fraud_txns,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct
FROM upi_transactions
GROUP BY app
ORDER BY fraud_rate_pct DESC;
