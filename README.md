# Historical stock trends: what company text says before the numbers do

An interactive site, backed by a pipeline that turns unstructured company text
(10-K filings, 8-Ks, earnings calls, news) into structured signals, then tests
honestly whether those signals come before bad outcomes.

## What the pipeline does now

`hst/` runs on GitHub Actions (`.github/workflows/pipeline.yml`) and reads SEC EDGAR:

1. **Universe** (`universe.py`): every filer with at least $2B public float in mid-2013,
   from SEC XBRL frames, sampled by sector. Fixed before outcomes are known, so later
   failures stay in.
2. **Filings and events** (`filings.py`): the full filing history with EDGAR acceptance
   timestamps; 8-K items after each 10-K (bankruptcy, non-reliance, delisting notice,
   impairment, officer departure and more); late-filing notices; filing lag vs the
   company's own habit.
3. **10-K text** (`tenk_text.py`): HTML to marked-up text; Items 1, 1A, 3 and 7 extracted.
4. **Text signals** (`text_features.py`, `risk_factors.py`, `kpi.py`): tone, year-over-year
   change, specificity, individual risk factors matched across years, risk factors that
   flip from "could happen" to "has happened", risk-topic tags mapped to the 8-K item that
   would report them coming true, operating KPIs a company stops mentioning, named major customers.
5. **Balance-sheet shifts** (`fin_features.py`): values exactly as each 10-K reported them:
   finished goods vs raw materials, deferred revenue vs sales, receivable and payable days,
   bad-debt allowance, warranty reserve, taxable vs book income, accruals, goodwill.
6. **Early tests** (`early_tests.py`): within-year quintile spreads against 12-month events
   and next-year fundamentals, with a firm-clustered bootstrap and a false-discovery-rate check.

Outputs land in `data/derived/`. Settings for a run are in `pipeline.env`.

## Running locally

```
pip install -r requirements.txt pysentiment2
python -m pytest -q tests
python -m hst.run --sample 5 --quick
python -m hst.early_tests
python -m hst.controls
python -m hst.site                  # data files for the dashboard in site/
python -m http.server -d site       # then open http://localhost:8000
```

Set `SEC_USER_AGENT` to identify yourself to the SEC (it asks automated clients for a
name and contact address). In Actions, set it as a repository secret named
`SEC_USER_AGENT`. Without it, or with the SEC unreachable, set `TEXT_SOURCE=hf` to use
EDGAR-CORPUS text (filings to 2020).

## Licences and data limits

- SEC EDGAR data is public. Requests stay under the SEC's 10 per second limit.
- The Loughran-McDonald word lists are free for academic research; commercial use needs
  their authors' permission. They are read from the `pysentiment2` package at run time and
  not copied here. A public site should show the project's own hedging measure or get permission.
- Stock prices come from Tiingo (`hst/prices.py`, secret `TIINGO_API_KEY`). Raw prices are never
  committed; only returns measured against the market are. Check Tiingo's terms before publishing them.
