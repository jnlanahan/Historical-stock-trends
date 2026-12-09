"""Point-in-time sample universe built from SEC data alone.

Survivorship: the universe is fixed from what companies reported in mid-2013
(public float in their 10-K cover pages), before any outcome is known, so firms
that later went bankrupt, were acquired or delisted stay in the sample.
"""
from __future__ import annotations

import pandas as pd

from . import config, sec

# Broad sector groups from SIC codes (two-digit ranges), coarse on purpose.
SECTORS = [
    (100, 999, "Agriculture"),
    (1000, 1499, "Mining & Energy"),
    (1500, 1799, "Construction"),
    (2000, 2099, "Food"),
    (2100, 2799, "Consumer Products"),
    (2800, 2899, "Chemicals & Pharma"),
    (2900, 2999, "Mining & Energy"),
    (3000, 3399, "Materials"),
    (3400, 3599, "Industrial Machinery"),
    (3600, 3699, "Electronics & Semis"),
    (3700, 3799, "Transportation Equipment"),
    (3800, 3899, "Instruments & Medical"),
    (3900, 3999, "Consumer Products"),
    (4000, 4799, "Transportation"),
    (4800, 4899, "Telecom & Media"),
    (4900, 4999, "Utilities"),
    (5000, 5199, "Wholesale"),
    (5200, 5999, "Retail"),
    (6000, 6199, "Banks & Credit"),
    (6200, 6299, "Brokers & Asset Managers"),
    (6300, 6499, "Insurance"),
    (6500, 6799, "Real Estate & Holding"),
    (7000, 7299, "Services"),
    (7300, 7399, "Software & IT Services"),
    (7400, 8999, "Services"),
    (9000, 9999, "Other"),
]
EXCLUDE_SIC = {6189, 6221}  # asset-backed issuers, commodity pools


def sector_of(sic) -> str:
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return "Unknown"
    for lo, hi, name in SECTORS:
        if lo <= s <= hi:
            return name
    return "Unknown"


def build_universe() -> pd.DataFrame:
    """Companies with public float >= threshold in the chosen frame."""
    try:
        fr = sec.frame("dei", "EntityPublicFloat", "USD", config.UNIVERSE_FLOAT_FRAME)
    except sec.SecError as e:
        raise SystemExit(f"Could not read public float frame: {e}")
    df = pd.DataFrame(fr["data"])
    df = df[df["val"] >= config.UNIVERSE_MIN_FLOAT].copy()
    df = df.rename(columns={"val": "public_float_2013", "entityName": "name"})
    return df[["cik", "name", "public_float_2013"]].drop_duplicates("cik")


def attach_sic(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cik in df["cik"]:
        try:
            s = sec.get_json(f"https://data.sec.gov/submissions/CIK{sec.cik10(cik)}.json")
        except sec.SecError:
            rows.append({"cik": cik})
            continue
        rows.append({
            "cik": cik,
            "sic": s.get("sic"),
            "sic_description": s.get("sicDescription"),
            "tickers": ",".join(s.get("tickers") or []),
            "state_of_inc": s.get("stateOfIncorporation"),
            "fiscal_year_end": s.get("fiscalYearEnd"),
        })
    out = df.merge(pd.DataFrame(rows), on="cik", how="left")
    out["sector"] = out["sic"].map(sector_of)
    return out


def stratified_sample(df: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    """Proportional random sample by sector, with at least 2 per sector."""
    sic = pd.to_numeric(df["sic"], errors="coerce").fillna(0).astype(int)
    df = df[~sic.isin(EXCLUDE_SIC)]
    df = df[df["sector"] != "Unknown"]
    frac = n / len(df)
    parts = []
    for _, g in df.groupby("sector"):
        k = max(2, round(len(g) * frac))
        parts.append(g.sample(n=min(k, len(g)), random_state=seed))
    out = pd.concat(parts)
    if len(out) > n:
        out = out.sample(n=n, random_state=seed)
    return out.sort_values("cik").reset_index(drop=True)
