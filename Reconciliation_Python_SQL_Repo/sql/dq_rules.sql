-- =========================================================================
-- DATA QUALITY VALIDATION QUERIES (SILVER TIER)
-- These queries are executed via AWS Athena or similar SQL engines 
-- before the Pandas reconciliation process runs.
-- =========================================================================

-- 1. Completeness Check
-- Ensures no critical fields are null. Should return 0 rows.
SELECT COUNT(*) AS null_records 
FROM silver_settlement 
WHERE transaction_id IS NULL OR amount IS NULL;

-- 2. Uniqueness Check
-- Identifies duplicate transactions. Should return 0 rows.
SELECT transaction_id, COUNT(*) AS duplicate_count
FROM silver_settlement 
GROUP BY transaction_id 
HAVING COUNT(*) > 1;

-- 3. Batch Balance Parity Check
-- Sums up total amounts grouped by day to ensure macroscopic balancing 
-- between systems before itemized reconciliation.
SELECT 
    DATE(posting_date) AS exec_date,
    SUM(amount) AS total_settlement_volume
FROM silver_settlement
GROUP BY DATE(posting_date)
ORDER BY exec_date DESC;
