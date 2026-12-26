# Zippto Night Owl — Answers and Queries

**Analysis window:** 28 Sep 2026 00:00 IST to 22 Nov 2026 23:59:32 IST (56 calendar nights).  
**Base population:** cleaned, non-test, delivered orders. Refunds are separate negative rows linked to the original delivered order.

| Q | Answer | Query / calculation |
|---|---|---|
| 1 | **316,981 delivered orders** | `SELECT COUNT(*) FROM cleaned_delivered_orders;` |
| 2 | **Bengaluru ₹95,34,485.35; Mumbai ₹86,51,365.70; Hyderabad ₹51,09,788.25; Gurugram ₹50,62,052.38** | `SELECT city, SUM(net_gmv) AS net_gmv FROM cleaned_delivered_orders WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;` |
| 3 | **16.91%** (8,769 / 51,866) | `SELECT 100.0*SUM(CASE WHEN night=1 THEN 1 ELSE 0 END)/COUNT(*) FROM cleaned_delivered_orders WHERE since_launch=1;` |
| 4 | **Night ₹474.36; Day ₹575.10** | `SELECT night, AVG(gmv) FROM cleaned_delivered_orders WHERE since_launch=1 GROUP BY night;` |
| 5 | **Night 79.67%; Day 67.00%** | `SELECT night, 100.0*AVG(CASE WHEN delivered_minutes<=promised_minutes THEN 1.0 ELSE 0.0 END) FROM cleaned_delivered_orders WHERE since_launch=1 GROUP BY night;` |
| 6 | **Night −₹189.05/order; Day ₹94.65/order** | `SELECT night, (SUM(variable_contribution)-CASE WHEN night=1 THEN 2,060,800 ELSE 0 END)/COUNT(*) FROM cleaned_delivered_orders WHERE since_launch=1 GROUP BY night;` |
| 7 | **Hyderabad, −₹284.06 per night order** | `GROUP BY city; (SUM(variable_contribution) − enabled_stores_in_city × ₹2,300 × 56 nights) / night_orders; ORDER BY result ASC LIMIT 1;` |
| 8 | **39.27%** (2,237 / 5,697 customers) | `WITH c AS (SELECT customer_id, COUNT(*) n FROM cleaned_delivered_orders WHERE since_launch=1 AND night=1 GROUP BY customer_id) SELECT 100.0*SUM(CASE WHEN n>=2 THEN 1 ELSE 0 END)/COUNT(*) FROM c;` |
| 9 | **Night 2.61%; Day 1.93%** | `SELECT night, 100.0*(-SUM(refund_gmv))/SUM(gmv) FROM cleaned_delivered_orders WHERE since_launch=1 GROUP BY night;` |
| 10 | **3,702 duplicate order rows removed** | `SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM raw_orders;` |
| 11 | **102,224 raw rows stamped UTC** | `SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';` |
| 12 | **Free delivery 0.2222; Control 0.1952 night orders per assigned user; lift +13.81%** | `night_orders_per_assigned_user = SUM(customer_night_orders)/COUNT(DISTINCT assigned customer_id)` by experiment group; `100×(free_delivery/control−1)`. |

## Definitions and assumptions

- `night=1` when the IST hour is 0, 1, 2 or 3. All other hours are day.
- `since_launch=1` when `created_ist >= 2026-09-28 00:00:00`.
- A trailing `Z` means UTC and is shifted by +05:30. Naive timestamps are treated as IST.
- Deduplication uses `order_id`; the `app` row is preferred when both `app` and `legacy_pos` exist. This avoids treating the same event's UTC and IST representation as two orders.
- City is normalized using trimmed aliases and the canonical store dimension.
- Refund amounts are negative. They are linked by removing the `-R` suffix and reduce net GMV. For contribution, refund GMV reverses the 22% goods-margin component; the recorded delivery fee remains as provided because refund rows contain no delivery-fee reversal.
- The launch window covers 56 calendar nights (28 Sep through 22 Nov inclusive). There are 16 night-enabled stores (4 per city), so fixed night-store cost is `16 × ₹2,300 × 56 = ₹20,60,800`. This includes all store-nights, including those with no orders.
- The city night contribution calculation allocates ₹5,15,200 fixed cost to each city (4 stores × ₹2,300 × 56 nights).
- Experiment denominator is every uniquely assigned user in `experiment_assignment.csv`, including assigned users with zero night orders.
