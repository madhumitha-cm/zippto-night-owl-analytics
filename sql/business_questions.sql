-- Q1: Total cleaned delivered orders
SELECT COUNT(*) AS delivered_orders
FROM orders;

-- Q2: Net GMV by city, ranked
SELECT city,
       ROUND(SUM(net_gmv), 2) AS net_gmv,
       RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM orders
WHERE since_launch = TRUE
GROUP BY city
ORDER BY city_rank;

-- Q3: Percentage of night orders
SELECT ROUND(
    100.0 * COUNT(CASE WHEN hour_band = 'Night' THEN 1 END)
    / COUNT(*), 2
) AS night_order_percentage
FROM orders
WHERE since_launch = TRUE;

-- Q4: Average order value
SELECT hour_band,
       ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- Q5: On-time delivery percentage
SELECT hour_band,
       ROUND(
           100.0 * COUNT(CASE WHEN on_time = TRUE THEN 1 END)
           / COUNT(*), 2
       ) AS on_time_percentage
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- Q6: Contribution margin per order
SELECT hour_band,
       ROUND(SUM(total_margin) / SUM(total_orders), 2)
       AS margin_per_order
FROM economics
GROUP BY hour_band;

-- Q7: Worst performing night city
SELECT city,
       ROUND(margin_per_order, 2) AS margin_per_order
FROM economics
WHERE hour_band = 'Night'
ORDER BY margin_per_order
LIMIT 1;

-- Q8: Night repeat rate
WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = TRUE
      AND hour_band = 'Night'
    GROUP BY customer_id
)
SELECT ROUND(
    100.0 * COUNT(CASE WHEN night_orders >= 2 THEN 1 END)
    / COUNT(*), 2
) AS night_repeat_rate
FROM customer_orders;

-- Q9: Refund rate
SELECT hour_band,
       ROUND(
           100.0 * SUM(refund_amount) / SUM(gmv), 2
       ) AS refund_rate
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- Q10: Total duplicate rows removed
SELECT COUNT(*) - COUNT(DISTINCT order_id)
       AS duplicate_rows
FROM raw_orders;

-- Q11: Raw UTC timestamp rows
SELECT COUNT(*) AS utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z';

-- Q12: Night orders per assigned user and lift
WITH group_metrics AS (
    SELECT a.experiment_group,
           COUNT(DISTINCT a.customer_id) AS assigned_users,
           COUNT(o.order_id) AS night_orders,
           1.0 * COUNT(o.order_id)
           / COUNT(DISTINCT a.customer_id) AS orders_per_user
    FROM assignments a
    LEFT JOIN orders o
        ON a.customer_id = o.customer_id
        AND o.since_launch = TRUE
        AND o.hour_band = 'Night'
    GROUP BY a.experiment_group
)
SELECT experiment_group,
       assigned_users,
       night_orders,
       ROUND(orders_per_user, 4) AS orders_per_user,
       CASE WHEN experiment_group = 'free_delivery'
       THEN ROUND(
           100.0 * (
               orders_per_user /
               (SELECT orders_per_user
                FROM group_metrics
                WHERE experiment_group = 'control') - 1
           ), 2
       )
       ELSE NULL END AS lift_percentage
FROM group_metrics;