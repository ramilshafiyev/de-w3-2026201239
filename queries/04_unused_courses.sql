-- 5d: Heç vaxt qeydiyyat olunmamış kurslar (Anti-Join)
SELECT
    c.course_sk,
    c.item_id,
    c.title,
    c.category,
    c.price
FROM dim_course c
LEFT JOIN fact_registrations f ON c.course_sk = f.course_sk
WHERE f.event_id IS NULL
ORDER BY c.item_id;
