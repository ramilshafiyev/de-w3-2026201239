-- 5c: Filial üzrə aylıq gəlir artım faizi (LAG ilə)
WITH monthly_rev AS (
    SELECT
        b.branch_name,
        d.year,
        d.month,
        ROUND(SUM(f.total_amount), 2) AS revenue
    FROM fact_registrations f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_branch b ON f.branch_sk = b.branch_sk
    GROUP BY b.branch_name, d.year, d.month
),
with_prev AS (
    SELECT
        branch_name,
        year,
        month,
        revenue,
        LAG(revenue) OVER (PARTITION BY branch_name ORDER BY year, month) AS prev_revenue
    FROM monthly_rev
)
SELECT
    branch_name,
    year,
    month,
    revenue,
    prev_revenue,
    ROUND(((revenue - prev_revenue) / NULLIF(prev_revenue, 0)) * 100, 2) AS growth_pct
FROM with_prev
ORDER BY branch_name, year, month;
