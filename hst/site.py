"""Turn data/derived into the small JSON files the dashboard in site/ reads.

    python -m hst.site

Run it after hst.early_tests and hst.controls.
"""
from __future__ import annotations

import json
import re

import pandas as pd
import statsmodels.formula.api as smf

from . import config, early_tests, filings, prices

OUT = config.ROOT / "site" / "data"
SHARDS = 24
EXAMPLES = 4  # risk factors quoted per company-year


def _r(x, n=4):
    return None if pd.isna(x) else round(float(x), n)


def _write(name: str, obj) -> None:
    (OUT / name).write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def _split(d: pd.DataFrame, col: str, out: str) -> list:
    """Outcome rate in the warning-sign and comparison groups, per year or sector."""
    rows = []
    for key, g in d.groupby(col):
        hi, lo = g[g.q == 5][out], g[g.q == 1][out]
        if len(hi) >= 10 and len(lo) >= 10:
            rows.append([key if isinstance(key, str) else int(key), _r(hi.mean()), _r(lo.mean()), len(hi), len(lo)])
    return rows


def _holds(d: pd.DataFrame, out: str, spread: float):
    """Is the gap still there, in the same direction, after allowing for how
    profitable the company already was? None if the check could not be run."""
    x = d[d.q.isin([1, 5])].dropna(subset=["roa"])
    x = x.assign(hit=(x.q == 5).astype(int), loss=(x.roa < 0).astype(int))
    formula = f"{out} ~ hit + loss + roa + C(fiscal_year)"
    cluster = {"cov_type": "cluster", "cov_kwds": {"groups": x["cik"]}}
    try:
        if set(x[out].unique()) <= {0, 1}:
            fit = smf.logit(formula, x).fit(disp=0, **cluster)
        else:
            fit = smf.ols(formula, x).fit(**cluster)
    except Exception:  # noqa: BLE001  (too few events to fit)
        return None
    return bool(fit.pvalues["hit"] < 0.05 and fit.params["hit"] * spread > 0)


def _paths(d: pd.DataFrame, flagged: pd.Series):
    """Average stock-minus-market path, a year either side of the report, for the
    flagged reports and the comparison ones."""
    d = d.dropna(subset=prices.PATH_COLS)
    hi, lo = d[flagged.reindex(d.index) == 1], d[flagged.reindex(d.index) == 0]
    if len(hi) < 30 or len(lo) < 30:
        return None
    return {"hi": [_r(x) for x in hi[prices.PATH_COLS].mean()], "lo": [_r(x) for x in lo[prices.PATH_COLS].mean()],
            "nHi": len(hi), "nLo": len(lo)}


def paths(df: pd.DataFrame) -> dict:
    if prices.PATH_COLS[0] not in df:
        return {}
    out = {}
    for sig, (_, sdir) in early_tests.SIGNALS.items():
        if sig not in df:
            continue
        d, _ = early_tests.assign_groups(df.dropna(subset=[sig]), sig, sdir)
        d = d[d.q.isin([1, 5])]
        out[sig] = _paths(d, (d.q == 5).astype(int))
    for ev in ("fwd_loss", "ev_severe", "ev_2_05", "ev_2_06"):  # what the stock did around reports that trouble followed
        d = df.dropna(subset=[ev])
        out[ev] = _paths(d, d[ev])
    return {k: v for k, v in out.items() if v}


