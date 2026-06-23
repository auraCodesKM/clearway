import pandas as pd
import numpy as np

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 60)

CSV = "data/jan to may (PS - 1) police violation_anonymized791b166.csv"

# Read everything as string first to avoid dtype surprises / silent coercion
df = pd.read_csv(CSV, dtype=str, low_memory=False)

print("SHAPE:", df.shape)
print("\n=== COLUMNS (index : name) ===")
for i, c in enumerate(df.columns):
    print(f"{i:>2} | {c}")

print("\n=== 3 SAMPLE ROWS (transposed) ===")
print(df.head(3).T)

print("\n=== PER-COLUMN: null%, nunique, 3 example values ===")
n = len(df)
rows = []
for c in df.columns:
    s = df[c]
    nn = s.notna().sum()
    nullpct = 100 * (1 - nn / n)
    nuniq = s.nunique(dropna=True)
    ex = s.dropna().unique()[:3]
    ex = " | ".join(str(x)[:40] for x in ex)
    rows.append((c, round(nullpct, 1), nuniq, ex))
summary = pd.DataFrame(rows, columns=["col", "null%", "nunique", "examples"])
print(summary.to_string(index=False))
