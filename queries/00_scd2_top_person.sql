-- Tapşırıq 4: Ən çox dəyişiklik olan tələbənin bütün SCD Type 2 versiyaları
WITH top_student AS (
    SELECT person_id
    FROM dim_student
    GROUP BY person_id
    ORDER BY COUNT(*) DESC, person_id ASC
    LIMIT 1
)
SELECT
    s.student_sk,
    s.person_id,
    s.name,
    s.branch,
    s.plan,
    s.valid_from,
    s.valid_to,
    s.is_current
FROM dim_student s
JOIN top_student t ON s.person_id = t.person_id
ORDER BY s.valid_from, s.student_sk;