def summary(df: pd.DataFrame) -> dict:
    res = json.loads((config.DERIVED / "early_results.json").read_text(encoding="utf-8"))
    log = (config.DERIVED / "run_log.md").read_text(encoding="utf-8")
    tests = []
    for t in res["tests"]:
        sig, out = t["signal"], t["outcome"]
        d = df[["cik", "fiscal_year", "sector", "roa", sig, out]].dropna(subset=[sig, out])
        d, yes_no = early_tests.assign_groups(d, sig, early_tests.SIGNALS[sig][1])
        tests.append({
            "s": sig, "o": out, "n": t["n"], "firms": t["n_firms"],
            "hi": _r(t["worst_quintile_mean"]), "lo": _r(t["best_quintile_mean"]),
            "spread": _r(t["spread_in_expected_direction"]),
            "ci": [_r(x) for x in t["ci95_expected_direction"]],
            "p": _r(t["p_boot"]), "fdr": bool(t["survives_fdr10"]), "yesNo": yes_no, "holds": _holds(d, out, t["spread"]),
            "groups": [[int(q), _r(g[out].mean()), len(g)] for q, g in d.groupby("q")],
            "years": _split(d, "fiscal_year", out), "sectors": _split(d, "sector", out),
        })
    controls = []
    for line in (config.DERIVED / "controlled_checks.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and cells[1].isdigit():
            controls.append({"check": cells[0], "n": int(cells[1]), "or": float(cells[2]), "p": float(cells[3])})
    n_rf = re.search(r"Individual risk factors parsed: (\d+)", log)
    return {
        "meta": {
            "firmYears": res["n_firm_years"], "firms": res["n_firms"], "years": res["years"],
            "riskFactors": int(n_rf.group(1)) if n_rf else None,
            "source": next((x.split(": ")[1] for x in log.splitlines() if x.startswith("- Text source:")), "hf"),
            "priceFirms": int(df.loc[df["xret_12m"].notna(), "cik"].nunique()) if "xret_12m" in df else 0,
            "note": next((x.removeprefix("- Note: ") for x in log.splitlines() if x.startswith("- Note: ")), ""),
            "pulled": f"{early_tests.pulled_at():%Y-%m-%d}",
            "nTests": res["n_tests"], "nSurvive": sum(t["fdr"] for t in tests),
        },
        "signals": {k: v[0] for k, v in early_tests.SIGNALS.items()},
        "outcomes": {k: v[0] for k, v in early_tests.OUTCOMES.items()},
        "events": filings.EVENT_ITEMS,
        "tests": tests,
        "paths": paths(df),
        "foreshadowing": res["foreshadowing"],
        "controls": controls,
    }


def companies(df: pd.DataFrame) -> None:
    raw = pd.read_parquet(config.DERIVED / "firm_years.parquet")  # events unmasked
    cut = early_tests.pulled_at() - pd.Timedelta(days=365)
    raw["open"] = pd.to_datetime(raw["acceptance"], utc=True) > cut
    raw["pct"] = raw.groupby("fiscal_year")["item1a_new_sentence_share"].rank(pct=True)

    rf = pd.read_parquet(config.DERIVED / "risk_factors.parquet",
                         columns=["cik", "fiscal_year", "caption", "status", "turned_realized", "realized_examples"])
    quotes: dict = {}
    for key, g in rf[rf.turned_realized == True].groupby(["cik", "fiscal_year"]):  # noqa: E712
        quotes.setdefault(key, {})["turned"] = [
            [str(r.caption), str(r.realized_examples)[:400]] for r in g.head(EXAMPLES).itertuples()]
    # A "new" risk factor only means something where there was a prior year to compare with.
    compared = raw.loc[raw["item1a_new_sentence_share"].notna(), ["cik", "fiscal_year"]]
    added = rf[rf.status == "added"].merge(compared, on=["cik", "fiscal_year"])
    for key, g in added.groupby(["cik", "fiscal_year"]):
        quotes.setdefault(key, {})["added"] = [str(c) for c in g.caption.head(EXAMPLES)]

    index, shards = [], [{} for _ in range(SHARDS)]
    event_cols = {f"ev_{c.replace('.', '_')}": c for c in filings.EVENT_ITEMS}
    for cik, g in raw.sort_values("fiscal_year").groupby("cik"):
        years = []
        for r in g.to_dict("records"):
            fy = int(r["fiscal_year"])
            ev = [code for col, code in event_cols.items() if r.get(col) == 1]
            if r.get("ev_nt_10k") == 1:
                ev.append("NT")
            kpis = r.get("kpi_dropped_curated_list")
            q = quotes.get((cik, fy), {})
            years.append({
                "fy": fy, "filed": str(r["acceptance"])[:10], "open": bool(r["open"]),
                "share": _r(r.get("item1a_new_sentence_share")), "pct": _r(r.get("pct")),
                "count": _r(r.get("rf_count"), 0), "nAdded": _r(r.get("rf_added"), 0),
                "nRemoved": _r(r.get("rf_removed"), 0), "nTurned": _r(r.get("rf_turned_realized"), 0),
                "kpis": [k.strip() for k in kpis.split(";") if k.strip()] if isinstance(kpis, str) else [],
                "events": ev, "roa": _r(r.get("roa")), "added": q.get("added", []), "turned": q.get("turned", []),
            })
        last = g.iloc[-1]
        severe = int((g["ev_severe"] == 1).sum())
        shard = int(cik) % SHARDS
        shards[shard][str(cik)] = years
        index.append({"cik": int(cik), "name": str(last["name"]),
                      "ticker": str(last["tickers"] or "").split(",")[0] if pd.notna(last["tickers"]) else "",
                      "sector": str(last["sector"]), "n": len(years), "severe": severe,
                      "bankrupt": bool((g["ev_1_03"] == 1).any()), "shard": shard})
    _write("companies.json", sorted(index, key=lambda c: c["name"]))
    for i, s in enumerate(shards):
        _write(f"co-{i:02d}.json", s)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = early_tests.load_firm_years()
    _write("summary.json", summary(df))
    companies(df)
    size = sum(p.stat().st_size for p in OUT.glob("*.json"))
    print(f"Wrote {len(list(OUT.glob('*.json')))} files, {size / 1e6:.1f} MB, to {OUT}")


if __name__ == "__main__":
    main()
