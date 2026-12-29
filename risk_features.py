import pandas as pd

PAY = ['PAY_0', 'PAY_2', 'PAY_3', 'PAY_4', 'PAY_5', 'PAY_6']
BILL = ['BILL_AMT1', 'BILL_AMT2', 'BILL_AMT3', 'BILL_AMT4', 'BILL_AMT5', 'BILL_AMT6']
PAID = ['PAY_AMT1', 'PAY_AMT2', 'PAY_AMT3', 'PAY_AMT4', 'PAY_AMT5', 'PAY_AMT6']

def build_features(X):
    f = pd.DataFrame(index=X.index)
    f["LIMIT_BAL"], f["AGE"] = X["LIMIT_BAL"], X["AGE"]
    f["EDU_GRAD"] = X["EDUCATION"] == 1
    f["EDU_UNIV"] = X["EDUCATION"] == 2
    f["EDU_HIGH"] = X["EDUCATION"] == 3

    for col in PAY:
        f[col + "_MONTHS_LATE"] = X[col].clip(lower=0)
        f[col + "_NO_USE"]      = X[col] == -2
        f[col + "_PAID_FULL"]   = X[col] == -1
        f[col + "_REVOLVING"]   = X[col] == 0

    for col in BILL + PAID:
        f[col] = X[col]

    limit = X["LIMIT_BAL"]
    late  = X[PAY].clip(lower=0)
    f["UTIL_LATEST"]   = X["BILL_AMT1"] / limit                       # share of the limit used
    f["UTIL_MEAN"]     = X[BILL].mean(axis=1) / limit
    f["UTIL_CHANGE"]   = (X["BILL_AMT1"] - X["BILL_AMT6"]) / limit
    f["LATE_COUNT"]    = (late > 0).sum(axis=1)                       # how many months were late
    f["LATE_MAX"]      = late.max(axis=1)                             # the worst delay
    f["LATE_CHANGE"]   = late[PAY[:3]].mean(axis=1) - late[PAY[3:]].mean(axis=1)
    f["PAID_TO_LIMIT"] = X[PAID].sum(axis=1) / limit

    # A payment settles the bill of the month before
    owed = X[BILL[1:]].clip(lower=0).sum(axis=1)
    paid = X[PAID[:5]].sum(axis=1)
    f["PAID_TO_BILLED"] = (paid / owed.where(owed > 0)).clip(0, 2).fillna(1.0)
    f["ZERO_PAYMENTS"]  = (X[PAID] == 0).sum(axis=1)
    return f.astype(float)
