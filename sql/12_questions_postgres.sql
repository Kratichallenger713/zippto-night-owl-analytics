-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders_16w
FROM orders
WHERE status = 'delivered';

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    city,
    COUNT(*) AS orders,
    ROUND(SUM(gmv)::numeric, 2) AS gross_gmv,
    ROUND(SUM(refunded_amount)::numeric, 2) AS refunded_gmv,
    ROUND(SUM(net_gmv)::numeric, 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night orders (%).
SELECT
    SUM(is_night) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND((100.0 * SUM(is_night) / COUNT(*))::numeric, 2) AS night_order_share_pct
FROM orders
WHERE since_launch = 1;

-- Q4: Average order value (GMV) of night and day orders since launch.
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS time_window,
    COUNT(*) AS orders,
    ROUND(AVG(gmv)::numeric, 2) AS aov_gmv
FROM orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5: On-time % (delivered within promised minutes) for night and day orders since launch.
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS time_window,
    COUNT(*) AS orders,
    SUM(on_time) AS on_time_orders,
    ROUND((100.0 * AVG(on_time))::numeric, 2) AS on_time_pct
FROM orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6: Contribution margin per order for night and day orders since launch
-- (includes all 896 night-enabled store-nights, even zero-order store-nights).
WITH order_totals AS (
    SELECT
        is_night,
        COUNT(*) AS orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM orders
    WHERE since_launch = 1
    GROUP BY is_night
),
store_costs AS (
    SELECT 1 AS is_night, SUM(night_store_cost) AS total_night_store_cost
    FROM night_store_nights
)
SELECT
    CASE WHEN o.is_night = 1 THEN 'Night' ELSE 'Day' END AS time_window,
    o.orders,
    ROUND((o.total_net_revenue / o.orders)::numeric, 2) AS net_rev_per_order,
    ROUND((o.total_rider_cost / o.orders)::numeric, 2) AS rider_cost_per_order,
    ROUND((o.total_packaging_cost / o.orders)::numeric, 2) AS packaging_per_order,
    ROUND((COALESCE(s.total_night_store_cost, 0) / o.orders)::numeric, 2) AS night_store_cost_per_order,
    ROUND(((o.total_net_revenue - o.total_rider_cost - o.total_packaging_cost - COALESCE(s.total_night_store_cost, 0)) / o.orders)::numeric, 2) AS contribution_margin_per_order
FROM order_totals o
LEFT JOIN store_costs s ON o.is_night = s.is_night
ORDER BY o.is_night DESC;

-- Q7: Which city has the most negative contribution margin per night order?
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(net_revenue - rider_cost - packaging_cost) AS variable_margin
    FROM orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city
),
city_store_costs AS (
    SELECT city, SUM(night_store_cost) AS total_night_store_cost
    FROM night_store_nights
    GROUP BY city
)
SELECT
    c.city,
    c.night_orders,
    ROUND(((c.variable_margin - s.total_night_store_cost) / c.night_orders)::numeric, 2) AS contribution_margin_per_night_order
FROM city_orders c
JOIN city_store_costs s ON c.city = s.city
ORDER BY contribution_margin_per_night_order ASC;


-- Q8: Night repeat rate (% of night customers since launch with 2+ night orders).
WITH cust_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND((100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*))::numeric, 2) AS night_repeat_rate_pct
FROM cust_nights;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
SELECT
    CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS time_window,
    ROUND(SUM(gmv)::numeric, 2) AS total_gmv,
    ROUND(SUM(refunded_amount)::numeric, 2) AS refunded_gmv,
    ROUND((100.0 * SUM(refunded_amount) / SUM(gmv))::numeric, 2) AS refund_rate_pct
FROM orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q10: How many duplicate order rows did you remove?
SELECT rows_affected AS duplicate_order_rows_removed
FROM data_quality_audit
WHERE issue LIKE 'Duplicate order_ids%';

-- Q11: How many raw rows have timestamps in UTC?
SELECT rows_affected AS raw_utc_rows
FROM data_quality_audit
WHERE issue LIKE 'UTC timestamps%';

-- Q12: Experiment: night orders per assigned user in free_delivery vs control since launch, and % lift.
WITH user_night_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN orders o
        ON e.customer_id = o.customer_id
        AND o.since_launch = 1
        AND o.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
),
grp_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        1.0 * SUM(night_orders) / COUNT(*) AS night_orders_per_user
    FROM user_night_orders
    GROUP BY experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user::numeric, 4) AS night_orders_per_user,
    ROUND((100.0 * (
        night_orders_per_user - (SELECT night_orders_per_user FROM grp_stats WHERE experiment_group = 'control')
    ) / (SELECT night_orders_per_user FROM grp_stats WHERE experiment_group = 'control'))::numeric, 2) AS pct_lift_vs_control
FROM grp_stats
ORDER BY experiment_group DESC;

