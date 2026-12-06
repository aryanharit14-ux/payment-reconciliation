WITH expected AS (
    SELECT * FROM expected_transactions WHERE batch_id = :batch_id
), actual AS (
    SELECT * FROM settlement_lines WHERE batch_id = :batch_id
), compared AS (
    SELECT transaction_ref, coalesce(e.booking_id, a.booking_id) AS booking_id,
           e.booking_id AS expected_booking_id, a.booking_id AS actual_booking_id,
           e.amount_paise AS expected_amount_paise, a.amount_paise AS actual_amount_paise,
           e.fee_paise AS expected_fee_paise, a.fee_paise AS actual_fee_paise,
           coalesce(e.amount_paise::numeric - e.fee_paise, 0) AS expected_net_paise,
           coalesce(a.amount_paise::numeric - a.fee_paise, 0) AS actual_net_paise,
           CASE WHEN a.transaction_ref IS NULL THEN 'missing_settlement'
                WHEN e.transaction_ref IS NULL THEN 'unexpected_settlement'
                WHEN e.booking_id <> a.booking_id THEN 'booking_mismatch'
                WHEN e.amount_paise <> a.amount_paise THEN 'amount_mismatch'
                WHEN e.fee_paise <> a.fee_paise THEN 'fee_mismatch'
                ELSE 'matched' END AS reason
    FROM expected e FULL OUTER JOIN actual a USING (transaction_ref)
)
SELECT *, actual_net_paise - expected_net_paise AS difference_paise
FROM compared ORDER BY transaction_ref
