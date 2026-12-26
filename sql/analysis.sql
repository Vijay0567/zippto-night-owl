-- Zippto Night Owl: SQLite query pack
-- Load outputs/cleaned_delivered_orders.csv as cleaned_delivered_orders.
-- Load data/stores.csv as stores and data/experiment_assignment.csv as experiment_assignment.
-- Columns created by src/analysis.py: created_ist, night, since_launch, gmv, discount,
-- delivery_fee, refund_gmv, net_gmv, rider_cost, packaging_cost, net_revenue, variable_contribution.

-- Q1. Cleaned delivered orders across all 16 weeks.
SELECT COUNT(*) AS cleaned_delivered_orders
FROM cleaned_delivered_orders;

-- Q2. Net GMV by city since launch, ranked.
SELECT city, ROUND(SUM(net_gmv), 2) AS net_gmv_inr
FROM cleaned_delivered_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv_inr DESC;

-- Q3. Night share of delivered orders since launch.
SELECT ROUND(100.0 * SUM(CASE WHEN night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_order_share_pct
FROM cleaned_delivered_orders
WHERE since_launch = 1;

-- Q4. AOV by night/day. AOV uses original delivered-order GMV, not net GMV.
SELECT CASE WHEN night = 1 THEN 'Night' ELSE 'Day' END AS period,
       ROUND(AVG(gmv), 2) AS average_order_value_inr
FROM cleaned_delivered_orders
WHERE since_launch = 1
GROUP BY night;

-- Q5. On-time delivery percentage by night/day.
SELECT CASE WHEN night = 1 THEN 'Night' ELSE 'Day' END AS period,
       ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM cleaned_delivered_orders
WHERE since_launch = 1
GROUP BY night;

-- Q6. Contribution margin per order. Fixed night-store cost includes every night-enabled
-- store for every calendar night from launch through the last date in the delivered data,
-- including store-nights with zero orders. Refund GMV is already reflected in net_revenue.
WITH period AS (
  SELECT *, date(created_ist) AS order_date
  FROM cleaned_delivered_orders
  WHERE since_launch = 1
), night_days AS (
  SELECT CAST(julianday(MAX(date(created_ist))) - julianday(MIN(date(created_ist))) AS INTEGER) + 1 AS n
  FROM period
), fixed_cost AS (
  SELECT (SELECT COUNT(*) FROM stores WHERE lower(CAST(night_enabled AS TEXT)) IN ('true','1'))
         * 2300.0 * (SELECT n FROM night_days) AS total_night_store_cost
)
SELECT CASE WHEN p.night = 1 THEN 'Night' ELSE 'Day' END AS period,
       ROUND((SUM(p.variable_contribution) -
         CASE WHEN p.night = 1 THEN (SELECT total_night_store_cost FROM fixed_cost) ELSE 0 END)
         / COUNT(*), 2) AS contribution_margin_per_order_inr
FROM period p
GROUP BY p.night;

-- Q7. City with the most negative contribution margin per night order.
-- Allocate each city's fixed cost using its night-enabled store count, for all launch-period nights.
WITH n_days AS (
  SELECT CAST(julianday(MAX(date(created_ist))) - julianday(MIN(date(created_ist))) AS INTEGER) + 1 AS n
  FROM cleaned_delivered_orders WHERE since_launch = 1
), enabled AS (
  SELECT city, COUNT(*) AS enabled_stores
  FROM stores
  WHERE lower(CAST(night_enabled AS TEXT)) IN ('true','1')
  GROUP BY city
), city_night AS (
  SELECT city, COUNT(*) AS night_orders, SUM(variable_contribution) AS variable_contribution
  FROM cleaned_delivered_orders
  WHERE since_launch = 1 AND night = 1
  GROUP BY city
)
SELECT c.city,
       ROUND((c.variable_contribution - COALESCE(e.enabled_stores, 0) * 2300.0 * n.n) / c.night_orders, 2)
         AS contribution_margin_per_night_order_inr
FROM city_night c
LEFT JOIN enabled e USING (city)
CROSS JOIN n_days n
ORDER BY contribution_margin_per_night_order_inr ASC;

-- Q8. Night repeat rate among customers with at least one night order.
WITH customer_nights AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM cleaned_delivered_orders
  WHERE since_launch = 1 AND night = 1
  GROUP BY customer_id
)
SELECT ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM customer_nights;

-- Q9. Refunded GMV as a percentage of GMV, by night/day.
SELECT CASE WHEN night = 1 THEN 'Night' ELSE 'Day' END AS period,
       ROUND(100.0 * -SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
FROM cleaned_delivered_orders
WHERE since_launch = 1
GROUP BY night;

-- Q10. Duplicate order rows removed (raw file before deduplication).
-- SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders;

-- Q11. Raw rows with UTC-stamped timestamps (trailing Z).
-- SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12. Night orders per assigned user by experiment group.
WITH night_counts AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM cleaned_delivered_orders
  WHERE since_launch = 1 AND night = 1
  GROUP BY customer_id
)
SELECT a.experiment_group,
       COUNT(DISTINCT a.customer_id) AS assigned_users,
       SUM(COALESCE(n.night_orders, 0)) AS night_orders,
       1.0 * SUM(COALESCE(n.night_orders, 0)) / COUNT(DISTINCT a.customer_id) AS orders_per_assigned_user
FROM experiment_assignment a
LEFT JOIN night_counts n USING (customer_id)
GROUP BY a.experiment_group;

-- Compute lift from the two rows above:
-- 100 * (free_delivery_orders_per_assigned_user / control_orders_per_assigned_user - 1)
