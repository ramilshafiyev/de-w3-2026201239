-- 5b: Hər ayın top-3 kursu (DENSE_RANK + DuckDB QUALIFY)
WITH course_monthly AS (
    SELECT
        d.year,
        d.month,
        c.item_id,
        c.title,
        c.category,
        COUNT(f.event_id) AS reg_count,
        ROUND(SUM(f.total_amount), 2) AS total_revenue
    FROM fact_registrations f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_course c ON f.course_sk = c.course_sk
    GROUP BY d.year, d.month, c.item_id, c.title, c.category
)
SELECT
    year,
    month,
    DENSE_RANK() OVER (PARTITION BY year, month ORDER BY total_revenue DESC) AS rnk,
    title,
    category,
    reg_count,
    total_revenue
FROM course_monthly
QUALIFY rnk <= 3
ORDER BY year, month, rnk, title;
