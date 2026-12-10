"""First honest look at the signals: does a high signal value go with more bad
outcomes over the next year? Uses within-year quintiles and a firm-clustered
bootstrap. This is screening, not proof: many signals and outcomes are tested,
so a single 'significant' cell can be luck. Results are marked accordingly.

    python -m hst.early_tests
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

from . import config

# signal -> (description, +1 if a HIGH value is the hypothesised warning sign, -1 if LOW)
SIGNALS = {
    "item1a_new_sentence_share": ("Share of risk-factor sentences that are new vs last year", +1),
    "item7_new_sentence_share": ("Share of MD&A sentences that are new vs last year", +1),
    "item3_new_sentence_share": ("Share of legal-proceedings sentences that are new", +1),
    "item1a_sim_cosine": ("Risk-factor word similarity to last year (Lazy Prices)", -1),
    "rf_added_share": ("Share of risk factors that were added this year", +1),
    "rf_turned_realized": ("Risk factors that switched from 'could happen' to 'has happened'", +1),
    "rf_realized_delta_matched": ("Change in 'has happened' sentences within kept risk factors", +1),
    "kpi_dropped": ("Metrics mentioned 3+ times last year, gone this year", +1),
    "kpi_dropped_curated": ("Well-known operating KPIs dropped from MD&A", +1),
    "spec_change": ("Change in MD&A concrete detail (numbers, dates, names)", -1),
    "item7_lm_negative": ("MD&A negative-word rate (Loughran-McDonald)", +1),
    "item7_lm_uncertainty": ("MD&A uncertainty-word rate (Loughran-McDonald)", +1),
    "item7_hedge_rate": ("MD&A hedging-word rate (own list)", +1),
    "tone_change": ("Change in MD&A net tone vs last year", -1),
    "say_do_gap": ("MD&A tone rising while receivables and inventory outgrow sales (both must hold)", +1),
    "lag_vs_own_median": ("10-K filed later than the company's own usual", +1),
    "filed_friday": ("10-K accepted on a Friday", +1),
    "dso_change": ("Days sales outstanding change", +1),
    "fg_growth_minus_sales": ("Finished-goods inventory growth minus sales growth", +1),
    "raw_growth_minus_sales": ("Raw-materials inventory growth minus sales growth", -1),
    "inventory_growth_minus_sales": ("Inventory growth minus sales growth", +1),
    "defrev_growth_minus_sales": ("Deferred revenue growth minus sales growth", -1),
    "dpo_change": ("Days payables outstanding change", +1),
    "allowance_ratio_change": ("Bad-debt allowance / receivables change", -1),
    "warranty_to_sales_change": ("Warranty reserve / sales change", -1),
    "tax_to_book_change": ("Current tax / pretax income change", -1),
    "accruals_to_assets": ("Accruals (net income minus operating cash flow) / assets", +1),
    "goodwill_to_equity": ("Goodwill / equity", +1),
    "max_customer_pct": ("Largest named customer share of revenue", +1),
}
# outcome -> (description, +1 if higher is worse)
OUTCOMES = {
    "ev_severe": ("Severe event within 12 months (bankruptcy, non-reliance, delisting notice, debt default, late filing)", +1),
    "ev_2_06": ("Material impairment 8-K within 12 months", +1),
    "ev_2_05": ("Restructuring 8-K within 12 months", +1),
    "ev_10k_amend": ("10-K amended within 12 months", +1),
    "fwd_rev_growth": ("Next-year revenue growth", -1),
    "fwd_roa_change": ("Next-year change in return on assets", -1),
    "fwd_loss": ("Net loss next year", +1),
    "xret_1w": ("Stock return minus the market, week the report came out", -1),
    "xret_3m": ("Stock return minus the market, next 3 months", -1),
    "xret_6m": ("Stock return minus the market, next 6 months", -1),
    "xret_12m": ("Stock return minus the market, next 12 months", -1),
}


def _z(s: pd.Series) -> pd.Series:
    return (s - s.mean()) / s.std() if s.std() else s * 0


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["cik", "fiscal_year"]).copy()
    g = df.groupby("cik")
    prev_fy = g["fiscal_year"].shift(1)
    ok = prev_fy == df["fiscal_year"] - 1
    if "item7_spec_total" in df:
        df["spec_change"] = (df["item7_spec_total"] - g["item7_spec_total"].shift(1)).where(ok)
    if "item7_lm_net_tone" in df:
        df["tone_change"] = (df["item7_lm_net_tone"] - g["item7_lm_net_tone"].shift(1)).where(ok)
    if {"tone_change", "dso_change", "inventory_growth_minus_sales"} <= set(df):
        zt = df.groupby("fiscal_year")["tone_change"].transform(_z).clip(-3, 3)
        zo = pd.concat([df.groupby("fiscal_year")[c].transform(_z).clip(-3, 3)
                        for c in ("dso_change", "inventory_growth_minus_sales")], axis=1).mean(axis=1)
        # High only when BOTH hold: words got more upbeat and working capital got worse.
        df["say_do_gap"] = np.minimum(zt, zo)
    return df


def mask_open_windows(df: pd.DataFrame, as_of: pd.Timestamp, days: int = 365) -> pd.DataFrame:
    """Blank the event outcomes of filings whose 12 months had not ended when the
    data was pulled: 'no event' there only means 'no event yet'."""
    df = df.copy()
    cols = [c for c in df.columns if c.startswith("ev_")]
    df[cols] = df[cols].astype(float)
    df.loc[pd.to_datetime(df["acceptance"], utc=True) + pd.Timedelta(days=days) > as_of, cols] = np.nan
    return df


def pulled_at() -> pd.Timestamp:
    """When the pipeline fetched the data, from the first line of its run log."""
    first = (config.DERIVED / "run_log.md").read_text(encoding="utf-8").splitlines()[0]
    return pd.Timestamp(first.removeprefix("# Pipeline run ").removesuffix(" UTC"), tz="UTC")


def load_firm_years() -> pd.DataFrame:
    df = pd.read_parquet(config.DERIVED / "firm_years.parquet")
    returns = config.DERIVED / "returns.parquet"
    if returns.exists():
        df = df.merge(pd.read_parquet(returns), on=["cik", "accessionNumber"], how="left")
    return add_derived(mask_open_windows(df, pulled_at()))


def assign_groups(d: pd.DataFrame, sig: str, sdir: int) -> tuple[pd.DataFrame, bool]:
    """Add q: 5 is the warning-sign group, 1 the comparison group. The flag says
    whether the signal was split into happened / did not happen instead of quintiles."""
    if (d[sig] == 0).mean() > 0.4:
        # Count signals that are mostly zero (risk factors turning real, KPIs
        # dropped): compare firm-years where it happened with those where it did not.
        hit = (d[sig] > 0) if sdir > 0 else (d[sig] == 0)
        return d.assign(q=np.where(hit, 5, 1)), True
    # Rank within year so that drift in filing length over time does not drive results.
    r = d.groupby("fiscal_year")[sig].rank(pct=True) * sdir
    if sdir < 0:
        r = r + 1
    return d.assign(q=np.ceil(r * 5).clip(1, 5)), False


def quintile_spread(df: pd.DataFrame, sig: str, out: str, sdir: int, reps: int = 400, seed: int = 0):
    d = df[["cik", "fiscal_year", sig, out]].dropna()
    if len(d) < 100 or d[sig].nunique() < 2:
        return None
    d, _ = assign_groups(d, sig, sdir)
    hi, lo = d[d.q == 5][out], d[d.q == 1][out]
    if len(hi) < 20 or len(lo) < 20:
        return None
    est = hi.mean() - lo.mean()
    rng = np.random.default_rng(seed)
    firms = d["cik"].unique()
    by_firm = {c: x for c, x in d.groupby("cik")}
    boots = []
    for _ in range(reps):
        pick = rng.choice(firms, size=len(firms), replace=True)
        b = pd.concat([by_firm[c] for c in pick])
        bh, bl = b[b.q == 5][out], b[b.q == 1][out]
        if len(bh) and len(bl):
            boots.append(bh.mean() - bl.mean())
    lo95, hi95 = np.percentile(boots, [2.5, 97.5])
    p_two = 2 * min(np.mean(np.array(boots) <= 0), np.mean(np.array(boots) >= 0))
    return {
        "n": int(len(d)), "n_firms": int(d.cik.nunique()),
        "worst_quintile_mean": float(hi.mean()), "best_quintile_mean": float(lo.mean()),
        "spread": float(est), "ci95": [float(lo95), float(hi95)], "p_boot": float(min(1.0, p_two)),
        "spearman": float(d[sig].corr(d[out], method="spearman")),
    }


def foreshadowing(df: pd.DataFrame) -> list[dict]:
    """Does adding a risk factor on topic T raise the chance of the 8-K item
    that would report T happening? Compared with firm-years that did not add it."""
    from .risk_factors import TOPICS
    rows = []
    for t, (_, items) in TOPICS.items():
        col = f"rf_added_topic_{t}"
        if col not in df:
            continue
        for item in items:
            ev = f"ev_{item.replace('.', '_')}"
            if ev not in df:
                continue
            pcol = "prior_" + ev
            fresh_only = pcol in df
            d = df[[col, ev] + ([pcol] if fresh_only else [])].dropna()
            if fresh_only:
                # Only firm-years with no such event in the prior 12 months:
                # the risk is new and the event has not happened yet.
                d = d[d[pcol] == 0]
            added = d[d[col] > 0][ev]
            not_added = d[d[col] == 0][ev]
            if len(added) < 10:
                continue
            rows.append({
                "topic": t, "8k_item": item, "firm_years_added": int(len(added)),
                "excludes_prior_year_event": bool(fresh_only),
                "event_rate_if_added": float(added.mean()),
                "event_rate_otherwise": float(not_added.mean()),
                "lift": float(added.mean() / not_added.mean()) if not_added.mean() else None,
                # One-sided Fisher exact test: is the event more common after the topic was added?
                "p_fisher": float(fisher_exact([[int(added.sum()), int(len(added) - added.sum())],
                                                [int(not_added.sum()), int(len(not_added) - not_added.sum())]],
                                               alternative="greater")[1]),
            })
    return rows


def main() -> None:
    df = load_firm_years()
    results = []
    for sig, (sdesc, sdir) in SIGNALS.items():
        if sig not in df:
            continue
        for out, (odesc, odir) in OUTCOMES.items():
            if out not in df:
                continue
            res = quintile_spread(df, sig, out, sdir)
            if res is None:
                continue
            # Positive 'spread_in_expected_direction' means the warning sign worked.
            res.update({"signal": sig, "signal_desc": sdesc, "outcome": out, "outcome_desc": odesc,
                        "spread_in_expected_direction": res["spread"] * odir,
                        "ci95_expected_direction": sorted(x * odir for x in res["ci95"])})
            results.append(res)
    res_df = pd.DataFrame(results)
    m = len(res_df)
    if m:
        # Benjamini-Hochberg false discovery rate at 10% across every test run.
        res_df = res_df.sort_values("p_boot").reset_index(drop=True)
        res_df["bh_threshold"] = 0.10 * (res_df.index + 1) / m
        passed = res_df["p_boot"] <= res_df["bh_threshold"]
        k = passed[::-1].idxmax() if passed.any() else -1
        res_df["survives_fdr10"] = res_df.index <= k if k >= 0 else False
    fs = foreshadowing(df)
    coverage = {c: float(df[c].notna().mean()) for c in SIGNALS if c in df}
    payload = {
        "n_firm_years": int(len(df)), "n_firms": int(df["cik"].nunique()),
        "years": [int(df["fiscal_year"].min()), int(df["fiscal_year"].max())],
        "outcome_base_rates": {o: float(df[o].mean()) for o in OUTCOMES if o in df},
        "signal_coverage": coverage, "tests": res_df.to_dict("records"), "n_tests": m,
        "foreshadowing": fs,
    }
    (config.DERIVED / "early_results.json").write_text(json.dumps(payload, indent=1, default=float))

    lines = ["# Early test results", "",
             f"{payload['n_firm_years']} firm-years, {payload['n_firms']} companies, fiscal {payload['years'][0]}-{payload['years'][1]}.",
             f"{m} signal-outcome pairs tested. 'FDR' marks pairs that survive a 10% false-discovery-rate correction.",
             "Spread = worst-quintile minus best-quintile outcome, signed so positive means the warning sign worked.", "",
             "## Outcome base rates", ""]
    lines += [f"- {OUTCOMES[o][0]}: {v:.3f}" for o, v in payload["outcome_base_rates"].items()]
    lines += ["", "## Strongest results", "", "| signal | outcome | spread | 95% CI | p | FDR | n |", "|---|---|---|---|---|---|---|"]
    if m:
        top = res_df.sort_values("p_boot").head(30)
        for _, r in top.iterrows():
            ci = r["ci95_expected_direction"]
            lines.append(f"| {r.signal} | {r.outcome} | {r.spread_in_expected_direction:+.3f} | [{ci[0]:+.3f}, {ci[1]:+.3f}] | {r.p_boot:.3f} | {'yes' if r.survives_fdr10 else ''} | {r.n} |")
    lines += ["", "## Risk-factor foreshadowing", "", "| topic added | 8-K item | firm-years | rate if added | rate otherwise | lift | p (one-sided) |", "|---|---|---|---|---|---|---|"]
    for r in sorted(fs, key=lambda x: -(x["lift"] or 0)):
        lines.append(f"| {r['topic']} | {r['8k_item']} | {r['firm_years_added']} | {r['event_rate_if_added']:.3f} | {r['event_rate_otherwise']:.3f} | {r['lift'] or float('nan'):.2f} | {r['p_fisher']:.3f} |")
    lines += ["", "## Signal coverage (share of firm-years with a value)", ""]
    lines += [f"- {k}: {v:.2f}" for k, v in coverage.items()]
    (config.DERIVED / "early_results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))


if __name__ == "__main__":
    main()
