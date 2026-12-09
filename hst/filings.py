"""Filing index and event outcomes from the SEC submissions API.

Every row keeps the EDGAR acceptance timestamp, which is when the market could
first read the filing. All signals and outcome windows are anchored on it.
"""
from __future__ import annotations

import pandas as pd

from . import sec

ANNUAL_FORMS = {"10-K", "10-K405", "10-KT"}

# 8-K items treated as adverse events, with plain-English labels.
EVENT_ITEMS = {
    "1.02": "Material agreement terminated",
    "1.03": "Bankruptcy or receivership",
    "1.05": "Material cybersecurity incident",
    "2.04": "Debt acceleration or default trigger",
    "2.05": "Exit or restructuring costs",
    "2.06": "Material impairment",
    "3.01": "Delisting notice or listing-rule failure",
    "4.01": "Auditor change",
    "4.02": "Prior financials can no longer be relied on",
    "5.02": "Director or officer departure",
}
SEVERE = {"1.03", "3.01", "4.02", "2.04"}


def filing_index(cik: int) -> tuple[dict, pd.DataFrame]:
    sub = sec.submissions(cik)
    f = pd.DataFrame(sub["filings_all"])
    f["cik"] = int(cik)
    f["acceptance"] = pd.to_datetime(f["acceptanceDateTime"], errors="coerce", utc=True)
    f["filingDate"] = pd.to_datetime(f["filingDate"], errors="coerce")
    f["reportDate"] = pd.to_datetime(f["reportDate"], errors="coerce")
    keep = ["cik", "accessionNumber", "form", "filingDate", "reportDate", "acceptance",
            "primaryDocument", "items", "size"]
    return sub, f[[c for c in keep if c in f.columns]]


def annual_reports(idx: pd.DataFrame, first_fy: int, last_fy: int) -> pd.DataFrame:
    a = idx[idx["form"].isin(ANNUAL_FORMS)].copy()
    a["fiscal_year"] = a["reportDate"].dt.year.where(a["reportDate"].dt.month > 3, a["reportDate"].dt.year - 1)
    a = a[(a["fiscal_year"] >= first_fy) & (a["fiscal_year"] <= last_fy)]
    # One original 10-K per fiscal year: the first accepted.
    a = a.sort_values("acceptance").drop_duplicates(["cik", "fiscal_year"], keep="first")
    return a.reset_index(drop=True)


def _items(s) -> list[str]:
    if not isinstance(s, str) or not s:
        return []
    return [x.strip() for x in s.split(",") if x.strip()]


def outcomes_for(annual: pd.DataFrame, idx: pd.DataFrame, horizon_days: int = 365) -> pd.DataFrame:
    """For each annual report, which adverse filings follow within the horizon."""
    eights = idx[idx["form"].isin({"8-K", "8-K/A"})].copy()
    eights["item_list"] = eights["items"].map(_items)
    rows = []
    for _, r in annual.iterrows():
        t0 = r["acceptance"]
        t1 = t0 + pd.Timedelta(days=horizon_days)
        w = idx[(idx["acceptance"] > t0) & (idx["acceptance"] <= t1)]
        e = eights[(eights["acceptance"] > t0) & (eights["acceptance"] <= t1)]
        items = [i for lst in e["item_list"] for i in lst]
        row = {"cik": r["cik"], "accessionNumber": r["accessionNumber"]}
        for code in EVENT_ITEMS:
            row[f"ev_{code.replace('.', '_')}"] = int(code in items)
        # Same events in the year BEFORE the 10-K, to tell foreshadowing from
        # a company describing something already under way.
        ep = eights[(eights["acceptance"] > t0 - pd.Timedelta(days=horizon_days)) & (eights["acceptance"] <= t0)]
        prior = {i for lst in ep["item_list"] for i in lst}
        for code in EVENT_ITEMS:
            row[f"prior_ev_{code.replace('.', '_')}"] = int(code in prior)
        row["ev_nt_10k"] = int(w["form"].isin({"NT 10-K", "NT 10-K/A"}).any())
        row["ev_10k_amend"] = int((w["form"] == "10-K/A").any())
        row["ev_delisting_form25"] = int(w["form"].isin({"25", "25-NSE"}).any())
        row["ev_deregister_form15"] = int(w["form"].astype(str).str.startswith("15").any())
        nxt = idx[(idx["form"].isin(ANNUAL_FORMS)) & (idx["acceptance"] > t0)]
        row["days_to_next_10k"] = (nxt["acceptance"].min() - t0).days if len(nxt) else None
        row["stopped_filing"] = int(
            len(nxt) == 0 and (pd.Timestamp.now(tz="UTC") - t0).days > 450
        )
        row["ev_severe"] = int(any(row[f"ev_{c.replace('.', '_')}"] for c in SEVERE) or row["ev_nt_10k"])
        rows.append(row)
    return pd.DataFrame(rows)


def filing_behaviour(annual: pd.DataFrame) -> pd.DataFrame:
    """Filing lag vs the company's own history, and day-of-week."""
    a = annual.sort_values(["cik", "fiscal_year"]).copy()
    a["filing_lag_days"] = (a["filingDate"] - a["reportDate"]).dt.days
    a["lag_vs_own_median"] = a["filing_lag_days"] - a.groupby("cik")["filing_lag_days"].transform(
        lambda s: s.shift(1).expanding().median()
    )
    acc_et = a["acceptance"].dt.tz_convert("America/New_York")
    a["filed_friday"] = (acc_et.dt.dayofweek == 4).astype(int)
    a["filed_after_close"] = (acc_et.dt.hour >= 16).astype(int)
    return a[["cik", "accessionNumber", "filing_lag_days", "lag_vs_own_median", "filed_friday", "filed_after_close"]]
