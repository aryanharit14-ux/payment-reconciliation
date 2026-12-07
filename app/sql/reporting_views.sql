CREATE SCHEMA reporting;

CREATE VIEW reporting.latest_payouts AS
SELECT DISTINCT ON (batch_id) batch_id, run_id, completed_at,
       expected_net_paise, actual_net_paise, difference_paise, row_count, exception_count
FROM reconciliation_runs
ORDER BY batch_id, completed_at DESC, run_id DESC;

CREATE VIEW reporting.open_exceptions AS
SELECT p.batch_id, p.run_id, r.transaction_ref, r.reason,
       r.evidence ->> 'booking_id' AS booking_id,
       (r.evidence ->> 'expected_fee_paise')::bigint AS expected_fee_paise,
       (r.evidence ->> 'actual_fee_paise')::bigint AS actual_fee_paise,
       (r.evidence ->> 'difference_paise')::numeric AS difference_paise
FROM reporting.latest_payouts p JOIN reconciliation_results r USING (run_id)
WHERE r.reason <> 'matched';
