# Site sketch

Working title: **The Fine Print** — what companies say before the numbers catch up.

A static site (no server) built from the files in `data/derived/`, exported to small JSON
or Parquet files per company and per finding. Everything shown is derived from public
SEC filings; no raw prices or licensed text is republished.

## Pages

1. **Home: three findings, each one sentence and one chart.**
   Leads with the strongest result that survives the honesty checks (see Signal lab).
   Each card links to the evidence and to two or three real company examples.

2. **Company explorer.** Search a company, see one timeline:
   - top track: its 10-Ks by year, coloured by how much the risk factors changed;
   - markers for risk factors that flipped from "could happen" to "has happened",
     KPIs it stopped reporting, and balance-sheet shifts that crossed a threshold;
   - bottom track: what followed (8-K events: impairments, departures, auditor changes,
     non-reliance, delisting notices, late filings).
   Click a year to open a **risk-factor diff**: added, removed, reworded, and the exact
   sentences that changed tense, highlighted.

3. **Signal lab.** Pick a signal and an outcome. See the worst-quintile vs best-quintile
   outcome rate with its confidence band, split by sector and by year (does it fade
   after the research was published?), plus whether it survives the
   false-discovery correction. Failures are shown, not hidden.

4. **They told you first (foreshadowing map).** A grid of risk-factor topics against the
   8-K events that would report them coming true: how much more often the event follows
   when a company adds that risk, with case studies.

5. **Light-bulb stories.** Short scroll stories for the overlooked shifts that hold up,
   for example finished goods piling up while raw materials do not, deferred revenue
   slowing ahead of sales, and the metric a company quietly stops mentioning.

6. **How this works.** Data sources, what was tested versus inferred, known biases
   (sample, survivorship, look-ahead), licences, and the code.

## Build

- Front end: a static framework (Astro or Next.js static export) with Observable Plot or
  D3 for charts; DuckDB-WASM if visitors should query the full firm-year table in the browser.
- Hosting: GitHub Pages or any static host.
- Data: a build step turns `firm_years.parquet`, `risk_factors.parquet` and
  `early_results.json` into per-company JSON files.
