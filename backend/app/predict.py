import re
from pathlib import Path
import joblib
import pandas as pd
from ml.features import build_features

bundle = joblib.load(Path(__file__).resolve().parent.parent / "ml" / "model.pkl")

def browser_of(ua):
    for name in ["Edg", "OPR", "Firefox", "Chrome", "Safari"]:
        m = re.search(name + r"/(\d+)", ua)
        if m:
            return f"{name} {m.group(1)}"
    return "Unknown"

def os_of(ua):
    for name in ["Windows", "Android", "iPhone", "Mac OS", "Linux"]:
        if name in ua:
            return name
    return "Unknown"

def score_logins(logins):
    df = pd.DataFrame(logins)
    df["User ID"] = df["username"]
    df["Login Timestamp"] = df["timestamp"]
    df["IP Address"] = df["ip_address"]
    df["ASN"] = df["asn"]
    df["Country"] = df["country"]
    df["User Agent String"] = df["user_agent"]
    df["Browser Name and Version"] = df["user_agent"].map(browser_of)
    df["OS Name and Version"] = df["user_agent"].map(os_of)
    df["Device Type"] = df["user_agent"].map(lambda u: "mobile" if "Mobile" in str(u) else "desktop")
    df["Login Successful"] = df["success"].astype(bool)

    df, X = build_features(df)
    scores = bundle["model"].predict_proba(X[bundle["columns"]])[:, 1]
    return {(u, t): round(float(s) * 100)
            for u, t, s in zip(df["username"], df["timestamp"], scores)}