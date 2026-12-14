-- 5a: Filial üzrə aylıq hadisə sayı və gəlir (CTE ilə)
WITH monthly_stats AS (
    SELECT
        d.year,
        d.month,
        b.branch_name,
        COUNT(f.event_id) AS event_count,
        ROUND(SUM(f.total_amount), 2) AS total_revenue
    FROM fact_registrations f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_branch b ON f.branch_sk = b.branch_sk
    GROUP BY d.year, d.month, b.branch_name
)
SELECT year, month, branch_name, event_count, total_revenue
FROM monthly_stats
ORDER BY year, month, branch_name;
