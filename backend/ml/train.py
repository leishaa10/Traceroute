import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from features import build_features

df, X = build_features(pd.read_csv(r"C:\Users\DELL\traceroute-data\rba_sample.csv"))
y = df["Is Account Takeover"].astype(int).to_numpy()
groups = df["User ID"]

def evaluate(name, X, forest):
    scores = np.zeros(len(y))
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    for train, test in folds.split(X, y, groups):
        if forest == "rf":
            model = RandomForestClassifier(n_estimators=200, min_samples_leaf=5,
                        class_weight="balanced_subsample", n_jobs=-1, random_state=42)
            model.fit(X.iloc[train], y[train])
            scores[test] = model.predict_proba(X.iloc[test])[:, 1]
        else:
            model = IsolationForest(n_estimators=200, n_jobs=-1, random_state=42)
            model.fit(X.iloc[train])
            scores[test] = -model.score_samples(X.iloc[test])

    top = np.argsort(scores)[::-1][:len(y) // 100]   
    caught = y[top].sum()
    print(f"\n{name}")
    print(f"PR-AUC: {average_precision_score(y, scores):.4f}  ROC-AUC: {roc_auc_score(y, scores):.4f}")
    print(f"Top 1% alerts: recall {caught / y.sum():.2%}, precision {caught / len(top):.2%}")

evaluate("Isolation Forest", X, "iso")
evaluate("Random Forest", X, "rf")
with_ip = X.assign(attack_ip=df["Is Attack IP"].astype(int))
evaluate("Random Forest + Attack IP", with_ip, "rf")
flag = df["Is Attack IP"].to_numpy()
print(f"\nAttack IP alone: recall {y[flag].sum() / y.sum():.2%}, precision {y[flag].mean():.2%}")
past = (df["time"] <= df["time"].quantile(0.7)).to_numpy()
model = RandomForestClassifier(n_estimators=200, min_samples_leaf=50,
            class_weight="balanced_subsample", n_jobs=-1, random_state=42)
model.fit(X[past], y[past])
s = model.predict_proba(X[~past])[:, 1]
print("\nTime split, hacks in test:", y[~past].sum())
print("PR-AUC:", average_precision_score(y[~past], s))
print(pd.Series(model.feature_importances_, index=X.columns).sort_values(ascending=False).head(8))