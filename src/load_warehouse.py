import csv
from sqlalchemy import create_engine, text

STUDENT_ID = "2026201239"
DOMAIN = "onlayn_kurs"
DB_URL = "duckdb:///warehouse.duckdb"

engine = create_engine(DB_URL)


def read_csv(name):
    path = f"{DOMAIN}_{name}_{STUDENT_ID}.csv"
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    people = read_csv("people")
    items = read_csv("items")
    events = read_csv("events")

    with engine.begin() as conn:
        for tbl in ["fact_registrations", "dim_student", "dim_course", "dim_branch", "dim_date"]:
            conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))

        with open("schema.sql", encoding="utf-8") as f:
            for stmt in f.read().split(";"):
                if stmt.strip():
                    conn.execute(text(stmt))

        # 1. dim_date — data aralığına görə tək SQL sorğusu (DuckDB range)
        event_dates = [e["event_date"] for e in events]
        start_date, end_date = min(event_dates), max(event_dates)

        conn.execute(
            text("""
                INSERT INTO dim_date (
                    date_key, full_date, year, quarter, month, month_name, day, day_of_week
                )
                SELECT
                    CAST(strftime(d, '%Y%m%d') AS INTEGER),
                    CAST(d AS DATE),
                    CAST(extract(year FROM d) AS INTEGER),
                    CAST(extract(quarter FROM d) AS INTEGER),
                    CAST(extract(month FROM d) AS INTEGER),
                    monthname(d),
                    CAST(extract(day FROM d) AS INTEGER),
                    CAST(extract(isodow FROM d) AS INTEGER)
                FROM range(
                    CAST(:start_date AS DATE),
                    CAST(:end_date AS DATE) + INTERVAL 1 DAY,
                    INTERVAL 1 DAY
                ) t(d)
            """),
            {"start_date": start_date, "end_date": end_date},
        )

        # 2. dim_branch
        branches = sorted({p["branch"] for p in people} | {e["branch"] for e in events})
        branch_map = {name: idx for idx, name in enumerate(branches, start=1)}
        conn.execute(
            text("INSERT INTO dim_branch (branch_sk, branch_name) VALUES (:sk, :name)"),
            [{"sk": sk, "name": name} for name, sk in branch_map.items()],
        )

        # 3. dim_course
        course_rows = []
        price_map = {}
        for row in items:
            iid = int(row["item_id"])
            price = float(row["price"])
            price_map[iid] = price
            course_rows.append({
                "course_sk": iid,
                "item_id": iid,
                "title": row["title"],
                "category": row["category"],
                "price": price,
            })
        conn.execute(
            text("""
                INSERT INTO dim_course (course_sk, item_id, title, category, price)
                VALUES (:course_sk, :item_id, :title, :category, :price)
            """),
            course_rows,
        )

        # 4. dim_student (ilkin versiyalar — SCD 2 növbəti addımda tətbiq olunacaq)
        student_rows = [
            {
                "student_sk": int(row["person_id"]),
                "person_id": int(row["person_id"]),
                "name": row["name"],
                "branch": row["branch"],
                "plan": row["plan"],
                "valid_from": "2026-01-01",
                "valid_to": "9999-12-31",
                "is_current": True,
            }
            for row in people
        ]
        conn.execute(
            text("""
                INSERT INTO dim_student (
                    student_sk, person_id, name, branch, plan, valid_from, valid_to, is_current
                )
                VALUES (
                    :student_sk, :person_id, :name, :branch, :plan, :valid_from, :valid_to, :is_current
                )
            """),
            student_rows,
        )

        # 5. fact_registrations
        fact_rows = []
        for row in events:
            iid = int(row["item_id"])
            qty = int(row["quantity"])
            unit_price = price_map[iid]
            date_key = int(row["event_date"].replace("-", ""))
            fact_rows.append({
                "event_id": int(row["event_id"]),
                "student_sk": int(row["person_id"]),
                "course_sk": iid,
                "branch_sk": branch_map[row["branch"]],
                "date_key": date_key,
                "quantity": qty,
                "unit_price": unit_price,
                "total_amount": round(qty * unit_price, 2),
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
            fact_rows,
        )

        print("Yükləmə tamamlandı. Cədvəllərdəki sətir sayları:")
        for tbl in ["dim_date", "dim_branch", "dim_course", "dim_student", "fact_registrations"]:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
            print(f"  {tbl:<20}: {cnt}")


if __name__ == "__main__":
    main()
