-- ==========================================
-- Table Name: daily
-- Purpose: Stores daily sales summary.
-- Grain: One row represents one calendar day.
-- ==========================================

CREATE OR REPLACE TABLE daily AS

SELECT
    transaction_date,
    SUM(amount) AS total_amount,
    COUNT(*) AS total_transactions

FROM fact

GROUP BY transaction_date

ORDER BY transaction_date;