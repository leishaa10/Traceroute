from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold

from features import build_features

SOURCE = r"C:\Users\DELL\traceroute-data\rba_sample.csv"
OUTPUT = Path(__file__).resolve().parents[2] / "frontend" / "cases.json"

df, X = build_features(pd.read_csv(SOURCE))
y = df["Is Account Takeover"].astype(int).to_numpy()

# Har login ka score us model se, jisne us user ko training mein nahi dekha
scores = np.zeros(len(y))
folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
for train, test in folds.split(X, y, df["User ID"]):
    model = RandomForestClassifier(n_estimators=200, min_samples_leaf=50,
                class_weight="balanced_subsample", n_jobs=-1, random_state=42)
    model.fit(X.iloc[train], y[train])
    scores[test] = model.predict_proba(X.iloc[test])[:, 1]

users = df.groupby("User ID")
previous_time = users["time"].shift()

table = pd.DataFrame({
    "user": df["User ID"].astype(str),
    "time": df["time"].dt.strftime("%Y-%m-%d %H:%M"),
    "country": df["Country"],
    "previous_country": users["Country"].shift(),
    "gap_minutes": ((df["time"] - previous_time).dt.total_seconds() / 60).round(),
    "ip": df["IP Address"],
    "browser": df["Browser Name and Version"],
    "device": df["Device Type"],
    "score": (scores * 100).round(),
    "caught": scores >= np.quantile(scores, 0.99),   # sabse risky 1%
})

cases = table[y == 1].sort_values("score", ascending=False)
cases.to_json(OUTPUT, orient="records")
print("Cases:", len(cases), "| Accounts:", cases["user"].nunique(),
      "| Caught in top 1%:", int(cases["caught"].sum()))
print("Saved:", OUTPUT)