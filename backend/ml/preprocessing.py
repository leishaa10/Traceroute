from pathlib import Path
import pandas as pd

DATA_DIR = Path(r"C:\Users\DELL\traceroute-data")
SOURCE = DATA_DIR / "rba-dataset.csv"
OUTPUT = DATA_DIR / "rba_sample.csv"
CHUNK = 500_000

ato_users = set()
for chunk in pd.read_csv(SOURCE, usecols=["User ID", "Is Account Takeover"], chunksize=CHUNK):
    ato_users.update(chunk.loc[chunk["Is Account Takeover"], "User ID"])
print("ATO users:", len(ato_users))

parts = []
for i, chunk in enumerate(pd.read_csv(SOURCE, chunksize=CHUNK), start=1):
    random_users = pd.util.hash_pandas_object(chunk["User ID"], index=False) % 50 == 0
    parts.append(chunk[chunk["User ID"].isin(ato_users) | random_users])
    print("chunk", i, "done")

sample = pd.concat(parts).sort_values(["User ID", "Login Timestamp"])
sample.to_csv(OUTPUT, index=False)

print("Rows:", len(sample))
print("Users:", sample["User ID"].nunique())
print(sample["Is Account Takeover"].value_counts())