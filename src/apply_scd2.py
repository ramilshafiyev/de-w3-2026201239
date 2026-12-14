import csv
from datetime import date, timedelta
from sqlalchemy import create_engine, text

STUDENT_ID = "2026201239"
DOMAIN = "onlayn_kurs"
DB_URL = "duckdb:///warehouse.duckdb"

engine = create_engine(DB_URL)


def main():
    changes_path = f"{DOMAIN}_changes_{STUDENT_ID}.csv"
    with open(changes_path, encoding="utf-8") as f:
        changes = list(csv.DictReader(f))

    # Tarihe ve kişi ID'sine göre sırala
    changes.sort(key=lambda r: (int(r["person_id"]), r["changed_at"]))

    with engine.begin() as conn:
        # 1. Fact satırlarını person_id ve event_date ile geçici olarak belleğe al
        # (DuckDB'de FK kısıtı nedeniyle dim_student güncellenirken fact temizlenir, sonra yeniden bağlanır)
        facts = conn.execute(text("""
            SELECT
                f.event_id, s.person_id, f.course_sk, f.branch_sk,
                f.date_key, d.full_date, f.quantity, f.unit_price, f.total_amount
            FROM fact_registrations f
            JOIN dim_student s ON f.student_sk = s.student_sk
            JOIN dim_date d ON f.date_key = d.date_key
        """)).mappings().all()

        conn.execute(text("DELETE FROM fact_registrations"))

        next_sk = conn.execute(text("SELECT COALESCE(MAX(student_sk), 0) + 1 FROM dim_student")).scalar()
        inserted = 0
        skipped_noop = 0
        same_day_updates = 0

        for ch in changes:
            pid = int(ch["person_id"])
            new_branch = ch["new_branch"]
            new_plan = ch["new_plan"]
            chg_date = date.fromisoformat(ch["changed_at"])

            cur = conn.execute(
                text("""
                    SELECT student_sk, name, branch, plan, valid_from
                    FROM dim_student
                    WHERE person_id = :pid AND is_current = TRUE
                """),
                {"pid": pid},
            ).mappings().first()

            if cur is None:
                continue

            # Değerler değişmediyse yeni versiyon açma
            if cur["branch"] == new_branch and cur["plan"] == new_plan:
                skipped_noop += 1
                continue

            # Aynı gün içinde ikinci değişiklik gelirse mevcut versiyonu yerinde güncelle (tarih çakışmasını önle)
            if cur["valid_from"] == chg_date:
                conn.execute(
                    text("""
                        UPDATE dim_student
                        SET branch = :branch, plan = :plan
                        WHERE student_sk = :sk
                    """),
                    {"branch": new_branch, "plan": new_plan, "sk": cur["student_sk"]},
                )
                same_day_updates += 1
                continue

            # Eski versiyonu kapat (valid_to = changed_at - 1 gün, is_current = FALSE)
            conn.execute(
                text("""
                    UPDATE dim_student
                    SET valid_to = :valid_to, is_current = FALSE
                    WHERE student_sk = :sk
                """),
                {"valid_to": chg_date - timedelta(days=1), "sk": cur["student_sk"]},
            )

            # Yeni SCD Type 2 versiyonunu ekle
            conn.execute(
                text("""
                    INSERT INTO dim_student (
                        student_sk, person_id, name, branch, plan, valid_from, valid_to, is_current
                    )
                    VALUES (
                        :sk, :pid, :name, :branch, :plan, :valid_from, :valid_to, TRUE
                    )
                """),
                {
                    "sk": next_sk,
                    "pid": pid,
                    "name": cur["name"],
                    "branch": new_branch,
                    "plan": new_plan,
                    "valid_from": chg_date,
                    "valid_to": date(9999, 12, 31),
                },
            )
            next_sk += 1
            inserted += 1

        # 2. Tüm dim_student versiyonlarını belleğe alıp fact kayıtlarını olay tarihine göre eşle
        versions_by_pid = {}
        for row in conn.execute(text("SELECT student_sk, person_id, valid_from, valid_to FROM dim_student")).mappings():
            versions_by_pid.setdefault(row["person_id"], []).append(row)

        relinked_facts = []
        for f in facts:
            ev_date = f["full_date"]
            matched_sk = None
            for v in versions_by_pid[f["person_id"]]:
                if v["valid_from"] <= ev_date <= v["valid_to"]:
                    matched_sk = v["student_sk"]
                    break
            relinked_facts.append({
                "event_id": f["event_id"],
                "student_sk": matched_sk,
                "course_sk": f["course_sk"],
                "branch_sk": f["branch_sk"],
                "date_key": f["date_key"],
                "quantity": f["quantity"],
                "unit_price": f["unit_price"],
                "total_amount": f["total_amount"],
            })

        conn.execute(
            text("""
                INSERT INTO fact_registrations (
                    event_id, student_sk, course_sk, branch_sk, date_key,
                    quantity, unit_price, total_amount
                )
                VALUES (
                    :event_id, :student_sk, :course_sk, :branch_sk, :date_key,
                    :quantity, :unit_price, :total_amount
                )
            """),
            relinked_facts,
        )

        dim_cnt = conn.execute(text("SELECT COUNT(*) FROM dim_student")).scalar()
        fact_cnt = conn.execute(text("SELECT COUNT(*) FROM fact_registrations")).scalar()
        print(f"Changes satırları  : {len(changes)}")
        print(f"Yeni SCD2 versiyon : {inserted} (dəyişməyən: {skipped_noop}, eyni gün: {same_day_updates})")
        print(f"dim_student cəmi   : {dim_cnt}")
        print(f"fact_registrations : {fact_cnt}")

        print("\nƏn çox dəyişiklik olan tələbənin bütün versiyaları:")
        top_sql = open("queries/00_scd2_top_person.sql", encoding="utf-8").read()
        for r in conn.execute(text(top_sql)).mappings():
            print(dict(r))


if __name__ == "__main__":
    main()
