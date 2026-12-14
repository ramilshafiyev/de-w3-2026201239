import time
import duckdb

con = duckdb.connect("warehouse.duckdb")
explain_sql = open("queries/06_explain_analyze.sql", encoding="utf-8").read()
base_sql = explain_sql.replace("EXPLAIN ANALYZE", "", 1)

def compact_plan(plan_text):
    # Yalnız məlumat olan sətirləri saxlayır (boş çərçivə sətirlərini atır)
    lines = [l for l in plan_text.splitlines() if any(ch.isalnum() for ch in l)]
    return "\n".join(lines[:14])

for idx in ["idx_fact_student_sk", "idx_student_person_curr"]:
    con.execute(f"DROP INDEX IF EXISTS {idx}")

t0 = time.perf_counter()
con.execute(base_sql).fetchall()
t_before = (time.perf_counter() - t0) * 1000
plan_before = con.execute(explain_sql).fetchall()[0][1]

con.execute("CREATE INDEX idx_fact_student_sk ON fact_registrations(student_sk)")
con.execute("CREATE INDEX idx_student_person_curr ON dim_student(person_id, is_current)")

t1 = time.perf_counter()
con.execute(base_sql).fetchall()
t_after = (time.perf_counter() - t1) * 1000
plan_after = con.execute(explain_sql).fetchall()[0][1]

print(f"=== İNDEKSDƏN ƏVVƏL ({t_before:.2f} ms) ===")
print(compact_plan(plan_before))
print(f"\n=== İNDEKSDƏN SONRA ({t_after:.2f} ms) ===")
print(compact_plan(plan_after))
