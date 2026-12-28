from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from features import build_features

df, X = build_features(pd.read_csv(r"C:\Users\DELL\traceroute-data\rba_sample.csv"))
y = df["Is Account Takeover"].astype(int)

model = RandomForestClassifier(n_estimators=200, min_samples_leaf=50,
            class_weight="balanced_subsample", n_jobs=-1, random_state=42)
model.fit(X, y)

path = Path(__file__).parent / "model.pkl"
joblib.dump({"model": model, "columns": list(X.columns)}, path)
print("Saved:", path)