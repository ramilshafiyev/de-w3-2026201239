import sys
import duckdb
import pandas as pd

con = duckdb.connect("warehouse.duckdb", read_only=True)
files = sys.argv[1:]

for path in files:
    print(f"\n=== {path} ===")
    sql = open(path, encoding="utf-8").read()
    df = con.execute(sql).fetchdf()
    print(f"Cəmi sətir: {len(df)}")
    print(df.head(10).to_string(index=False))
