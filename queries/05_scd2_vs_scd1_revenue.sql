-- 5e: Tələbənin filialı üzrə gəlir — SCD 2 (hadisə anındakı filial) vs SCD 1 (cari filial)
WITH scd2_rev AS (
    SELECT
        s.branch AS branch_name,
        ROUND(SUM(f.total_amount), 2) AS scd2_revenue
    FROM fact_registrations f
    JOIN dim_student s ON f.student_sk = s.student_sk
    GROUP BY s.branch
),
scd1_rev AS (
    SELECT
        s_curr.branch AS branch_name,
        ROUND(SUM(f.total_amount), 2) AS scd1_revenue
    FROM fact_registrations f
    JOIN dim_student s_hist ON f.student_sk = s_hist.student_sk
    JOIN dim_student s_curr
        ON s_hist.person_id = s_curr.person_id
       AND s_curr.is_current = TRUE
    GROUP BY s_curr.branch
)
SELECT
    a.branch_name,
    a.scd2_revenue,
    b.scd1_revenue,
    ROUND(a.scd2_revenue - b.scd1_revenue, 2) AS diff_scd2_minus_scd1
FROM scd2_rev a
JOIN scd1_rev b ON a.branch_name = b.branch_name
ORDER BY a.branch_name;
