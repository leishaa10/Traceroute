import pandas as pd
import numpy as np

def build_features(df):
    df = df.copy()
    df["time"] = pd.to_datetime(df["Login Timestamp"])
    df = df.sort_values(["User ID", "time"]).reset_index(drop=True)
    users = df.groupby("User ID")

    X = pd.DataFrame(index=df.index)
    X["hour"] = df["time"].dt.hour
    X["gap_seconds"] = users["time"].diff().dt.total_seconds().fillna(-1)
    X["prior_logins"] = users.cumcount()
    failed = (~df["Login Successful"]).astype(int)
    X["prior_failures"] = failed.groupby(df["User ID"]).cumsum() - failed
    X["success"] = df["Login Successful"].astype(int)


    t = df.sort_values("time", kind="stable")
    so_far = pd.Series(np.arange(1, len(t) + 1), index=t.index)
    for col in ["IP Address", "ASN", "Country", "User Agent String",
                "Browser Name and Version"]:
        seen = t.groupby(col, dropna=False).cumcount() + 1
        X["rarity_" + col] = np.log(so_far / seen)

    for col in ["IP Address", "ASN", "Country", "User Agent String",
                "Browser Name and Version", "OS Name and Version", "Device Type"]:
        X["new_" + col] = (~df.duplicated(["User ID", col])).astype(int)

    return df, X