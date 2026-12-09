# Data plan

What each signal needs, where it comes from, what it costs, and how the pipeline keeps it point-in-time.

## Rules that apply to every source

- **Point in time.** Every row carries the EDGAR acceptance timestamp of the filing it came from. A signal is usable only after that moment. Fundamentals are taken from the filing that first reported them (matched by accession number), never from later restated values.
- **No survivorship.** The universe is fixed from data available at the start: every filer with public float of $2B or more in the XBRL frame `dei/EntityPublicFloat` for CY2013Q2. Companies that later went bankrupt, were acquired or stopped filing stay in. The working sample is 150 of the 861, drawn at random within SIC sectors (seed 20261209).
- **Outcomes come from the same public record.** 8-K items filed in the 365 days after the 10-K, NT 10-K, 10-K/A, Form 25, Form 15, stopping filing, and next-year revenue growth, ROA change and losses from XBRL. Stock returns are a separate layer (see Prices).
- **Within-year comparisons.** Every signal is ranked within its fiscal year before testing, which removes market-wide drift in filing length, tone and boilerplate.
- **Text models and look-ahead.** Dictionary and rule-based measures have no look-ahead. Any LLM-based measure must use a model whose training cut-off precedes the filing, or be treated as in-sample only.

## Sources

| Source | Gives | Coverage | Cost | Licence for a public site | Status |
|---|---|---|---|---|---|
| SEC data.sec.gov (submissions, companyfacts, frames) | Filing index, 8-K items, XBRL facts, universe | 2009 on (XBRL), filings 1994 on | Free, 10 req/s | Public domain | Working |
| SEC EDGAR archive (www.sec.gov/Archives) | Full 10-K, 10-Q, 8-K, DEF 14A text | 1994 on | Free | Public domain | Refuses a generic client name; needs `SEC_USER_AGENT` with a name and contact address set as a repo variable |
| EDGAR-CORPUS (Loukas et al. 2021, Hugging Face) | 10-K text split by item | Filings 1993 to 2020 | Free | Apache-2.0 | Working; used as fallback |
| Loughran-McDonald word lists (via pysentiment2) | Negative, uncertainty, litigious, modal word lists | n/a | Free for research | Academic use only; a public site needs permission or our own lists | Used for research; site uses own hedging list |
| Earnings call transcripts | Q&A tone, non-answers | Varies | Paid (licensed vendors) or scraped | Copyrighted; free Hugging Face sets are research-only | Not pulled |
| GDELT | News tone by organisation | 2015 on (GKG 2.0) | Free | Free with citation | Not pulled; firm-name matching is the hard part |
| DOL OFLC H-1B LCA disclosure files | Hiring intent by employer | 2008 on | Free | Public domain | Not pulled |
| 10-K major-customer disclosures | Customer links | 1994 on | Free (from 10-K text) | Public domain | Parsed (regex) |
| Prices | Returns | n/a | Free sources forbid redistribution or lack delisted firms; survivorship-free sets are paid | Varies | Deferred; decision needed |

## Structured tables (schema)

### firm_years (one row per company per fiscal year)
- Keys: `cik`, `fiscal_year`, `accessionNumber`, `acceptance`
- Text tone per section (`item1a_`, `item7_`, `item3_`): `n_words`, `lm_negative`, `lm_positive`, `lm_uncertainty`, `lm_litigious`, `lm_constraining`, `lm_weak_modal`, `lm_strong_modal` (per 1,000 words), `hedge_rate`, `lm_net_tone`
- Year-over-year change per section: `sim_cosine`, `sim_jaccard`, `new_sentence_share` (numbers masked), `length_change`
- MD&A specificity: `item7_spec_numbers`, `item7_spec_dates`, `item7_spec_names`, `item7_spec_total`
- Risk factors: `rf_count`, `rf_added`, `rf_removed`, `rf_added_share`, `rf_turned_realized`, `rf_realized_sentences`, `rf_realized_delta_matched`, `rf_topic_*`, `rf_added_topic_*`
- KPI abandonment: `kpi_tracked_prev`, `kpi_dropped`, `kpi_added`, `kpi_dropped_curated`, `kpi_dropped_share`, lists of dropped metrics
- Customers: `n_major_customers`, `max_customer_pct`
- Filing behaviour: `filing_lag_days`, `lag_vs_own_median`, `filed_friday`, `filed_after_close`
- Accounting ratios (as filed): `dso_change`, `fg_growth_minus_sales`, `raw_growth_minus_sales`, `inventory_growth_minus_sales`, `dpo_change`, `defrev_growth_minus_sales`, `allowance_ratio_change`, `warranty_to_sales_change`, `warranty_release`, `tax_to_book_change`, `goodwill_to_equity`, `accruals_to_assets`, `soft_assets_share`, `pension_funded_to_assets`, `supplier_finance_to_payables`, `roa`
- Outcomes (next 365 days): `ev_1_02` … `ev_5_02`, `ev_nt_10k`, `ev_10k_amend`, `ev_delisting_form25`, `ev_deregister_form15`, `stopped_filing`, `ev_severe`, `fwd_rev_growth`, `fwd_roa_change`, `fwd_loss`

### risk_factors (one row per risk factor per filing)
`cik`, `fiscal_year`, `caption`, `category`, `status` (added, kept, changed), `body_similarity`, `topics`, `n_realized`, `turned_realized`, `realized_examples`

### major_customers
`cik`, `fiscal_year`, `customer`, `pct`

## Sources still to add, by the hypothesis they serve

- **10-Q risk-factor updates** (Filzen et al.): same parser on 10-Q Item 1A; needs SEC archive access.
- **8-K text** (event wording, departure language): needs SEC archive access.
- **DEF 14A audit fees** (unexplained audit fees): needs SEC archive access; fees table parse.
- **Little-r error corrections**: XBRL `dei:AmendmentFlag` plus "immaterial error" phrases in the 10-K notes.
- **News**: GDELT GKG organisation matching to CIK names, tone and volume per firm-week.
- **Calls**: only with a licensed transcript source; Q&A non-answer rate and dodge patterns.
- **Job postings**: H-1B LCA counts per employer matched by name.
