from sqlalchemy import create_engine, text

engine = create_engine("duckdb:///warehouse.duckdb")


def search_branch_vulnerable(user_input: str):
    """GÜVENSİZ: Kullanıcı girdisi doğrudan SQL metnine ekleniyor."""
    sql = (
        "SELECT branch_sk, branch_name "
        f"FROM dim_branch WHERE branch_name = '{user_input}'"
    )
    with engine.connect() as conn:
        return conn.execute(text(sql)).fetchall()


def search_branch_safe(user_input: str):
    """GÜVENLİ: Parametreli sorgu (:branch) kullanılıyor."""
    sql = text(
        "SELECT branch_sk, branch_name "
        "FROM dim_branch WHERE branch_name = :branch"
    )
    with engine.connect() as conn:
        return conn.execute(sql, {"branch": user_input}).fetchall()


if __name__ == "__main__":
    normal_input = "Nəsimi"
    injection_payload = "' OR '1'='1"

    print("1) Normal giriş ('Nəsimi'):")
    print("   Güvensiz :", search_branch_vulnerable(normal_input))
    print("   Güvenli  :", search_branch_safe(normal_input))

    print(f"\n2) SQL Injection girişi ({injection_payload}):")
    print("   Güvensiz (ZƏİF — bütün şubələr sızdı!):", search_branch_vulnerable(injection_payload))
    print("   Güvenli  (PARAMETRLİ — bloklandı)     :", search_branch_safe(injection_payload))
