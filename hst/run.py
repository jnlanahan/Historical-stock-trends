"""Run the whole first-sample pipeline.

    python -m hst.run --sample 150            # full first sample
    python -m hst.run --sample 5 --quick      # smoke test

Outputs go to data/derived/. Raw downloads and extracted sections are cached in
data/raw and data/sections and are not committed.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

import pandas as pd

from . import config, corpus_hf, filings, fin_features, kpi, risk_factors, sec, tenk_text, text_features, universe


def _section_path(cik: int, fy: int):
    return config.SECTIONS / str(cik) / f"{fy}.json.gz"


def load_sections(cik: int, row) -> dict:
    if config.TEXT_SOURCE in ("hf", "both"):
        d = corpus_hf.load(cik, int(row["reportDate"].year))
        if d is not None:
            d.update({"notes": "source:edgar-corpus", "full_words": None, "src": "hf"})
            return d
        if config.TEXT_SOURCE == "hf":
            raise FileNotFoundError("not in EDGAR-CORPUS")
    p = _section_path(cik, int(row["fiscal_year"]))
    if p.exists():
        return json.loads(tenk_text.read_gz(p))
    html = sec.get(sec.archive_url(cik, row["accessionNumber"], row["primaryDocument"]))
    text = tenk_text.html_to_text(html)
    secs = tenk_text.extract_sections(text)
    d = secs.as_dict()
    d["notes"] = secs.notes
    d["full_words"] = len(text.split())
    tenk_text.write_gz(p, json.dumps(d))
    return d


def process_firm(cik: int) -> dict:
    """Everything for one company, with any crash reported instead of raised."""
    try:
        return _process_firm(cik)
    except Exception:  # noqa: BLE001
        return {"cik": cik, "errors": ["crash: " + traceback.format_exc()[-1500:]]}


def _process_firm(cik: int) -> dict:
    """Everything for one company. Returns dataframes as records."""
    t0 = time.time()
    out = {"cik": cik, "errors": []}
    try:
        sub, idx = filings.filing_index(cik)
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"submissions: {e}")
        return out
    annual = filings.annual_reports(idx, config.FIRST_FISCAL_YEAR, config.LAST_FISCAL_YEAR)
    out["n_10k"] = len(annual)
    if annual.empty:
        return out
    outcomes = filings.outcomes_for(annual, idx)
    behaviour = filings.filing_behaviour(annual)

    firm_rows, rf_rows, cust_rows = [], [], []
    prev = None
    prev_kpi = None
    prev_fy = None
    for _, r in annual.sort_values("fiscal_year").iterrows():
        fy = int(r["fiscal_year"])
        try:
            s = load_sections(cik, r)
        except Exception as e:  # noqa: BLE001
            out["errors"].append(f"{fy}: {type(e).__name__}: {str(e)[:200]}")
            prev = None
            continue
        row = {"cik": cik, "accessionNumber": r["accessionNumber"], "fiscal_year": fy,
               "acceptance": str(r["acceptance"]), "section_notes": s.get("notes", ""),
               "full_words": s.get("full_words")}
        # Year-over-year comparisons only within one text source: the two split risk factors differently.
        consecutive = prev is not None and prev_fy == fy - 1 and prev.get("src", "sec") == s.get("src", "sec")
        for sec_name in ("item1a", "item7", "item3"):
            nar = text_features.narrative(s.get(sec_name, ""))
            for k, v in text_features.tone(nar).items():
                row[f"{sec_name}_{k}"] = v
            if consecutive:
                pnar = text_features.narrative(prev.get(sec_name, ""))
                for k, v in text_features.change_vs_prior(nar, pnar).items():
                    row[f"{sec_name}_{k}"] = v
        mdna = text_features.narrative(s.get("item7", ""))
        for k, v in text_features.specificity(mdna).items():
            row[f"item7_{k}"] = v
        # Risk factors
        rf_feats, rfs = risk_factors.compare_years(prev.get("item1a", "") if consecutive else "", s.get("item1a", ""))
        row.update(rf_feats)
        for x in rfs:
            x.update({"cik": cik, "fiscal_year": fy, "accessionNumber": r["accessionNumber"]})
            rf_rows.append(x)
        # KPIs
        cur_kpi = kpi.metric_mentions(s.get("item7", ""))
        if consecutive and prev_kpi is not None:
            row.update(kpi.compare(prev_kpi, cur_kpi))
        # Major customers
        custs = text_features.major_customers(s.get("item1", "") + "\n" + s.get("item7", ""))
        row["n_major_customers"] = len(custs)
        row["max_customer_pct"] = max((c["pct"] for c in custs), default=0)
        for c in custs:
            cust_rows.append({"cik": cik, "fiscal_year": fy, **c})
        firm_rows.append(row)
        prev, prev_kpi, prev_fy = s, cur_kpi, fy

    fy_map = annual[["accessionNumber", "fiscal_year", "reportDate"]]
    try:
        vals = fin_features.raw_values(cik, annual)
        fin = fin_features.ratios(vals)
        fwd = fin_features.forward_fundamentals(fin) if not fin.empty else pd.DataFrame()
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"xbrl: {e}")
        fin, fwd = pd.DataFrame(), pd.DataFrame()

    df = pd.DataFrame(firm_rows)
    if not df.empty:
        for extra in (outcomes, behaviour, fin.drop(columns=["fiscal_year"], errors="ignore"), fwd):
            if extra is not None and not extra.empty:
                df = df.merge(extra, on=["cik", "accessionNumber"], how="left")
    out["firm_years"] = df.to_dict("records")
    out["risk_factors"] = rf_rows
    out["customers"] = cust_rows
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=config.SAMPLE_SIZE)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--quick", action="store_true", help="only the last 4 fiscal years")
    args = ap.parse_args()
    if args.quick:
        config.FIRST_FISCAL_YEAR = config.LAST_FISCAL_YEAR - 3
    log = [f"# Pipeline run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC", ""]
    if config.TEXT_SOURCE == "auto":
        try:
            sec.get("https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm")
            config.TEXT_SOURCE = "both"  # EDGAR-CORPUS where it has the filing, the SEC archive otherwise
        except sec.SecError as e:
            config.TEXT_SOURCE = "hf"
            log.append(f"- SEC archive refused this client ({str(e)[:60]}...); using EDGAR-CORPUS text (filings to 2020)")
    log.append(f"- Text source: {config.TEXT_SOURCE}")
    if config.TEXT_SOURCE == "hf":
        config.LAST_FISCAL_YEAR = min(config.LAST_FISCAL_YEAR, 2019)
        if args.quick:
            config.FIRST_FISCAL_YEAR = config.LAST_FISCAL_YEAR - 3
    uni = universe.build_universe()
    log.append(f"- Universe: {len(uni)} filers with public float >= ${config.UNIVERSE_MIN_FLOAT/1e9:.0f}B in frame {config.UNIVERSE_FLOAT_FRAME}")
    # SIC lookups for the whole universe are cheap and make the sample stratifiable.
    uni = universe.attach_sic(uni)
    uni.to_csv(config.DERIVED / "universe.csv", index=False)
    sample = universe.stratified_sample(uni, args.sample, config.SAMPLE_SEED)
    sample.to_csv(config.DERIVED / "sample.csv", index=False)
    log.append(f"- Sample: {len(sample)} companies across {sample['sector'].nunique()} sectors (seed {config.SAMPLE_SEED})")

    if config.TEXT_SOURCE in ("hf", "both"):
        stats = corpus_hf.prefetch(set(int(c) for c in sample["cik"]),
                                   range(config.FIRST_FISCAL_YEAR, min(config.LAST_FISCAL_YEAR + 1, 2020) + 1))
        log.extend(["- EDGAR-CORPUS " + m for m in stats])
        print(log[-1], flush=True)
    # The SEC limit is per client, so split it across worker processes (forked).
    config.SEC_MAX_RPS = max(1.0, config.SEC_MAX_RPS / args.workers)
    firm_years, rfs, custs, errors = [], [], [], []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(process_firm, int(c)): int(c) for c in sample["cik"]}
        for i, f in enumerate(as_completed(futs), 1):
            cik = futs[f]
            try:
                res = f.result()
            except Exception:  # noqa: BLE001
                errors.append(f"{cik}: crash {traceback.format_exc()[-300:]}")
                continue
            firm_years += res.get("firm_years", [])
            rfs += res.get("risk_factors", [])
            custs += res.get("customers", [])
            errors += [f"{cik}: {e}" for e in res.get("errors", [])]
            if i % 10 == 0:
                print(f"{i}/{len(futs)} firms done", flush=True)

    fy = pd.DataFrame(firm_years)
    if fy.empty:
        (config.DERIVED / "run_log.md").write_text("\n".join(log + ["", "## No firm-years produced", ""] + [f"- {e}" for e in errors[:20]]) + "\n")
        print("\n".join(errors[:20]))
        raise SystemExit(1)
    fy = fy.merge(sample[["cik", "name", "sector", "sic", "tickers"]], on="cik", how="left")
    fy.to_parquet(config.DERIVED / "firm_years.parquet", index=False)
    pd.DataFrame(rfs).to_parquet(config.DERIVED / "risk_factors.parquet", index=False)
    pd.DataFrame(custs).to_csv(config.DERIVED / "major_customers.csv", index=False)
    log += [
        f"- Firm-years with text features: {len(fy)}",
        f"- Individual risk factors parsed: {len(rfs)}",
        f"- Major-customer mentions: {len(custs)}",
        f"- Errors: {len(errors)}",
        "",
    ]
    if not fy.empty:
        notes = fy["section_notes"].fillna("").str.split(";").explode()
        log.append("## Section extraction notes (count of firm-years)")
        for k, v in notes[notes != ""].value_counts().items():
            log.append(f"- {k}: {v}")
        log.append("")
    log.append("## First errors")
    log += [f"- {e}" for e in errors[:40]]
    (config.DERIVED / "run_log.md").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
