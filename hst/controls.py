"""Second look at the strongest original signals: logit with controls for
current profitability, risk-factor count and year, standard errors clustered
by company. A raw quintile spread can just mean troubled firms write
differently; this asks whether the text adds anything beyond that.

    python -m hst.controls
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from . import config

CHECKS = [
    ("rf_turned_realized", "fwd_loss", "Risk factor switched from 'could' to 'did' -> net loss next year"),
    ("rf_turned_realized", "ev_2_05", "Risk factor switched from 'could' to 'did' -> restructuring 8-K"),
    ("kpi_dropped", "ev_severe", "Metric dropped from MD&A -> severe event"),
]


def main() -> None:
    fy = pd.read_parquet(config.DERIVED / "firm_years.parquet")
    lines = ["# Controlled checks", "",
             "Logit of the outcome on 'signal happened' plus current loss, ROA, log risk-factor count and year effects; company-clustered errors.", "",
             "| check | n | odds ratio | p |", "|---|---|---|---|"]
    for sig, out, desc in CHECKS:
        d = fy.dropna(subset=[sig, out, "roa", "rf_count"]).copy()
        d["hit"] = (d[sig] > 0).astype(int)
        d["cur_loss"] = (d["roa"] < 0).astype(int)
        d["log_rf"] = np.log1p(d["rf_count"])
        m = smf.logit(f"{out} ~ hit + cur_loss + roa + log_rf + C(fiscal_year)", d).fit(
            disp=0, cov_type="cluster", cov_kwds={"groups": d["cik"]})
        lines.append(f"| {desc} | {len(d)} | {np.exp(m.params['hit']):.2f} | {m.pvalues['hit']:.3f} |")
    (config.DERIVED / "controlled_checks.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
